"""OZ-003 — HTML rapor testleri."""
import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from strata.report import render_html

FIX = Path(__file__).parent / "fixtures" / "sample_data.json"
SECTIONS = ["hero", "sec-story", "sec-layers", "sec-eras", "sec-erosion",
            "sec-faults", "sec-bedrock", "sec-fossils", "sec-pulse"]


@pytest.fixture(scope="module")
def data():
    return json.loads(FIX.read_text(encoding="utf-8"))


def _embedded(html):
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    assert m, "gömülü veri yok"
    return json.loads(m.group(1))


def test_returns_html(data):
    out = render_html(data)
    assert out.lstrip().startswith("<!DOCTYPE html>")
    assert "</html>" in out and 'lang="tr"' in out


def test_embedded_json_roundtrip(data):
    assert _embedded(render_html(data)) == data


def test_no_external_resources(data):
    out = render_html(data)
    assert not re.findall(r'(?:src|href)\s*=\s*["\']?\s*(?:https?:)?//', out, re.I)
    assert "http://" not in out and "https://" not in out
    assert "@import" not in out and "url(" not in out


def test_script_injection_escaped(data):
    d = copy.deepcopy(data)
    d["meta"]["repo_name"] = "x</script><script>alert(1)</script>"
    d["story"] = ["a <!-- b </SCRIPT> c"]
    out = render_html(d)
    assert "</script><script>alert" not in out
    assert out.count("</script>") == 2  # veri + uygulama betiği
    assert _embedded(out) == d
    assert "<title>Strata — x&lt;/script&gt;" in out


def test_lang_en(data):
    out = render_html(data, lang="en")
    assert 'lang="en"' in out and "Fault lines" in out
    assert "Codebase biography" in out


def test_lang_invalid_falls_back_to_tr(data):
    assert 'lang="tr"' in render_html(data, lang="xx")


def test_empty_lists_do_not_crash():
    d = {"meta": {"repo_name": "bos"}, "strata": [], "weekly": [],
         "layers": {"years": [], "series": []}, "hotspots": [], "coupling": [],
         "ownership": {"bus_factor": 0, "authors": [], "files": []},
         "fossils": [], "pulse": [], "story": []}
    out = render_html(d)
    assert _embedded(out) == d
    assert render_html({}) and render_html({"meta": {}})


def test_all_section_ids_present(data):
    out = render_html(data)
    for sid in SECTIONS:
        assert f'id="{sid}"' in out, sid


def test_theme_print_and_a11y(data):
    out = render_html(data)
    for needle in ("prefers-color-scheme", "@media print", "aria-label", 'name="viewport"',
                   "max-width:760px", "data-theme"):
        assert needle in out, needle


def test_unicode_preserved(data):
    d = copy.deepcopy(data)
    d["meta"]["repo_name"] = "çğıöşü-项目"
    assert "çğıöşü-项目" in render_html(d)


def test_template_in_package_data():
    cfg = (Path(__file__).parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    assert "package-data" in cfg and "templates/*" in cfg


@pytest.mark.skipif(shutil.which("node") is None, reason="node yok")
def test_js_syntax_node_check(data, tmp_path):
    out = render_html(data)
    scripts = re.findall(r"<script>(.*?)</script>", out, re.S)
    assert scripts
    f = tmp_path / "app.js"
    f.write_text(scripts[-1], encoding="utf-8")
    r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
