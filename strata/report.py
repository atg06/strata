"""OZ-003 / OZ-021 — Tek dosyalık HTML rapor üretici.

Şablon parçalara bölünmüştür: ``templates/report.html`` (iskelet),
``templates/css/*.css`` ve ``templates/js/*.js`` (ada göre sıralı birleştirilir).
Çıktı tek dosyadır: CSS ve JS satır içi gömülür, dış kaynak yoktur.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

_DIR = Path(__file__).parent / "templates"
_TEMPLATE = _DIR / "report.html"
_TOKEN = re.compile(r"__(LANG|TITLE|DATA|CSS|JS)__")


def _embed_json(data: dict) -> str:
    """JSON'u <script> içine güvenle gömmek için kaçışlar."""
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    raw = raw.replace("</", "<\\/").replace("<!--", "\\u003c!--")
    return raw.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def _bundle(sub: str, ext: str) -> str:
    parts = sorted((_DIR / sub).glob(f"*.{ext}"))
    return "\n".join(p.read_text(encoding="utf-8").rstrip() for p in parts)


def render_html(data: dict, lang: str = "tr") -> str:
    """Analiz verisini şablona gömüp tek dosyalık HTML döndürür."""
    if lang not in ("tr", "en"):
        lang = "tr"
    template = _TEMPLATE.read_text(encoding="utf-8")
    name = str((data.get("meta") or {}).get("repo_name") or "repo")
    js = "(function(){\n'use strict';\n" + _bundle("js", "js") + "\n})();"
    values = {
        "LANG": lang,
        "TITLE": html.escape(f"Strata — {name}"),
        "DATA": _embed_json(data),
        "CSS": _bundle("css", "css"),
        "JS": js,
    }
    # Tek geçiş: veri içindeki "__TITLE__" gibi metinler yeniden işlenmez.
    return _TOKEN.sub(lambda m: values[m.group(1)], template)
