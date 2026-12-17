"""OZ-020: karşılaştırma için küçük, satır içi CSS'li, dış URL'siz tek sayfa."""
from __future__ import annotations

import html

from ..analyzers.story import fmt_num

_CSS = ("body{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;margin:0;padding:2rem;"
        "background:#fafaf7;color:#1c1b19}main{max-width:860px;margin:0 auto}"
        "h1{font-size:1.6rem;margin:0 0 .25rem}h2{font-size:1.1rem;margin:2rem 0 .5rem}"
        "table{border-collapse:collapse;width:100%;background:#fff;border:1px solid #e3e0d8}"
        "th,td{padding:.45rem .7rem;text-align:right;border-bottom:1px solid #eeebe3}"
        "th:first-child,td:first-child{text-align:left}th{background:#f2efe7;font-weight:600}"
        ".up{color:#1a7f37}.down{color:#b3261e}.flat{color:#6b6860}code{font:13px ui-monospace,Menlo,monospace}"
        ".sub{color:#6b6860;margin:0}@media(prefers-color-scheme:dark){body{background:#17171a;color:#e8e6df}"
        "table{background:#1f1f23;border-color:#34343a}th{background:#2a2a30}td,th{border-color:#34343a}}")

# bu metriklerde artış kötüdür
_BAD_UP = {"abandoned_pct"}


def _cls(key: str, d) -> str:
    if not d:
        return "flat"
    good = d > 0
    if key in _BAD_UP:
        good = not good
    return "up" if good else "down"


def render_compare_html(delta: dict, lang: str = "en") -> str:
    tr = lang == "tr"
    N = lambda x, d=0: fmt_num(x, lang, d)  # noqa: E731
    e = html.escape
    rows = []
    for r in delta["metrics"]:
        d = 1 if r.get("decimals") else 0
        fa = "-" if r["a"] is None else N(r["a"], d)
        fb = "-" if r["b"] is None else N(r["b"], d)
        dv = r["delta"]
        ds = "-" if dv is None else ("+" if dv > 0 else "-" if dv < 0 else "") + N(abs(dv), d)
        rows.append(f'<tr><td>{e(r["label_tr" if tr else "label_en"])}</td><td>{fa}</td><td>{fb}</td>'
                    f'<td class="{_cls(r["key"], dv)}">{ds}</td></tr>')

    def lst(items, fmt=lambda x: f"<code>{e(str(x))}</code>"):
        return "<ul>" + "".join(f"<li>{fmt(i)}</li>" for i in items) + "</ul>" if items else "<p class=\"sub\">-</p>"

    a, b = delta["a"], delta["b"]
    sub = f'{e(str(a.get("repo") or "A"))} ({e(str(a.get("date") or ""))}) → {e(str(b.get("repo") or "B"))} ({e(str(b.get("date") or ""))})'
    t = {
        "title": "Strata karşılaştırması" if tr else "Strata comparison",
        "metric": "Metrik" if tr else "Metric", "delta": "Fark" if tr else "Delta",
        "new": "Yeni hotspot'lar" if tr else "New hotspots",
        "gone": "Kaybolan hotspot'lar" if tr else "Gone hotspots",
        "own": "Değişen sahiplik" if tr else "Ownership changes",
    }
    return (f'<!DOCTYPE html>\n<html lang="{"tr" if tr else "en"}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(t["title"])}</title><style>{_CSS}</style></head><body><main>'
            f'<h1>{e(t["title"])}</h1><p class="sub">{sub}</p>'
            f'<h2>{e(t["metric"])}</h2><table><thead><tr><th>{e(t["metric"])}</th><th>A</th><th>B</th>'
            f'<th>{e(t["delta"])}</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'
            f'<h2>{e(t["new"])}</h2>{lst(delta["new_hotspots"])}'
            f'<h2>{e(t["gone"])}</h2>{lst(delta["gone_hotspots"])}'
            f'<h2>{e(t["own"])}</h2>'
            f'{lst(delta["ownership_changes"], lambda c: f"<code>{e(str(c["path"]))}</code>: {e(str(c["from"]))} → {e(str(c["to"]))}")}'
            f'</main></body></html>\n')
