"""OZ-020: shields.io tarzı düz SVG rozet (dış bağlantısız, bağımlılıksız)."""
from __future__ import annotations

from xml.sax.saxutils import escape

COLORS = {"green": "#4c1", "yellowgreen": "#97ca00", "yellow": "#dfb317",
          "orange": "#fe7d37", "red": "#e05d44", "grey": "#9f9f9f"}
GRADE_COLOR = {"A": "green", "B": "yellowgreen", "C": "yellow", "D": "orange", "F": "red"}
METRICS = ("health", "bus-factor", "abandoned")


def _w(text: str) -> int:
    """Verdana 11px için kaba genişlik tahmini."""
    n = 0.0
    for ch in text:
        n += 4.0 if ch in "il.,:;|!' " else 9.0 if ch in "mwMW" else 7.2 if ch.isupper() or ch.isdigit() else 6.2
    return int(n) + 10


def badge_value(data: dict, metric: str = "health") -> tuple[str, str, str]:
    """(sol etiket, sağ metin, renk adı)."""
    if metric == "bus-factor":
        bf = (data.get("ownership") or {}).get("bus_factor")
        if not isinstance(bf, int):
            return "bus factor", "n/a", "grey"
        return "bus factor", str(bf), ("green" if bf >= 4 else "yellowgreen" if bf == 3
                                       else "yellow" if bf == 2 else "red")
    if metric == "abandoned":
        r = (data.get("knowledge") or {}).get("abandoned_ratio")
        if not isinstance(r, (int, float)):
            return "abandoned", "n/a", "grey"
        col = ("green" if r <= 0.10 else "yellowgreen" if r <= 0.25 else "yellow" if r <= 0.40
               else "orange" if r <= 0.60 else "red")
        return "abandoned", f"{int(round(r * 100))}%", col
    h = data.get("health") or {}
    if not isinstance(h.get("score"), (int, float)):
        return "health", "n/a", "grey"
    g = str(h.get("grade", "?"))
    return "health", f"{int(round(h['score']))} {g}", GRADE_COLOR.get(g, "grey")


def render_badge(data: dict, metric: str = "health") -> str:
    left_t = "strata"
    label, value, color = badge_value(data, metric)
    right_t = f"{label} {value}"
    lw, rw = _w(left_t), _w(right_t)
    total = lw + rw
    fill = COLORS[color]
    title = escape(f"{left_t}: {right_t}")
    lt, rt = escape(left_t), escape(right_t)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="20" role="img" aria-label="{title}">'
        f'<title>{title}</title>'
        f'<linearGradient id="s" x2="0" y2="100%"><stop offset="0" stop-color="#bbb" stop-opacity=".1"/>'
        f'<stop offset="1" stop-opacity=".1"/></linearGradient>'
        f'<clipPath id="r"><rect width="{total}" height="20" rx="3" fill="#fff"/></clipPath>'
        f'<g clip-path="url(#r)"><rect width="{lw}" height="20" fill="#555"/>'
        f'<rect x="{lw}" width="{rw}" height="20" fill="{fill}"/>'
        f'<rect width="{total}" height="20" fill="url(#s)"/></g>'
        f'<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">'
        f'<text x="{lw / 2:.1f}" y="15" fill="#010101" fill-opacity=".3">{lt}</text>'
        f'<text x="{lw / 2:.1f}" y="14">{lt}</text>'
        f'<text x="{lw + rw / 2:.1f}" y="15" fill="#010101" fill-opacity=".3">{rt}</text>'
        f'<text x="{lw + rw / 2:.1f}" y="14">{rt}</text></g></svg>\n'
    )
