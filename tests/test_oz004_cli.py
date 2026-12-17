"""OZ-004: CLI ve uçtan uca entegrasyon testleri."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from strata.cli import main

ROOT = Path(__file__).resolve().parent.parent


def _repo(make_repo):
    r = make_repo
    r.commit({"a.py": "x = 1\ny = 2\n"}, author="Ayse", date="2021-01-04T10:00:00+00:00")
    r.commit({"a.py": "x = 1\ny = 3\nz = 4\n", "b.py": "print(1)\n"}, author="Can",
             date="2021-02-08T11:00:00+00:00")
    r.commit({"b.py": "print(2)\n"}, author="Ayse", date="2023-05-01T12:00:00+00:00")
    return r.path


def _embedded(html: str) -> dict:
    m = re.search(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', html, re.S)
    if m:
        return json.loads(m.group(1).replace("<\\/", "</"))
    i = html.index('"meta":{')
    start = html.rfind("{", 0, i)
    return json.JSONDecoder().raw_decode(html[start:])[0]


def test_end_to_end_html(make_repo, tmp_path):
    repo = _repo(make_repo)
    out = tmp_path / "r.html"
    assert main([str(repo), "-o", str(out), "--quiet"]) == 0
    html = out.read_text(encoding="utf-8")
    assert _embedded(html)["meta"]["commits"] == 3
    assert not re.search(r"(src|href)=[\"']https?://", html)


def test_json_output_valid(make_repo, tmp_path):
    repo = _repo(make_repo)
    j = tmp_path / "d.json"
    assert main([str(repo), "-o", str(tmp_path / "r.html"), "--json", str(j), "--quiet"]) == 0
    d = json.loads(j.read_text(encoding="utf-8"))
    assert d["meta"]["commits"] == 3 and d["meta"]["authors"] == 2


def test_since_filter(make_repo, tmp_path):
    repo = _repo(make_repo)
    j = tmp_path / "d.json"
    assert main([str(repo), "-o", str(tmp_path / "r.html"), "--json", str(j),
                 "--since", "2023-01-01", "--quiet"]) == 0
    assert json.loads(j.read_text(encoding="utf-8"))["meta"]["commits"] == 1


def test_max_commits(make_repo, tmp_path):
    repo = _repo(make_repo)
    j = tmp_path / "d.json"
    assert main([str(repo), "-o", str(tmp_path / "r.html"), "--json", str(j),
                 "--max-commits", "2", "--quiet"]) == 0
    assert json.loads(j.read_text(encoding="utf-8"))["meta"]["commits"] == 2


def test_no_blame(make_repo, tmp_path):
    repo = _repo(make_repo)
    out = tmp_path / "r.html"
    assert main([str(repo), "-o", str(out), "--no-blame", "--quiet"]) == 0
    assert out.stat().st_size > 1000


def test_lang_default_en_and_tr(make_repo, tmp_path):
    repo = _repo(make_repo)
    a, b = tmp_path / "en.html", tmp_path / "tr.html"
    assert main([str(repo), "-o", str(a), "--quiet"]) == 0
    assert main([str(repo), "-o", str(b), "--lang", "tr", "--quiet"]) == 0
    assert 'lang="en"' in a.read_text(encoding="utf-8")
    assert 'lang="tr"' in b.read_text(encoding="utf-8")


def test_not_a_repo(tmp_path, capsys):
    d = tmp_path / "plain"
    d.mkdir()
    assert main([str(d), "-o", str(tmp_path / "r.html")]) == 2
    assert "not a git repository" in capsys.readouterr().err


def test_empty_repo(make_repo, tmp_path, capsys):
    assert main([str(make_repo.path), "-o", str(tmp_path / "r.html")]) == 2
    assert "no commits" in capsys.readouterr().err


def test_bad_args():
    with pytest.raises(SystemExit) as e:
        main(["--since", "2021/01/01"])
    assert e.value.code == 2
    with pytest.raises(SystemExit):
        main(["--max-commits", "0"])


def test_progress_and_summary(make_repo, tmp_path, capsys):
    repo = _repo(make_repo)
    assert main([str(repo), "-o", str(tmp_path / "r.html")]) == 0
    err = capsys.readouterr().err
    assert "Reading history" in err and "bus factor" in err


def test_version(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert "strata" in capsys.readouterr().out


def test_python_m_strata(make_repo, tmp_path):
    repo = _repo(make_repo)
    out = tmp_path / "m.html"
    p = subprocess.run([sys.executable, "-m", "strata", str(repo), "-o", str(out), "--quiet"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    assert out.exists()


def test_data_contract_matches_report(make_repo):
    from strata.analysis import analyze
    d = analyze(str(_repo(make_repo)), lang="en")
    assert all(0 <= f["share"] <= 1 for f in d["ownership"]["files"])
    assert all(0 <= h["score"] <= 100 for h in d["hotspots"])
    assert len(d["pulse"]) == 7 and all(len(r) == 24 for r in d["pulse"])
    assert d["pulse"][0][10] == 1  # 2021-01-04 Pazartesi 10:00
    assert all(isinstance(k, str) for p in d["layers"]["series"] for k in p["counts"])
