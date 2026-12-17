"""OZ-020: iki --json çıktısı arasındaki fark (saf fonksiyon)."""
from __future__ import annotations

from typing import Optional

TOP_HOT = 10
MAX_OWN = 25


def _get(d: dict, *path):
    cur = d
    for k in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def _row(key, tr, en, a, b, decimals=False):
    delta = None if (a is None or b is None) else round(b - a, 4)
    return {"key": key, "label_tr": tr, "label_en": en, "a": a, "b": b, "delta": delta,
            "decimals": decimals}


def _health_comp(d: dict, cid: str) -> Optional[float]:
    for c in _get(d, "health", "components") or []:
        if isinstance(c, dict) and c.get("id") == cid:
            return c.get("score")
    return None


def diff_reports(a: dict, b: dict) -> dict:
    """A (eski) ve B (yeni) arasındaki delta."""
    pa = lambda *p: _get(a, *p)  # noqa: E731
    pb = lambda *p: _get(b, *p)  # noqa: E731
    ar_a, ar_b = pa("knowledge", "abandoned_ratio"), pb("knowledge", "abandoned_ratio")
    metrics = [
        _row("health", "Sağlık skoru", "Health score", pa("health", "score"), pb("health", "score")),
        _row("bus_factor", "Bus factor", "Bus factor", pa("ownership", "bus_factor"), pb("ownership", "bus_factor")),
        _row("commits", "Commit", "Commits", pa("meta", "commits"), pb("meta", "commits")),
        _row("authors", "Yazar", "Authors", pa("meta", "authors"), pb("meta", "authors")),
        _row("files_alive", "Yaşayan dosya", "Files alive", pa("meta", "files_alive"), pb("meta", "files_alive")),
        _row("lines_alive", "Yaşayan satır", "Lines alive", pa("meta", "lines_alive"), pb("meta", "lines_alive")),
        _row("abandoned_pct", "Terk oranı (%)", "Abandoned (%)",
             None if ar_a is None else round(ar_a * 100, 1),
             None if ar_b is None else round(ar_b * 100, 1), decimals=True),
    ]
    top_a = [h["path"] for h in (a.get("hotspots") or [])[:TOP_HOT] if isinstance(h, dict)]
    top_b = [h["path"] for h in (b.get("hotspots") or [])[:TOP_HOT] if isinstance(h, dict)]
    own_a = {f["path"]: f.get("owner") for f in (_get(a, "ownership", "files") or []) if isinstance(f, dict)}
    own_b = {f["path"]: f.get("owner") for f in (_get(b, "ownership", "files") or []) if isinstance(f, dict)}
    changes = [{"path": p, "from": own_a[p], "to": own_b[p]} for p in sorted(own_a)
               if p in own_b and own_a[p] != own_b[p]]
    comps = []
    for c in _get(b, "health", "components") or []:
        if isinstance(c, dict) and "id" in c:
            old = _health_comp(a, c["id"])
            comps.append({"id": c["id"], "label": c.get("label", c["id"]), "a": old, "b": c.get("score"),
                          "delta": None if old is None or c.get("score") is None else c["score"] - old})
    return {
        "a": {"repo": pa("meta", "repo_name"), "date": pa("meta", "generated_at"), "grade": pa("health", "grade")},
        "b": {"repo": pb("meta", "repo_name"), "date": pb("meta", "generated_at"), "grade": pb("health", "grade")},
        "metrics": metrics,
        "components": comps,
        "new_hotspots": [p for p in top_b if p not in top_a],
        "gone_hotspots": [p for p in top_a if p not in top_b],
        "ownership_changes": changes[:MAX_OWN],
        "ownership_changes_total": len(changes),
    }
