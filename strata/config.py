"""OZ-013: `.strata.toml` yapılandırması (CLI bayrakları config'i ezer)."""
from __future__ import annotations

import ast
import os
import re
from dataclasses import dataclass, field, replace
from typing import Optional

try:  # py3.11+
    import tomllib as _toml
except ImportError:  # py3.10: basit ayrıştırıcı
    _toml = None


class ConfigError(Exception):
    pass


@dataclass
class Config:
    exclude: list = field(default_factory=list)
    include: list = field(default_factory=list)
    path: str = ""
    lang: Optional[str] = None
    include_bots: bool = False
    aliases: dict = field(default_factory=dict)
    thresholds: dict = field(default_factory=dict)
    cache: bool = True
    use_default_excludes: bool = True


_KV = re.compile(r'^\s*("(?:[^"\\]|\\.)*"|\'[^\']*\'|[A-Za-z0-9_.\-]+)\s*=\s*(.*)$')


def _strip_comment(line: str) -> str:
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q and line[i - 1] != "\\":
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#":
            return line[:i]
    return line


def _value(raw: str):
    raw = raw.strip()
    if raw in ("true", "false"):
        return raw == "true"
    try:
        return ast.literal_eval(raw)
    except (ValueError, SyntaxError):
        raise ConfigError(f"invalid value: {raw}")


def _key(raw: str) -> str:
    raw = raw.strip()
    if raw[:1] in "\"'":
        return ast.literal_eval(raw)
    return raw


def parse_simple_toml(text: str) -> dict:
    """tomllib yokken yeterli alt küme: key=değer, diziler (çok satırlı olabilir),
    [tablo] başlıkları, tırnaklı anahtarlar, # yorumlar."""
    out: dict = {}
    cur = out
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = _strip_comment(lines[i]).strip()
        i += 1
        if not line:
            continue
        if line.startswith("[") and line.endswith("]") and not line.startswith("[["):
            cur = out
            for part in line[1:-1].split("."):
                cur = cur.setdefault(_key(part), {})
            continue
        m = _KV.match(line)
        if not m:
            raise ConfigError(f"line {i}: could not parse: {line}")
        k, v = _key(m.group(1)), m.group(2).strip()
        while v.count("[") > v.count("]") and i < len(lines):  # çok satırlı dizi
            v += " " + _strip_comment(lines[i]).strip()
            i += 1
        cur[k] = _value(v)
    return out


def _parse(text: str) -> dict:
    if _toml is not None:
        try:
            return _toml.loads(text)
        except _toml.TOMLDecodeError as e:
            raise ConfigError(str(e))
    return parse_simple_toml(text)


def _list(v, name) -> list:
    if isinstance(v, str):
        return [v]
    if isinstance(v, list) and all(isinstance(x, str) for x in v):
        return list(v)
    raise ConfigError(f"'{name}' must be a list of strings")


def from_dict(d: dict) -> Config:
    cfg = Config()
    if "exclude" in d:
        cfg.exclude = _list(d["exclude"], "exclude")
    if "include" in d:
        cfg.include = _list(d["include"], "include")
    if "path" in d:
        cfg.path = str(d["path"])
    if "lang" in d:
        if d["lang"] not in ("tr", "en"):
            raise ConfigError("'lang' must be 'tr' or 'en'")
        cfg.lang = d["lang"]
    for k in ("include_bots", "cache", "use_default_excludes"):
        if k in d:
            if not isinstance(d[k], bool):
                raise ConfigError(f"'{k}' must be true or false")
            setattr(cfg, k, d[k])
    if "aliases" in d:
        if not isinstance(d["aliases"], dict):
            raise ConfigError("'aliases' must be a table")
        cfg.aliases = {str(k): str(v) for k, v in d["aliases"].items()}
    if "thresholds" in d:
        if not isinstance(d["thresholds"], dict):
            raise ConfigError("'thresholds' must be a table")
        cfg.thresholds = dict(d["thresholds"])
    return cfg


def load_config(repo: str, path: Optional[str] = None) -> Config:
    """path verilmişse zorunlu; yoksa <repo>/.strata.toml varsa okunur, yoksa varsayılan."""
    if path:
        if not os.path.isfile(path):
            raise ConfigError(f"config file not found: {path}")
        f = path
    else:
        f = os.path.join(str(repo), ".strata.toml")
        if not os.path.isfile(f):
            return Config()
    try:
        with open(f, encoding="utf-8") as fh:
            try:
                return from_dict(_parse(fh.read()))
            except ConfigError as e:
                raise ConfigError(f"{f}: {e}")
    except (OSError, UnicodeDecodeError) as e:
        raise ConfigError(f"could not read: {f}: {e}")


def merge_cli(cfg: Config, exclude=None, include=None, path=None, lang=None,
              include_bots=False, no_cache=False) -> Config:
    """CLI'da verilen değerler config'i ezer (listeler değiştirilir, eklenmez)."""
    out = replace(cfg)
    if exclude:
        out.exclude = list(exclude)
    if include:
        out.include = list(include)
    if path:
        out.path = path
    if lang:
        out.lang = lang
    if include_bots:
        out.include_bots = True
    if no_cache:
        out.cache = False
    return out
