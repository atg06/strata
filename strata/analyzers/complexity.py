"""OZ-018 (complexity): dile bağımsız girinti karmaşıklığı (Tornhill) ve trend.

`indent_complexity(text)` satır başı girinti düzeylerini toplar. `run(ctx)`
hotspot'lara `complexity`/`complexity_mean` ekler ve skoru v2 formülüyle
(norm(churn) x norm(complexity)) yeniden hesaplar; v1 skoru `score_v1`de kalır.
"""
from __future__ import annotations

import os
from typing import Optional

from .. import gitreader
from ..filekind import kind as _kind
from .core import _iso_ts

MAX_FILES = 1500
MAX_LINES = 20000
TREND_FILES = 15
TREND_POINTS = 12
TREND_GIT_BUDGET = 180
TOP_FILES = 100
TAB = 4


def indent_complexity(text: Optional[str]) -> Optional[dict]:
    """{total, mean, max, lines}; binary (NUL) ise None. Boş satırlar atlanır."""
    if text is None or "\0" in text:
        return None
    indents: list[int] = []
    for ln in text.split("\n"):
        s = ln.rstrip("\r")
        if not s.strip():
            continue
        n = 0
        for ch in s:
            if ch == " ":
                n += 1
            elif ch == "\t":
                n += TAB - (n % TAB)
            else:
                break
        indents.append(n)
    if not indents:
        return {"total": 0.0, "mean": 0.0, "max": 0.0, "lines": 0}
    cnt: dict[int, int] = {}
    for i in indents:
        cnt[i] = cnt.get(i, 0) + 1
    distinct = sorted(cnt)
    cands: dict[int, int] = {}  # fark -> destek (uç satır sayılarının küçüğü)
    prev = 0 if distinct[0] > 0 else None
    for a in distinct:
        if prev is not None and a > prev:
            sup = min(cnt.get(prev, cnt[a]), cnt[a])
            cands[a - prev] = max(cands.get(a - prev, 0), sup)
        prev = a
    unit = TAB
    if cands:
        need = 0.03 * len(indents)
        ok = [d for d, s in cands.items() if s >= need]
        # 1 boşluk farkı (hizalama/docstring artığı) birim sayılmaz, tek aday değilse
        unit = min(ok) if ok else max(cands, key=lambda d: (cands[d], -d))
    if unit <= 0:
        unit = TAB
    levels = [i / unit for i in indents]
    total = sum(levels)
    return {"total": round(total, 2), "mean": round(total / len(levels), 3),
            "max": round(max(levels), 2), "lines": len(levels)}


def _read_text(repo: str, path: str) -> Optional[str]:
    full = os.path.join(repo, path)
    try:
        if not os.path.isfile(full) or os.path.islink(full):
            return None
        with open(full, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    if b"\0" in raw[:8000]:
        return None
    return raw.decode("utf-8", "replace")


def _select_files(ctx) -> list[str]:
    cand = [p for p, n in ctx.alive.items() if 0 < n <= MAX_LINES]
    cand.sort(key=lambda p: (-ctx.alive[p], p))
    chosen = cand[:MAX_FILES]
    have = set(chosen)
    for h in ctx.data.get("hotspots") or []:
        p = h["path"]
        if p not in have and 0 < ctx.alive.get(p, 0) <= MAX_LINES:
            chosen.append(p)
            have.add(p)
    return chosen


def _history_names(commits, path: str) -> list[tuple]:
    """[(commit, o günkü dosya adı)] eskiden yeniye. Rename zincirini old_path ile izler."""
    cur = path
    out = []
    for c in reversed(commits):
        for ch in c.changes:
            if ch.path == path:
                out.append((c, cur))
                if ch.old_path:
                    cur = ch.old_path
                break
    out.reverse()
    return out


def _pick(n: int, k: int) -> list[int]:
    if n <= k:
        return list(range(n))
    return sorted({round(i * (n - 1) / (k - 1)) for i in range(k)})


def _trends(ctx, paths: list[str]) -> list[dict]:
    from concurrent.futures import ThreadPoolExecutor
    budget = TREND_GIT_BUDGET
    plan = []                      # (path, [(commit, name)]) — bütçe önceden, sırayla dağıtılır
    for p in paths:
        hist = _history_names(ctx.commits, p)
        picks = []
        for i in _pick(len(hist), TREND_POINTS):
            if budget <= 0:
                break
            budget -= 1
            picks.append(hist[i])
        plan.append((p, picks))
        if budget <= 0:
            break
    jobs = [(c, name) for _, picks in plan for c, name in picks]
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as ex:
        texts = list(ex.map(lambda j: gitreader.show_file(ctx.repo, j[0].sha, j[1]), jobs))
    out, k = [], 0
    for p, picks in plan:
        pts = []
        for c, _name in picks:
            r = indent_complexity(texts[k])
            k += 1
            if r is None:
                continue
            pts.append({"date": _iso_ts(c.timestamp), "total": r["total"], "mean": r["mean"]})
        if pts:
            out.append({"path": p, "points": pts})
    return out


def run(ctx) -> dict:
    results: dict[str, dict] = {}
    for p in _select_files(ctx):
        r = indent_complexity(_read_text(ctx.repo, p))
        if r is not None:
            results[p] = r

    hotspots = ctx.data.get("hotspots") or []
    if hotspots:
        for h in hotspots:
            r = results.get(h["path"])
            h["complexity"] = r["total"] if r else 0.0
            h["complexity_mean"] = r["mean"] if r else 0.0
            h.setdefault("score_v1", h["score"])
        max_ch = max((h["churn"] for h in hotspots), default=0)
        max_cx = max((h["complexity"] for h in hotspots), default=0)
        if max_ch > 0 and max_cx > 0:
            for h in hotspots:
                h["score"] = round(100.0 * (h["churn"] / max_ch) * (h["complexity"] / max_cx), 1)
            hotspots.sort(key=lambda h: (-h["score"], -h["churn"], h["path"]))
        ctx.data["hotspots"] = hotspots

    files = [{"path": p, "total": r["total"], "mean": r["mean"], "max": r["max"], "kind": _kind(p)}
             for p, r in results.items()]
    files.sort(key=lambda f: (-f["total"], f["path"]))
    trend_paths = [h["path"] for h in hotspots[:TREND_FILES]]
    trends = _trends(ctx, trend_paths) if trend_paths else []
    return {"complexity": {"files": files[:TOP_FILES], "trends": trends},
            "hotspots": hotspots} if hotspots else \
        {"complexity": {"files": files[:TOP_FILES], "trends": trends}}
