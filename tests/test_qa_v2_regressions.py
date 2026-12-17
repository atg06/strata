"""QA v2 regresyon testleri (ofis/qa/QA-RAPORU-v2.md)."""
import csv
import json
import re

import pytest

from strata.analysis import analyze
from strata.cli import main
from strata.exporters.csv_export import _safe
from strata.exporters.markdown import esc, render_compare_markdown, render_markdown
from strata.filters import PathFilter
from strata.gitreader import _parse_rename, _unquote
from strata.report import render_html


def _js_html():
    return render_html({"meta": {"repo_name": "x"}}, "en")


# --- API varsayılan dili CLI ile aynı (en) -----------------------------------
def test_v2qa001_analyze_default_lang_is_en(make_repo):
    make_repo.commit({"a.py": "x=1\n"})
    d = analyze(str(make_repo.path))
    assert "was written between" in " ".join(d["story"])


# --- *.lock / go.sum varsayılan olarak hariç ---------------------------------
@pytest.mark.parametrize("p", ["uv.lock", "sub/Pipfile.lock", "pdm.lock", "go.sum", "bun.lockb"])
def test_v2qa002_lockfiles_excluded_by_default(p):
    assert not PathFilter().keep(p)
    assert PathFilter().keep("src/lockfile.py")


# --- tekil/çoğul ------------------------------------------------------------
def test_v2qa003_singular_person_and_author(make_repo):
    make_repo.commit({"a.py": "x=1\n"})
    d = analyze(str(make_repo.path), lang="en")
    msg = d["health"]["components"][0]["explanation"]
    assert "just 1 person " in msg and "1 author)" in msg and "1 people" not in msg and "1 authors" not in msg


# --- compare markdown: boş madde "-" kalmasın --------------------------------
def test_v2qa004_compare_markdown_no_empty_bullet():
    delta = {"metrics": [], "new_hotspots": [], "gone_hotspots": [], "ownership_changes": []}
    for lang in ("en", "tr"):
        md = render_compare_markdown(delta, lang)
        assert not re.search(r"^-\s*$", md, re.M)
        assert "_None_" in md or "_Yok_" in md


# --- git C-tırnaklı yollar ---------------------------------------------------
def test_v2qa005_unquote_and_rename_parse():
    assert _unquote('"\\"q\'s&amp;.py"') == '"q\'s&amp;.py'
    assert _unquote('"a\\\\b\\tc\\303\\247"') == "a\\b\tcç"
    assert _unquote("plain.py") == "plain.py"
    assert _parse_rename('"a\\"b/{x => y}.py"') == ('a"b/y.py', 'a"b/x.py')


def test_v2qa006_quote_in_filename_counted_in_churn(make_repo):
    make_repo.commit({'"q.py': "a\nb\n", "ok.py": "x\n"})
    d = analyze(str(make_repo.path), blame=False)
    assert '"q.py' in [f["path"] for f in d["ownership"]["files"]]
    assert '"q.py' in [h["path"] for h in d["hotspots"]]


# --- CLI hata mesajları ------------------------------------------------------
def test_v2qa007_bot_only_error_hints_include_bots(make_repo, tmp_path, capsys):
    make_repo.commit({"a.py": "x\n"}, author="dependabot[bot]")
    rc = main([str(make_repo.path), "-o", str(tmp_path / "o.html"), "--quiet"])
    assert rc == 2
    assert "--include-bots" in capsys.readouterr().err


def test_v2qa008_binary_config_is_clean_error(make_repo, tmp_path, capsys):
    make_repo.commit({"a.py": "x\n"})
    (make_repo.path / ".strata.toml").write_bytes(b"\xff\xfe\x00bad")
    assert main([str(make_repo.path), "-o", str(tmp_path / "o.html"), "--quiet"]) == 2
    assert "Traceback" not in capsys.readouterr().err


def test_v2qa009_bad_toml_error_names_the_file(make_repo, tmp_path, capsys):
    make_repo.commit({"a.py": "x\n"})
    (make_repo.path / ".strata.toml").write_text("exclude = [unclosed\n")
    assert main([str(make_repo.path), "-o", str(tmp_path / "o.html"), "--quiet"]) == 2
    assert ".strata.toml" in capsys.readouterr().err


def test_v2qa010_argparse_messages_are_english(make_repo, tmp_path, capsys):
    with pytest.raises(SystemExit):
        main([str(make_repo.path), "--max-commits", "0"])
    err = capsys.readouterr().err
    assert "must be greater than 0" in err and "büyük" not in err


# --- CSV / Markdown enjeksiyon ----------------------------------------------
@pytest.mark.parametrize("v", ["=1+1", "+cmd", "-cmd", "@SUM(A1)", "\tcmd", "\r=cmd"])
def test_v2qa011_csv_formula_guard(v):
    assert _safe(v).startswith("'")


def test_v2qa012_csv_numbers_untouched():
    assert _safe("-5") == "-5" and _safe(3) == 3


def test_v2qa013_markdown_escapes_links_images_and_newlines(make_repo):
    make_repo.commit({"a.py": "x\n"}, author="[click](http://evil.example)")
    d = analyze(str(make_repo.path), lang="en", blame=False)
    md = render_markdown(d, "en")
    assert "[click](http" not in md
    assert "![" not in esc("![t](http://x)") and "\\[" in esc("[a](b)")
    assert "\n" not in esc("a\nb\r\nc")


def test_v2qa014_csv_written_with_hostile_author(make_repo, tmp_path):
    make_repo.commit({"a.py": "x\n"}, author="=HYPERLINK(1)")
    out = tmp_path / "csv"
    assert main([str(make_repo.path), "-o", str(tmp_path / "o.html"), "--csv", str(out), "--quiet"]) == 0
    rows = list(csv.reader(open(out / "ownership_authors.csv", encoding="utf-8")))
    assert all(not r[0].startswith("=") for r in rows)


# --- Şablon/JS yapısal düzeltmeler ------------------------------------------
def test_v2qa015_js_fixes_present_in_bundle():
    t = _js_html()
    assert "'>999%'" in t                      # mantıksız +170600% yerine tavan
    assert "GRADES.slice().reverse()" in t     # sağlık ölçeği F→A
    assert "(root)" in t                       # kök dizin '.' diye görünmesin
    assert "t('files_c')" in t


# --- Tarayıcıda davranış (Playwright yoksa atlanır) --------------------------
@pytest.fixture
def page_factory():
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as s:
        try:
            b = s.chromium.launch()
        except Exception:
            pytest.skip("chromium yok")
        yield b
        b.close()


def _build(make_repo, tmp_path):
    r = make_repo
    r.commit({"src/flask/app.py": "def f():\n    return 1\n" * 5, ".appveyor.yml": "a: 1\n",
              "root.py": "x=1\n", "m/a.py": "1\n" * 3}, date="2020-01-01T10:00:00+00:00")
    r.commit({"src/flask/app.py": "def f():\n    if 1:\n        return 1\n" * 40}, author="Veli",
             date="2021-01-01T10:00:00+00:00")
    out = tmp_path / "o.html"
    assert main([str(r.path), "-o", str(out), "--quiet"]) == 0
    return out


def test_v2qa016_browser_scale_order_palette_rank_and_no_undefined(make_repo, tmp_path, page_factory):
    out = _build(make_repo, tmp_path)
    pg = page_factory.new_page(viewport={"width": 1280, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(out.as_uri())
    pg.wait_for_timeout(300)
    order = pg.eval_on_selector_all(".scale span", "els=>els.map(e=>e.textContent)")
    assert order == ["F", "D", "C", "B", "A"]
    for sec in ("modules", "complexity", "bedrock", "knowledge", "erosion"):
        pg.evaluate(f"document.getElementById('sec-{sec}').scrollIntoView()")
        pg.wait_for_timeout(80)
    txt = pg.inner_text('#main')
    assert not re.search(r"\b(undefined|NaN|null)\b", txt)
    pg.keyboard.press("Control+k")
    pg.keyboard.type("app")
    pg.wait_for_timeout(200)
    first = pg.inner_text("#plList li >> nth=0")
    assert "src/flask/app.py" in first.replace("\n", "")
    assert errs == []


def test_v2qa017_parallel_blame_and_trends_are_deterministic(make_repo):
    r = make_repo
    for i in range(12):
        r.commit({f"f{i % 4}.py": "def f():\n    return 1\n" * (i + 1)},
                 date=f"2021-{1 + i % 12:02d}-05T10:00:00+00:00")
    a = analyze(str(r.path), now=1_700_000_000)
    b = analyze(str(r.path), now=1_700_000_000)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


# --- v2 son cila --------------------------------------------------------------
def test_v2pol001_last_snapshot_partial_quarter_and_90day_authors(make_repo):
    r = make_repo
    r.commit({"a.py": "x=1\n"}, author="Eski", date="2021-01-05T10:00:00+00:00")
    r.commit({"b.py": "x=1\n"}, author="Eski", date="2021-02-05T10:00:00+00:00")
    r.commit({"c.py": "x=1\n"}, author="Yeni", date="2021-05-10T10:00:00+00:00")
    d = analyze(str(r.path), now=1_700_000_000)
    tl = d["timeline"]
    last = tl[-1]
    assert last["partial"] is True
    assert last["date"] == "2021-05-10"
    assert last["period_days"] == 40            # 1 Nis .. 10 May
    assert last["authors_active"] == 1          # son 90 gün: yalnız Yeni (Eski 94 gün önce)
    assert "partial" not in tl[0]


def test_v2pol002_full_last_quarter_not_partial(make_repo):
    r = make_repo
    r.commit({"a.py": "x=1\n"}, date="2021-01-05T10:00:00+00:00")
    r.commit({"b.py": "x=1\n"}, date="2021-03-31T10:00:00+00:00")
    last = analyze(str(r.path), now=1_700_000_000)["timeline"][-1]
    assert "partial" not in last and "period_days" not in last


def test_v2pol003_ui_has_partial_badge_and_module_label_rule():
    html = render_html({"meta": {"repo_name": "x"}}, "en")
    assert "partial quarter" in html and "elPart" in html
    assert "r.w*K>=48&&r.h*K>=22" in html and "11/K" in html


def test_v2pol004_browser_mobile_module_labels_min_11px(make_repo, tmp_path, page_factory):
    out = _build(make_repo, tmp_path)
    pg = page_factory.new_page(viewport={"width": 390, "height": 800})
    pg.goto(out.as_uri())
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('sec-modules').scrollIntoView()")
    pg.wait_for_timeout(200)
    sizes = pg.evaluate("""()=>Array.from(document.querySelectorAll('#sec-modules svg.tm text')).map(t=>{
      const k=t.ownerSVGElement.getBoundingClientRect().width/800;
      return parseFloat(getComputedStyle(t).fontSize)*k;})""")
    assert all(s >= 10.9 for s in sizes), sizes


def test_v2pol005_error_messages_are_english(tmp_path):
    import strata.config as C
    from strata.gitreader import GitError, is_git_repo  # noqa: F401
    p = tmp_path / "c.toml"
    for text in ('lang = "de"\n', "exclude = 5\n", "include_bots = 3\n",
                 "aliases = 4\n", "thresholds = 4\n", "= nope\n"):
        p.write_text(text)
        with pytest.raises(C.ConfigError) as e:
            C.load_config(".", str(p))
        assert not re.search(r"[çğıöşüÇĞİÖŞÜ]", str(e.value)), str(e.value)
    with pytest.raises(C.ConfigError, match="config file not found"):
        C.load_config(".", str(tmp_path / "yok.toml"))
    with pytest.raises(C.ConfigError, match="invalid value"):
        C.parse_simple_toml("a = nope(\n")
    with pytest.raises(C.ConfigError, match="line 1"):
        C.parse_simple_toml("???\n")
