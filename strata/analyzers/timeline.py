"""OZ-015 (timeline): Zaman makinesi: çeyreklik anlık görüntüler.

Commit geçmişinin yeniden oynatılmasıyla her çeyrek sonu için:
{date, files:{path:{lines, churn, owner}}, authors_active, lines_total}.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

MAX_QUARTERS = 60
TOP_FILES = 200
MAX_BYTES = 1_500_000
ACTIVE_DAYS = 90


def _day(ts: int) -> date:
    return (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=ts)).date()


def _qidx(d: date) -> int:
    return d.year * 4 + (d.month - 1) // 3


def _qend(q: int) -> date:
    y, k = divmod(q, 4)
    m = k * 3 + 3
    nxt = date(y + (m // 12), m % 12 + 1, 1)
    return nxt - timedelta(days=1)


def _sample(qs: list[int], n: int) -> list[int]:
    if len(qs) <= n:
        return qs
    idx = sorted({round(i * (len(qs) - 1) / (n - 1)) for i in range(n)})
    return [qs[i] for i in idx]


def _size(snaps) -> int:
    return len(json.dumps(snaps, ensure_ascii=False, separators=(",", ":")))


def run(ctx) -> dict:
    commits = sorted(ctx.commits, key=lambda c: c.timestamp)
    if not commits:
        return {}
    last_day = _day(commits[-1].timestamp)
    q0, q1 = _qidx(_day(commits[0].timestamp)), _qidx(last_day)
    quarters = _sample(list(range(q0, q1 + 1)), MAX_QUARTERS)
    # her çeyrekteki aktif yazarlar
    q_auth: dict[int, set] = defaultdict(set)
    for c in commits:
        q_auth[_qidx(_day(c.timestamp))].add(c.author)

    lines: dict[str, int] = defaultdict(int)
    churn: dict[str, int] = defaultdict(int)
    added: dict[str, Counter] = defaultdict(Counter)
    snaps: list[dict] = []
    full: list[list] = []  # her anlık için sıralı (path, lines, churn, owner)
    i, n = 0, len(commits)
    for q in quarters:
        end = _qend(q)
        end_ts = int(datetime(end.year, end.month, end.day, 23, 59, 59,
                              tzinfo=timezone.utc).timestamp())
        while i < n and commits[i].timestamp <= end_ts:
            c = commits[i]
            for ch in c.changes:
                lines[ch.path] += ch.added - ch.deleted
                churn[ch.path] += ch.added + ch.deleted
                if ch.added > 0:
                    added[ch.path][c.author] += ch.added
            i += 1
        is_last = q == quarters[-1] and q == q1
        cur = {p: max(0, v) for p, v in lines.items() if v > 0}
        if is_last and ctx.alive:
            cur = {p: v for p, v in ctx.alive.items() if v > 0}
        rows = sorted(cur.items(), key=lambda kv: (-kv[1], kv[0]))
        top = []
        for p, v in rows[:TOP_FILES]:
            cnt = added.get(p)
            owner = max(cnt.items(), key=lambda kv: (kv[1], kv[0]))[0] if cnt else None
            top.append((p, v, churn.get(p, 0), owner))
        snap = {
            "date": (min(end, last_day) if q == q1 else end).isoformat(),
            "authors_active": len(q_auth.get(q, ())),
            "lines_total": sum(cur.values()),
        }
        if q == q1:
            # son anlık: yazarlar son 90 güne göre (kısmi çeyrekte yanıltıcı olmasın)
            cut = last_day - timedelta(days=ACTIVE_DAYS)
            snap["authors_active"] = len({c.author for c in commits
                                          if _day(c.timestamp) > cut})
            if last_day < end:
                qstart = _qend(q - 1) + timedelta(days=1)
                snap["partial"] = True
                snap["period_days"] = (last_day - qstart).days + 1
        snaps.append(snap)
        full.append(top)

    def build(limit: int) -> list[dict]:
        out = []
        for s, top in zip(snaps, full):
            d = dict(s)
            d["files"] = {p: {"lines": v, "churn": ch, "owner": o}
                          for p, v, ch, o in top[:limit]}
            out.append(d)
        return out

    limit = TOP_FILES
    out = build(limit)
    size = _size(out)
    while size > MAX_BYTES and limit > 1:
        limit = max(1, min(limit - 1, int(limit * MAX_BYTES / size * 0.95)))
        out = build(limit)
        size = _size(out)
    return {"timeline": out}
