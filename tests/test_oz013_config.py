"""OZ-013: .strata.toml ve CLI ezme."""
import pytest

from strata import config as C
from strata.cli import main

TOML = '''
# yorum
exclude = ["docs/**", "*.svg"]   # satır sonu yorumu
include = ["src/**"]
path = "src"
lang = "tr"
include_bots = true
cache = false

[aliases]
"Takma Ad" = "Gerçek Ad"
mehmet = "Mehmet Y."

[thresholds]
fail_under = 70
min_bus_factor = 2
'''


def test_load_from_repo(tmp_path):
    (tmp_path / ".strata.toml").write_text(TOML, encoding="utf-8")
    cfg = C.load_config(str(tmp_path))
    assert cfg.exclude == ["docs/**", "*.svg"] and cfg.include == ["src/**"]
    assert cfg.path == "src" and cfg.lang == "tr" and cfg.include_bots is True and cfg.cache is False
    assert cfg.aliases == {"Takma Ad": "Gerçek Ad", "mehmet": "Mehmet Y."}
    assert cfg.thresholds == {"fail_under": 70, "min_bus_factor": 2}


def test_defaults_when_missing(tmp_path):
    cfg = C.load_config(str(tmp_path))
    assert cfg == C.Config() and cfg.cache is True and cfg.lang is None


def test_fallback_parser_matches_tomllib():
    simple = C.parse_simple_toml(TOML)
    assert C.from_dict(simple) == C.from_dict(C._toml.loads(TOML)) if C._toml else True
    assert simple["aliases"]["Takma Ad"] == "Gerçek Ad" and simple["thresholds"]["fail_under"] == 70


def test_fallback_multiline_array_and_comments():
    d = C.parse_simple_toml('exclude = [\n  "a#b", # c\n  "d",\n]\nlang = \'en\'\n')
    assert d == {"exclude": ["a#b", "d"], "lang": "en"}


def test_fallback_used_without_tomllib(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "_toml", None)
    (tmp_path / "c.toml").write_text(TOML, encoding="utf-8")
    assert C.load_config(".", str(tmp_path / "c.toml")).aliases["mehmet"] == "Mehmet Y."


def test_invalid_values(tmp_path):
    p = tmp_path / "c.toml"
    p.write_text('lang = "de"\n')
    with pytest.raises(C.ConfigError):
        C.load_config(".", str(p))
    p.write_text("exclude = 5\n")
    with pytest.raises(C.ConfigError):
        C.load_config(".", str(p))
    with pytest.raises(C.ConfigError):
        C.load_config(".", str(tmp_path / "yok.toml"))


def test_cli_overrides_config():
    cfg = C.Config(exclude=["a"], lang="tr", path="x", cache=True)
    m = C.merge_cli(cfg, exclude=["b"], lang="en", no_cache=True, include_bots=True)
    assert m.exclude == ["b"] and m.lang == "en" and m.cache is False and m.include_bots
    assert m.path == "x" and cfg.exclude == ["a"]  # kaynak değişmez
    assert C.merge_cli(cfg).exclude == ["a"]


def _repo(make_repo):
    make_repo.commit({"src/a.py": "1\n2\n", "docs/x.md": "d\n", "lib/b.py": "1\n"})
    return str(make_repo.path)


def test_cli_flags_and_config_file(make_repo, tmp_path):
    import json
    r = _repo(make_repo)
    (make_repo.path / ".strata.toml").write_text('path = "src"\nlang = "tr"\n')
    out = tmp_path / "o.html"
    assert main([r, "-o", str(out), "--json", str(tmp_path / "o.json"), "--quiet"]) == 0
    d = json.loads((tmp_path / "o.json").read_text(encoding="utf-8"))
    assert d["meta"]["files_alive"] == 1
    # CLI --path config'i ezer
    assert main([r, "-o", str(out), "--json", str(tmp_path / "o2.json"), "--quiet",
                 "--path", "lib", "--no-cache"]) == 0
    d = json.loads((tmp_path / "o2.json").read_text(encoding="utf-8"))
    assert d["hotspots"][0]["path"] == "lib/b.py"


def test_cli_exclude_include_multiple(make_repo, tmp_path):
    import json
    r = _repo(make_repo)
    j = tmp_path / "j.json"
    assert main([r, "-o", str(tmp_path / "o.html"), "--json", str(j), "--quiet",
                 "--exclude", "docs/**", "--exclude", "lib/**"]) == 0
    assert json.loads(j.read_text(encoding="utf-8"))["meta"]["files_alive"] == 1
    assert main([r, "-o", str(tmp_path / "o.html"), "--json", str(j), "--quiet",
                 "--include", "docs/**", "--include", "lib/**", "--include-bots"]) == 0
    assert json.loads(j.read_text(encoding="utf-8"))["meta"]["files_alive"] == 2


def test_cli_bad_config_exits_2(make_repo, tmp_path, capsys):
    r = _repo(make_repo)
    assert main([r, "-o", str(tmp_path / "o.html"), "--config", str(tmp_path / "yok.toml")]) == 2
    assert "config" in capsys.readouterr().err
