"""OZ-020: CLI v2 (report/check/compare/badge, markdown, csv)."""
import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from strata.cli import main, normalize_argv
from strata.compare import diff_reports
from strata.exporters.badge_svg import render_badge
from strata.exporters.csv_export import SECTIONS

FIX = Path(__file__).parent / "fixtures" / "sample_v2.json"


@pytest.fixture
def repo(make_repo):
    r = make_repo
    r.commit({"src/a.py": "x = 1\ny = 2\n", "README.md": "hi\n"}, author="Ayse", date="2021-01-04T10:00:00+00:00",
             message="init")
    r.commit({"src/a.py": "x = 1\nif y:\n    z = 4\n", "src/b.py": "print(1)\n"}, author="Can",
             date="2021-02-08T11:00:00+00:00", message="fix: a")
    r.commit({"src/b.py": "print(2)\n"}, author="Ayse", date="2023-05-01T12:00:00+00:00", message="feat: b")
    return str(r.path)


@pytest.fixture
def sample():
    return json.loads(FIX.read_text(encoding="utf-8"))


def test_normalize_argv():
    assert normalize_argv(["repo"]) == ["report", "repo"]
    assert normalize_argv([]) == ["report"]
    assert normalize_argv(["check", "r"]) == ["check", "r"]
    assert normalize_argv(["--version"]) == ["--version"]


def test_geri_uyum_strata_repo(repo, tmp_path):
    out = tmp_path / "r.html"
    assert main([repo, "-o", str(out), "--quiet"]) == 0
    assert out.read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
    out2 = tmp_path / "r2.html"
    assert main(["report", repo, "-o", str(out2), "--quiet"]) == 0


def test_report_format_json_stdout(repo, capsys):
    assert main(["report", repo, "--format", "json", "--quiet"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert d["meta"]["commits"] == 3 and "_config_thresholds" not in d


def test_report_format_md_stdout_ve_dosya(repo, tmp_path, capsys):
    assert main(["report", repo, "--format", "md", "--quiet"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("# Strata report") and "| Commits | 3 |" in out and "## Top 10 hotspots" in out
    md = tmp_path / "s.md"
    assert main(["report", repo, "--format", "md", "--markdown", str(md), "--quiet"]) == 0
    assert capsys.readouterr().out == "" and "Health:" in md.read_text(encoding="utf-8")


def test_markdown_step_summary(repo, tmp_path, monkeypatch):
    summ = tmp_path / "summary.md"
    summ.write_text("onceki\n", encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summ))
    assert main(["report", repo, "--format", "json", "--json", str(tmp_path / "j.json"),
                 "--markdown", "-", "--quiet"]) == 0
    t = summ.read_text(encoding="utf-8")
    assert t.startswith("onceki\n") and "# Strata report" in t


def test_csv_dosyalari_ve_basliklar(repo, tmp_path):
    d = tmp_path / "csv"
    assert main(["report", repo, "--format", "json", "--json", str(tmp_path / "j.json"),
                 "--csv", str(d), "--quiet"]) == 0
    assert {p.name for p in d.iterdir()} == set(SECTIONS)
    raw = (d / "hotspots.csv").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    rows = list(csv.reader(raw.decode("utf-8").splitlines()))
    assert rows[0][:3] == ["path", "kind", "churn"] and len(rows) > 1
    assert next(csv.reader((d / "health_components.csv").read_text(encoding="utf-8").splitlines()))[:3] == \
        ["id", "label", "score"]
    assert next(csv.reader((d / "ownership_authors.csv").read_text(encoding="utf-8").splitlines()))[0] == "name"


def test_csv_bos_bolum_ve_formul_kacisi(tmp_path):
    from strata.exporters.csv_export import write_csvs
    write_csvs({"hotspots": [{"path": "=cmd|x", "kind": "code", "churn": 1}]}, str(tmp_path))
    t = (tmp_path / "hotspots.csv").read_text(encoding="utf-8")
    assert "'=cmd|x" in t
    assert (tmp_path / "fossils.csv").read_text(encoding="utf-8").strip() == \
        "path,oldest_line_date,median_age_days,lines"


def test_check_gecer(repo, capsys):
    assert main(["check", repo, "--fail-under", "1", "--min-bus-factor", "1", "--quiet"]) == 0
    out = capsys.readouterr().out
    assert "RESULT: PASS" in out and "[PASS]" in out


def test_check_kalir_cikis_kodu_ve_nedenler(repo, capsys):
    assert main(["check", repo, "--fail-under", "101", "--min-bus-factor", "99", "--quiet"]) == 1
    out = capsys.readouterr().out
    assert out.count("[FAIL]") == 2 and "RESULT: FAIL" in out


def test_check_json_makine_okunur(repo, capsys):
    assert main(["check", repo, "--fail-under", "101", "--max-abandoned-ratio", "1", "--format", "json",
                 "--quiet"]) == 1
    r = json.loads(capsys.readouterr().out)
    assert r["passed"] is False and len(r["failures"]) == 1
    assert {c["name"] for c in r["checks"]} == {"health", "abandoned_ratio"}


def test_check_config_thresholds_ve_cli_ezer(repo, capsys):
    Path(repo, ".strata.toml").write_text("[thresholds]\nfail_under = 101\n", encoding="utf-8")
    assert main(["check", repo, "--quiet"]) == 1
    capsys.readouterr()
    assert main(["check", repo, "--fail-under", "0", "--quiet"]) == 0


def test_check_from_json_ve_hata_kodlari(tmp_path, capsys):
    j = tmp_path / "r.json"
    j.write_text(FIX.read_text(encoding="utf-8"), encoding="utf-8")
    assert main(["check", "--from", str(j), "--fail-under", "70"]) == 1
    assert main(["check", "--from", str(j), "--fail-under", "50"]) == 0
    assert main(["check", str(tmp_path / "yok")]) == 2


def test_compare_md_ve_html(sample, tmp_path, capsys):
    a = json.loads(json.dumps(sample))
    b = json.loads(json.dumps(sample))
    a["health"]["score"] = 50
    b["meta"]["commits"] += 10
    b["ownership"]["bus_factor"] = 3
    b["hotspots"] = b["hotspots"][1:]
    pa, pb = tmp_path / "a.json", tmp_path / "b.json"
    pa.write_text(json.dumps(a), encoding="utf-8")
    pb.write_text(json.dumps(b), encoding="utf-8")
    md = tmp_path / "d.md"
    html = tmp_path / "d.html"
    assert main(["compare", str(pa), str(pb), "--markdown", str(md), "-o", str(html)]) == 0
    t = md.read_text(encoding="utf-8")
    assert "Health score | 50 | 61 | +11" in t and "Commits" in t and "src/click/core.py" in t
    h = html.read_text(encoding="utf-8")
    assert not re.search(r"https?://", h) and "<style>" in h and "+11" in h
    assert main(["compare", str(pa), str(pb)]) == 0
    assert "# Strata comparison" in capsys.readouterr().out


def test_compare_delta_icerigi(sample):
    b = json.loads(json.dumps(sample))
    b["ownership"]["files"][0]["owner"] = "Yeni Kisi"
    d = diff_reports(sample, b)
    assert d["ownership_changes"][0]["to"] == "Yeni Kisi"
    assert d["new_hotspots"] == [] and next(m for m in d["metrics"] if m["key"] == "commits")["delta"] == 0


def test_compare_gecersiz_json(tmp_path):
    bad = tmp_path / "x.json"
    bad.write_text("{}", encoding="utf-8")
    assert main(["compare", str(bad), str(bad)]) == 2


def test_badge_svg_gecerli_ve_renk(repo, tmp_path):
    out = tmp_path / "b.svg"
    assert main(["badge", repo, "-o", str(out), "--quiet"]) == 0
    svg = out.read_text(encoding="utf-8")
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg") and "strata" in svg and "health" in svg
    assert not re.search(r"(href|src)=|https?://(?!www\.w3\.org)", svg)


@pytest.mark.parametrize("grade,color", [("A", "#4c1"), ("B", "#97ca00"), ("C", "#dfb317"),
                                         ("D", "#fe7d37"), ("F", "#e05d44")])
def test_badge_not_rengi(grade, color):
    svg = render_badge({"health": {"score": 61, "grade": grade}})
    ET.fromstring(svg)
    assert color in svg and f"health 61 {grade}" in svg


def test_badge_from_ve_metrikler(tmp_path, sample):
    j = tmp_path / "r.json"
    j.write_text(FIX.read_text(encoding="utf-8"), encoding="utf-8")
    o = tmp_path / "b.svg"
    assert main(["badge", "--from", str(j), "-o", str(o)]) == 0
    assert "health 61 C" in o.read_text(encoding="utf-8")
    assert main(["badge", "--from", str(j), "--metric", "bus-factor", "-o", str(o)]) == 0
    assert "bus factor 2" in o.read_text(encoding="utf-8")
    assert main(["badge", "--from", str(j), "--metric", "abandoned", "-o", str(o)]) == 0
    t = o.read_text(encoding="utf-8")
    assert "abandoned 52%" in t and "#fe7d37" in t
    ET.fromstring(render_badge({}, "health"))  # veri yoksa n/a, çökmez
