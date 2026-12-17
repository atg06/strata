"""QA regresyon testleri (ofis/qa/QA-RAPORU.md)."""
import json
import re

import pytest

from strata.analysis import analyze
from strata.cli import main
from strata.report import render_html


def _json_of(html):
    return json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>',
                                html, re.S).group(1).replace("<\\/", "</"))


def test_qa001_layers_series_monotonic_with_nonmonotonic_author_dates(make_repo):
    r = make_repo
    r.commit({"a.py": "1\n2\n3\n"}, date="2020-03-01T10:00:00+00:00")
    r.commit({"b.py": "1\n2\n"}, date="2022-03-01T10:00:00+00:00")
    r.commit({"c.py": "1\n"}, date="2021-03-01T10:00:00+00:00")   # rebase: eski yazar tarihi
    r.commit({"d.py": "1\n"}, date="2022-06-01T10:00:00+00:00")
    series = analyze(str(r.path))["layers"]["series"]
    dates = [p["date"] for p in series]
    assert dates == sorted(dates)
    assert len(dates) == len(set(dates))


def test_qa002_future_since_is_clean_error(make_repo, tmp_path, capsys):
    make_repo.commit({"a.txt": "x\n"})
    rc = main([str(make_repo.path), "-o", str(tmp_path / "o.html"), "--since", "2099-01-01", "--quiet"])
    assert rc == 2
    assert "no commits" in capsys.readouterr().err
    assert not (tmp_path / "o.html").exists()


def test_qa003_binary_only_repo_renders(make_repo, tmp_path):
    make_repo.commit({"x.bin": bytes(range(256)) * 4})
    make_repo.commit({"x.bin": bytes(range(255, -1, -1)) * 8})
    out = tmp_path / "o.html"
    assert main([str(make_repo.path), "-o", str(out), "--quiet"]) == 0
    d = _json_of(out.read_text(encoding="utf-8"))
    assert d["meta"]["lines_alive"] == 0


def test_qa004_hostile_filenames_cannot_inject_markup(make_repo, tmp_path):
    make_repo.commit({"d<script>alert(1)</script>/f<img src=x onerror=alert(1)>.py": "a\n",
                      "😀 emoji файл.txt": "x\n"}, message="</script><script>alert(2)</script>")
    html = render_html(analyze(str(make_repo.path)), "en")
    # "</script" yalnızca şablonun kendi iki kapanışında geçmeli (veri içinde "<\/" ile kaçırılır)
    assert len(re.findall(r"</script", html, re.I)) == 2
    assert "<!--" not in html.split('type="application/json">')[1].split("</script>")[0]


def test_qa005_long_text_wraps_and_zero_busfactor_hidden():
    t = render_html({"meta": {"repo_name": "x"}}, "en")   # birleşik HTML (CSS+JS gömülü)
    assert "regression anchors" not in t
    assert "main{overflow-wrap:anywhere}" in t          # uzun yol sayfayı yatay taşırmasın
    assert "num(O.bus_factor)>0" in t                   # veri yokken sahte 'Kritik' kartı olmasın
    assert "svg.ch.wide{min-width" in t                 # mobilde grafik yazıları okunur kalsın


def test_qa006_long_path_no_horizontal_overflow(make_repo, tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    p = "/".join(["d" * 40] * 8) + "/" + "f" * 120 + ".py"
    make_repo.commit({p: "x\n"})
    out = tmp_path / "o.html"
    assert main([str(make_repo.path), "-o", str(out), "--quiet"]) == 0
    with pw.sync_playwright() as s:
        try:
            b = s.chromium.launch()
        except Exception:
            pytest.skip("chromium yok")
        pg = b.new_page(viewport={"width": 390, "height": 800})
        pg.goto(out.as_uri())
        assert pg.evaluate("document.documentElement.scrollWidth") <= 392
        b.close()


def test_qa007_layers_estimate_matches_snapshot_with_renames_and_deletes(make_repo):
    r = make_repo
    big = "".join(f"satir {i}\n" for i in range(400))
    r.commit({"a.py": big, "tmp.py": big}, date="2020-03-01T10:00:00+00:00")
    r.commit({"b.py": big}, date="2020-06-01T10:00:00+00:00")
    r._git("rm", "-q", "tmp.py")
    r._git("mv", "b.py", "c.py")
    r.commit({"d.py": "x\n" * 100}, date="2021-04-01T10:00:00+00:00")
    r.commit({"a.py": big + "y\n" * 50}, date="2022-04-01T10:00:00+00:00")
    r.commit({"e.py": "z\n" * 20}, date="2023-02-01T10:00:00+00:00")
    layers = analyze(str(r.path))["layers"]
    series = layers["series"]
    snap = sum(series[-1]["counts"].values())
    last_est = sum(series[-2]["counts"].values())
    assert snap > 0
    assert abs(last_est - snap) / snap <= 0.15


def test_qa008_story_singular_and_empty_search_message(make_repo):
    from strata.analysis import _pl
    assert _pl(1, "commit") == "1 commit" and _pl(2, "commit") == "2 commits"
    t = render_html({"meta": {"repo_name": "x"}}, "en")
    assert "L('nomatch','Eşleşme yok','No matches')" in t
