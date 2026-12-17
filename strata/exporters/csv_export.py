"""OZ-020: bölüm başına CSV (UTF-8, BOM'suz, virgül ayraçlı, Excel uyumlu)."""
from __future__ import annotations

import csv
import os

# dosya adı -> (veri yolu, sütunlar)
SECTIONS = {
    "hotspots.csv": (("hotspots",),
                     ["path", "kind", "churn", "lines", "commits", "authors", "complexity",
                      "complexity_mean", "score", "score_v1"]),
    "coupling.csv": (("coupling",), ["a", "b", "together", "confidence"]),
    "ownership_authors.csv": (("ownership", "authors"),
                              ["name", "commits", "added", "deleted", "share", "files_owned"]),
    "fossils.csv": (("fossils",), ["path", "oldest_line_date", "median_age_days", "lines"]),
    "defects_files.csv": (("defects", "files"),
                          ["path", "kind", "fix_commits", "commits", "fix_ratio", "risk"]),
    "knowledge_abandoned.csv": (("knowledge", "abandoned"),
                                ["path", "kind", "owner", "lines", "last_touch"]),
    "complexity_files.csv": (("complexity", "files"), ["path", "kind", "total", "mean", "max"]),
    "health_components.csv": (("health", "components"),
                              ["id", "label", "score", "weight", "value", "explanation", "advice"]),
}


def _dig(data: dict, path: tuple):
    cur = data
    for k in path:
        if not isinstance(cur, dict):
            return []
        cur = cur.get(k)
    return cur if isinstance(cur, list) else []


def _safe(v):
    """Excel formül enjeksiyonuna karşı: =,+,-,@ ile başlayan (sayı olmayan) metne ' ekler."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") and not _isnum(v):
        return "'" + v
    return v


def _isnum(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


def write_csvs(data: dict, directory: str) -> list[str]:
    """Her bölümü ayrı CSV olarak yazar; yazılan dosya yollarını döndürür."""
    os.makedirs(directory, exist_ok=True)
    written = []
    for name, (path, cols) in SECTIONS.items():
        out = os.path.join(directory, name)
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for row in _dig(data, path):
                if isinstance(row, dict):
                    w.writerow([_safe(row.get(c, "")) if row.get(c) is not None else "" for c in cols])
        written.append(out)
    return written
