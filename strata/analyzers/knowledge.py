"""OZ-016 (knowledge): Bilgi kaybı: ayrılan yazarlar, terk edilmiş maden, bilgi adaları.

"Ayrıldı" tanımı (iki koşul birlikte):
  1. yazarın son commit'i `now`dan en az `inactive_days` (varsayılan 180,
     ctx.config.thresholds["inactive_days"]) gün eski,
  2. yazarın son commit'i, deponun son commit'inden en az 90 gün eski.
İkinci koşul ölü/arşivlenmiş depoda herkesi "ayrılmış" saymamak içindir: depo
kendisi uzun süredir durgunsa kimse ayrılmış değil, proje durmuştur.

Bilgi adacığı: dizin derinliği 2 modül (ör. "src/api"), >= 3 yaşayan dosya ve tek
yazarın modül dosyalarındaki commit payı >= %80 (ctx.cache["file_authors"]).
"""
from __future__ import annotations

import datetime as _dt
from collections import Counter, defaultdict

from ..filekind import kind as _kind

DAY = 86400
GONE_REPO_DAYS = 90
ISLAND_SHARE = 0.80
ISLAND_MIN_FILES = 3


def _iso(ts: int) -> str:
    return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).strftime("%Y-%m-%d")


def module_of(path: str, depth: int = 2) -> str:
    parts = path.split("/")[:-1]
    return "/".join(parts[:depth]) if parts else "."


def run(ctx) -> dict:
    cache = ctx.cache
    owners = cache.get("owners", {})
    first = cache.get("author_first", {})
    last = cache.get("author_last", {})
    file_authors = cache.get("file_authors", {})
    inactive_days = int(ctx.config.thresholds.get("inactive_days", 180))
    repo_last = max(last.values()) if last else 0

    def gone(a: str) -> bool:
        t = last.get(a, 0)
        return (t < ctx.now - inactive_days * DAY) and (t < repo_last - GONE_REPO_DAYS * DAY)

    files_owned: Counter = Counter()
    lines_owned: Counter = Counter()
    mod_lines: Counter = Counter()
    mod_owned: dict[str, Counter] = defaultdict(Counter)
    for p, (author, _share, _tot) in owners.items():
        n = ctx.alive.get(p, 0)
        files_owned[author] += 1
        lines_owned[author] += n
        m = module_of(p)
        mod_lines[m] += n
        mod_owned[m][author] += n

    authors = [{
        "name": a, "first": _iso(first[a]), "last": _iso(last[a]),
        "active": not gone(a), "files_owned": files_owned.get(a, 0),
        "lines_owned": lines_owned.get(a, 0),
    } for a in first]
    authors.sort(key=lambda r: (-r["lines_owned"], r["name"]))

    # terk edilmiş maden
    ab = []
    for p, (author, _s, _t) in owners.items():
        if gone(author):
            ab.append({"path": p, "owner": author, "lines": ctx.alive.get(p, 0),
                       "last_touch": _iso(last[author]), "kind": _kind(p)})
    total_lines = sum(ctx.alive.get(p, 0) for p in owners)
    ab_lines = sum(r["lines"] for r in ab)
    ab.sort(key=lambda r: (-r["lines"], r["path"]))
    # last_touch: dosyaya son dokunma = sahibin değil, dosyayı değiştiren son commit
    touch: dict[str, int] = {}
    wanted = {r["path"] for r in ab[:100]}
    if wanted:
        for c in ctx.commits:
            for ch in c.changes:
                if ch.path in wanted:
                    touch[ch.path] = max(touch.get(ch.path, 0), c.timestamp)
    top = ab[:100]
    for r in top:
        if r["path"] in touch:
            r["last_touch"] = _iso(touch[r["path"]])

    # bilgi adacıkları
    mod_files: dict[str, list[str]] = defaultdict(list)
    for p in ctx.alive:
        mod_files[module_of(p)].append(p)
    islands = []
    for m, fl in mod_files.items():
        if len(fl) < ISLAND_MIN_FILES:
            continue
        cnt: Counter = Counter()
        for p in fl:
            for a, n in file_authors.get(p, {}).items():
                cnt[a] += n
        tot = sum(cnt.values())
        if not tot:
            continue
        a, n = max(cnt.items(), key=lambda kv: (kv[1], kv[0]))
        if n / tot >= ISLAND_SHARE:
            islands.append({"module": m, "owner": a, "share": round(n / tot, 3),
                            "files": len(fl)})
    islands.sort(key=lambda r: (-r["files"], -r["share"], r["module"]))

    # yazar başına bilgi haritası
    kmap = {}
    for a in [x["name"] for x in authors if x["lines_owned"] > 0][:15]:
        rows = [{"module": m, "share": round(c[a] / mod_lines[m], 3)}
                for m, c in mod_owned.items() if c.get(a) and mod_lines[m]]
        rows.sort(key=lambda r: (-r["share"], r["module"]))
        kmap[a] = rows[:5]

    return {"knowledge": {
        "authors": authors,
        "abandoned": top,
        "abandoned_ratio": round(ab_lines / total_lines, 4) if total_lines else 0.0,
        "knowledge_islands": islands,
        "knowledge_map": kmap,
    }}
