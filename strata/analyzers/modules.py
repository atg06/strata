"""OZ-014 (modules): Modüller: dizin ağacı ve modül-arası coupling.

Çıktı: {"modules": kök düğüm, "module_coupling": [{a, b, together, confidence}]}.
Düğüm: {path, name, files, lines, churn, commits, authors, owner, owner_share,
bus_factor, hotspot_score, age_median_days, children}. Kök path = "".
"""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
from statistics import median

MAX_DEPTH = 4
MAX_SIBLINGS = 40
COUPLING_DEPTH = 2
COUPLING_LIMIT = 40
MIN_SUPPORT = 3
MAX_MODULES_PER_COMMIT = 30
OTHER = "(other)"


def _bus_factor(files, owners) -> int:
    owned: Counter = Counter()
    for p in files:
        o = owners.get(p)
        if o:
            owned[o[0]] += 1
    total = sum(owned.values())
    if not total:
        return 0
    bus = lost = 0
    for _, n in sorted(owned.items(), key=lambda kv: (-kv[1], kv[0])):
        bus += 1
        lost += n
        if lost > total * 0.5:
            break
    return bus


def _node(path, name, files, ctx, fc, hot, ages, fossil_age) -> dict:
    cache = ctx.cache
    owners = cache.get("owners", {})
    churn = cache.get("file_churn", {})
    fauth = cache.get("file_authors", {})
    lines = sum(max(0, ctx.alive.get(p, 0)) for p in files)
    sha_set: set = set()
    authors: set = set()
    for p in files:
        sha_set.update(fc.get(p, ()))
        authors.update(fauth.get(p, ()))
    own_lines: Counter = Counter()
    for p in files:
        o = owners.get(p)
        if o:
            own_lines[o[0]] += max(0, ctx.alive.get(p, 0)) or 1
    owner, share = None, 0.0
    if own_lines:
        owner, top = max(own_lines.items(), key=lambda kv: (kv[1], kv[0]))
        share = round(top / sum(own_lines.values()), 3)
    ts: list = []
    for p in files:
        ts.extend(ctx.blame_map.get(p) or ())
    age = None
    if ts:
        age = max(0, int((ctx.now - median(ts)) // 86400))
    else:
        fa = [fossil_age[p] for p in files if p in fossil_age]
        if fa:
            age = int(median(fa))
    return {
        "path": path, "name": name, "files": len(files), "lines": lines,
        "churn": sum(churn.get(p, 0) for p in files),
        "commits": len(sha_set), "authors": len(authors),
        "owner": owner, "owner_share": share,
        "bus_factor": _bus_factor(files, owners),
        "hotspot_score": max((hot.get(p, 0.0) for p in files), default=0.0),
        "age_median_days": age, "children": [],
    }


def _build(path, name, files, depth, ctx, fc, hot, fossil_age) -> dict:
    node = _node(path, name, files, ctx, fc, hot, None, fossil_age)
    if depth >= MAX_DEPTH:
        return node
    groups: dict[str, list] = defaultdict(list)
    for p in files:
        parts = p.split("/")
        if len(parts) > depth + 1:
            groups[parts[depth]].append(p)
    items = sorted(groups.items(),
                   key=lambda kv: (-sum(ctx.alive.get(p, 0) for p in kv[1]), kv[0]))
    extra = None
    if len(items) > MAX_SIBLINGS:
        keep, rest = items[:MAX_SIBLINGS - 1], items[MAX_SIBLINGS - 1:]
        other_files = [p for _, fs in rest for p in fs]
        opath = f"{path}/{OTHER}" if path else OTHER
        extra = _node(opath, OTHER, other_files, ctx, fc, hot, None, fossil_age)
        items = keep
    for seg, fs in items:
        cpath = f"{path}/{seg}" if path else seg
        node["children"].append(_build(cpath, seg, fs, depth + 1, ctx, fc, hot, fossil_age))
    if extra:
        node["children"].append(extra)
    return node


def _coupling(ctx) -> list[dict]:
    changed: Counter = Counter()
    pairs: Counter = Counter()
    for c in ctx.commits:
        mods = set()
        for ch in c.changes:
            if ch.path in ctx.alive:
                parts = ch.path.split("/")[:-1][:COUPLING_DEPTH]
                if parts:
                    mods.add("/".join(parts))
        if not mods or len(mods) > MAX_MODULES_PER_COMMIT:
            continue
        for m in mods:
            changed[m] += 1
        for a, b in combinations(sorted(mods), 2):
            pairs[(a, b)] += 1
    rows = [{"a": a, "b": b, "together": t,
             "confidence": round(t / min(changed[a], changed[b]), 3)}
            for (a, b), t in pairs.items() if t >= MIN_SUPPORT]
    rows.sort(key=lambda r: (-r["together"], -r["confidence"], r["a"], r["b"]))
    return rows[:COUPLING_LIMIT]


def run(ctx) -> dict:
    if not ctx.commits and not ctx.alive:
        return {}
    files = sorted(p for p in ctx.alive)
    fc: dict[str, list] = defaultdict(list)
    for i, c in enumerate(ctx.commits):
        seen = set()
        for ch in c.changes:
            if ch.path in ctx.alive and ch.path not in seen:
                seen.add(ch.path)
                fc[ch.path].append(i)
    hot = {h["path"]: h.get("score", 0.0) for h in ctx.data.get("hotspots", []) or []}
    fossil_age = {f["path"]: f["median_age_days"]
                  for f in ctx.data.get("fossils", []) or []
                  if "median_age_days" in f}
    root = _build("", "", files, 0, ctx, fc, hot, fossil_age)
    return {"modules": root, "module_coupling": _coupling(ctx)}
