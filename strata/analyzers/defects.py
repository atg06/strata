"""OZ-017 (defects): Hata yoğunluğu: commit türü sınıflandırması, fay kırığı.

classify(message) -> fix|feature|refactor|docs|test|chore|perf|style|other
Önce conventional commit öneki, sonra TR/EN anahtar kelimeler (kelime sınırıyla).
risk = fix_ratio * log(1+commits), dosyalar arasında 0-100'e normalize.
"""
from __future__ import annotations

import datetime as _dt
import math
import re
from collections import Counter, defaultdict

from ..filekind import kind as _kind

MIN_COMMITS = 3

_CONV = re.compile(r"^\s*([a-zA-Z]+)(?:\([^)]*\))?!?\s*:")
_CONV_MAP = {"feat": "feature", "fix": "fix", "refactor": "refactor", "docs": "docs",
             "test": "test", "chore": "chore", "build": "chore", "ci": "chore",
             "perf": "perf", "style": "style", "revert": "fix"}

_KEYWORDS = [
    ("fix", r"\b(fix(es|ed|ing)?|bug\w*|hotfix\w*|patch(es|ed)?|revert\w*|crash\w*|"
            r"hata\w*|düzelt\w*|duzelt\w*|onar\w*)\b"),
    ("feature", r"\b(add(s|ed|ing)?|implement\w*|features?|yeni|ekle\w*)\b"),
    ("refactor", r"\b(refactor\w*|clean-?up|restructur\w*|yeniden düzen\w*)"),
    ("docs", r"\b(docs?|readme)\b"),
    ("test", r"\btest\w*"),
    ("chore", r"\b(bump\w*|release\w*|merge\w*|ci|build|deps?|dependenc\w*)\b"),
]
_KW = [(t, re.compile(p, re.IGNORECASE)) for t, p in _KEYWORDS]


def classify(message: str) -> str:
    msg = (message or "").strip()
    m = _CONV.match(msg)
    if m and m.group(1).lower() in _CONV_MAP:
        return _CONV_MAP[m.group(1).lower()]
    first = msg.splitlines()[0] if msg else ""
    for t, rx in _KW:
        if rx.search(first):
            return t
    return "other"


def _quarter(c) -> str:
    d = _dt.datetime.fromtimestamp(c.timestamp + c.tz_offset_minutes * 60, _dt.timezone.utc)
    return f"{d.year}-Q{(d.month - 1) // 3 + 1}"


def run(ctx) -> dict:
    types_by_q: dict[str, Counter] = defaultdict(Counter)
    summary: Counter = Counter()
    fix_by_q: Counter = Counter()
    tot_by_q: Counter = Counter()
    fcommits: Counter = Counter()
    ffix: Counter = Counter()
    for c in ctx.commits:
        t = classify(c.message)
        q = _quarter(c)
        types_by_q[q][t] += 1
        summary[t] += 1
        tot_by_q[q] += 1
        if t == "fix":
            fix_by_q[q] += 1
        for p in {ch.path for ch in c.changes}:
            if p in ctx.alive:
                fcommits[p] += 1
                if t == "fix":
                    ffix[p] += 1
    rows = []
    for p, n in fcommits.items():
        if n < MIN_COMMITS:
            continue
        ratio = ffix[p] / n
        rows.append({"path": p, "fix_commits": ffix[p], "commits": n,
                     "fix_ratio": round(ratio, 3), "kind": _kind(p), "_raw": ratio * math.log(1 + n)})
    mx = max((r["_raw"] for r in rows), default=0)
    for r in rows:
        r["risk"] = round(100 * r.pop("_raw") / mx, 1) if mx else 0.0
    rows.sort(key=lambda r: (-r["risk"], -r["fix_commits"], r["path"]))
    qs = sorted(types_by_q)
    return {"defects": {
        "types_over_time": [{"period": q, "counts": dict(types_by_q[q])} for q in qs],
        "files": rows[:100],
        "summary": dict(summary),
        "fix_ratio_trend": [{"period": q, "ratio": round(fix_by_q[q] / tot_by_q[q], 3)}
                            for q in qs],
    }}
