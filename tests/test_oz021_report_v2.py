"""OZ-021 — Rapor v2 (sağlık, modüller, zaman makinesi, bilgi kaybı, hata, karmaşıklık, palet, çekmece)."""
import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from strata.report import render_html

FIXDIR = Path(__file__).parent / "fixtures"
V2 = FIXDIR / "sample_v2.json"
V1 = FIXDIR / "sample_data.json"
NEW_SECTIONS = ["sec-health", "sec-modules", "sec-timemachine", "sec-knowledge", "sec-defects", "sec-complexity"]
OLD_SECTIONS = ["hero", "sec-story", "sec-layers", "sec-eras", "sec-erosion", "sec-faults", "sec-bedrock",
                "sec-fossils", "sec-pulse"]
V2_KEYS = ["health", "modules", "module_coupling", "timeline", "knowledge", "defects", "complexity"]


@pytest.fixture(scope="module")
def v2():
    return json.loads(V2.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def v1():
    return json.loads(V1.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def out_en(v2):
    return render_html(v2, "en")


def _embedded(html):
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    assert m
    return json.loads(m.group(1))


def _app_js(html):
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert scripts
    return scripts[-1]


def test_oz021_all_section_ids(out_en):
    for sid in NEW_SECTIONS + OLD_SECTIONS:
        assert f'id="{sid}"' in out_en, sid


def test_oz021_health_is_first_section_after_hero(out_en):
    ids = re.findall(r'<section id="(sec-[a-z]+)"', out_en)
    assert ids[0] == "sec-health" and len(ids) == 14
    assert out_en.index('id="hero"') < out_en.index('id="sec-health"')


def test_oz021_no_external_urls(out_en):
    assert not re.findall(r'(?:src|href)\s*=\s*["\']?\s*(?:https?:)?//', out_en, re.I)
    for bad in ("http://", "https://", "@import", "url("):
        assert bad not in out_en, bad


def test_oz021_embedded_json_equality(v2, out_en):
    assert _embedded(out_en) == v2


def test_oz021_script_close_escaped(v2):
    d = copy.deepcopy(v2)
    d["meta"]["repo_name"] = "x</script><script>alert(1)</script>"
    d["story"] = ["a <!-- b </SCRIPT> c"]
    d["knowledge"]["authors"][0]["name"] = "</script><b>"
    out = render_html(d, "en")
    assert "</script><script>alert" not in out
    assert out.count("</script>") == 2
    assert _embedded(out) == d


@pytest.mark.parametrize("lang,needle", [("tr", "Zaman makinesi"), ("en", "Time machine")])
def test_oz021_languages(v2, lang, needle):
    out = render_html(v2, lang)
    assert f'lang="{lang}"' in out and needle in out
    # tüm yeni anahtarlar iki dilde de tanımlı
    assert "Bilgi kaybı" in out and "Knowledge loss" in out


def test_oz021_i18n_keys_complete_in_both_languages():
    js = (Path(__file__).parent.parent / "strata" / "templates" / "js" / "03-i18n.js").read_text(encoding="utf-8")
    pairs = re.findall(r"\bL\('([a-z0-9_]+)',", js)
    assert len(pairs) > 250 and len(pairs) == len(set(pairs))
    used = set()
    for f in (Path(__file__).parent.parent / "strata" / "templates" / "js").glob("*.js"):
        used |= set(re.findall(r"\bt\('([a-z0-9_]+)'", f.read_text(encoding="utf-8")))
    html = (Path(__file__).parent.parent / "strata" / "templates" / "report.html").read_text(encoding="utf-8")
    used |= set(re.findall(r'data-ia?="([a-z0-9_]+)"', html))
    dynamic_prefix = {"bf_", "grade_", "h_", "kind_", "nav_"}
    missing = sorted(k for k in used if k not in pairs and k not in dynamic_prefix)
    assert not missing, missing


@pytest.mark.parametrize("drop", [[], ["health"], ["timeline"], ["knowledge", "defects"], V2_KEYS])
def test_oz021_renders_with_missing_v2_keys(v2, drop):
    d = {k: v for k, v in v2.items() if k not in drop}
    out = render_html(d, "tr")
    assert _embedded(out) == d
    for sid in NEW_SECTIONS:
        assert f'id="{sid}"' in out


def test_oz021_v1_only_and_empty(v1):
    out = render_html(v1, "en")
    assert _embedded(out) == v1 and 'id="sec-health"' in out
    assert render_html({}, "en") and render_html({"meta": {}}, "tr")
    assert _embedded(render_html({}, "en")) == {}


def test_oz021_size_budget(v2, out_en):
    data_size = len(json.dumps(v2, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    assert len(out_en.encode("utf-8")) < data_size + 400 * 1024


def test_oz021_features_present_in_script(out_en):
    js = _app_js(out_en)
    for needle in ("IntersectionObserver", "requestAnimationFrame", "history.replaceState", "#file=",
                   "prefers-reduced-motion", "aria-label", "role:'combobox'", "beforeprint", "'Escape'",
                   "ArrowLeft", "section=", "author="):
        assert needle in js or needle in out_en, needle
    for needle in ("@media print", "prefers-reduced-motion", "prefers-color-scheme", ":focus-visible", "data-theme"):
        assert needle in out_en, needle


def test_oz021_templates_split_and_packaged():
    root = Path(__file__).parent.parent
    assert (root / "strata/templates/js").is_dir() and (root / "strata/templates/css").is_dir()
    cfg = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert "templates/**" in cfg


@pytest.mark.skipif(shutil.which("node") is None, reason="node yok")
def test_oz021_js_syntax(out_en, tmp_path):
    f = tmp_path / "app.js"
    f.write_text(_app_js(out_en), encoding="utf-8")
    r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_oz021_unicode_and_xss_title(v2):
    d = copy.deepcopy(v2)
    d["meta"]["repo_name"] = "çğıöşü<b>"
    out = render_html(d, "tr")
    assert "<title>Strata — çğıöşü&lt;b&gt;</title>" in out
