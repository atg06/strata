"""OZ-010: v1 analizleri (weekly, strata, hotspots, coupling, ownership, layers,
fossils, pulse). Saf fonksiyonlar + `run(ctx)` analizör girişi."""
from __future__ import annotations

import os
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from itertools import combinations
from statistics import median
from typing import Iterable, Optional

from .. import __version__
from ..gitreader import blame_dates
from ..filekind import kind as _kind
from ..model import Commit, FileChange
from .defects import classify as _classify

EPOCH = datetime(1970, 1, 1)
SILENCE_WEEKS = 8
MAX_ERAS = 8
BLAME_LIMIT = 400

DAYS = {
    "tr": ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}


# ---------------------------------------------------------------- yardımcılar
def _local_dt(ts: int, tz_min: int = 0) -> datetime:
    return EPOCH + timedelta(seconds=ts + tz_min * 60)


def _local_date(c: Commit) -> date:
    return _local_dt(c.timestamp, c.tz_offset_minutes).date()


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _iso_ts(ts: int) -> str:
    return _local_dt(ts).date().isoformat()


def normalize_renames(commits: list[Commit]) -> list[Commit]:
    """Geçmişteki tüm yolları en güncel adlarına çevirir (yeni liste döner)."""
    cur: dict[str, str] = {}
    out: list[Commit] = []
    for c in reversed(commits):
        new_changes = []
        pending = []
        for ch in c.changes:
            final = cur.get(ch.path, ch.path)
            new_changes.append(FileChange(final, ch.added, ch.deleted, ch.old_path))
            if ch.old_path:
                pending.append((ch.old_path, final))
        for old, final in pending:
            cur[old] = final
        out.append(Commit(c.sha, c.author, c.email, c.timestamp,
                          c.tz_offset_minutes, c.message, new_changes))
    out.reverse()
    return out


def count_lines(repo: str, path: str) -> int:
    full = os.path.join(repo, path)
    try:
        if not os.path.isfile(full) or os.path.islink(full):
            return 0
        n = 0
        last = b"\n"
        with open(full, "rb") as f:
            first = True
            while True:
                chunk = f.read(1 << 20)
                if not chunk:
                    break
                if first and b"\0" in chunk[:8000]:
                    return 0
                first = False
                n += chunk.count(b"\n")
                last = chunk[-1:]
        if last != b"\n":
            n += 1
        return n
    except OSError:
        return 0


# --------------------------------------------------------------------- weekly
def compute_weekly(commits: list[Commit]) -> list[dict]:
    """Haftalık seri (Pazartesi başlangıçlı); boş haftalar sıfırla doldurulur."""
    if not commits:
        return []
    agg: dict[date, list[int]] = {}
    for c in commits:
        w = _monday(_local_date(c))
        a = agg.setdefault(w, [0, 0, 0])
        a[0] += 1
        for ch in c.changes:
            a[1] += ch.added
            a[2] += ch.deleted
    lo, hi = min(agg), max(agg)
    out = []
    w = lo
    while w <= hi:
        a = agg.get(w, [0, 0, 0])
        out.append({"week": w.isoformat(), "commits": a[0], "added": a[1], "deleted": a[2]})
        w += timedelta(days=7)
    return out


# --------------------------------------------------------------------- strata
_ERA_NAMES = {
    "tr": {"found": "Kuruluş Çağı", "boom": "Büyük Genişleme", "stag": "Durgunluk",
           "rebirth": "Yeniden Doğuş", "mature": "Olgunluk", "dev": "Gelişim Çağı"},
    "en": {"found": "Founding Era", "boom": "Great Expansion", "stag": "Stagnation",
           "rebirth": "Rebirth", "mature": "Maturity", "dev": "Development Era"},
}
# OZ-022: içerikten çağ adları (baskın commit türü / dizin)
_CONTENT_ERA = {
    "tr": {"test": "Test Çağı", "refactor": "Büyük Refaktör", "fix": "Hata Avı",
           "docs": "Belgeleme Dönemi"},
    "en": {"test": "Age of Tests", "refactor": "Great Refactor", "fix": "Bug Hunt",
           "docs": "Documentation Period"},
}
_ERA_MIN_COMMITS = 5
_ERA_SHARE = {"fix": 0.40, "refactor": 0.25, "test": 0.30, "docs": 0.30}  # sınıflanmış commit payı
_TEST_DIRNAMES = {"test", "tests", "__tests__", "spec"}
_DOC_DIRNAMES = {"docs", "doc", "documentation"}


def _content_era(ecs: list, top_dirs: list) -> tuple[str, Optional[str]]:
    """(dominant_type, içerik anahtarı | None)."""
    types = Counter(_classify(c.message) for c in ecs)
    if not types:
        return "other", None
    known = {t: v for t, v in types.items() if t != "other"}
    dominant = max(known.items(), key=lambda kv: (kv[1], kv[0]))[0] if known else "other"
    n = sum(known.values())  # "other" paydaya girmez
    if len(ecs) < _ERA_MIN_COMMITS or n < _ERA_MIN_COMMITS:
        return dominant, None
    score = {}
    for t, th in _ERA_SHARE.items():
        share = types.get(t, 0) / n
        if t == "test" and top_dirs and top_dirs[0].lower() in _TEST_DIRNAMES:
            share += 0.15
        if t == "docs" and top_dirs and top_dirs[0].lower() in _DOC_DIRNAMES:
            share += 0.15
        if share >= th:
            score[t] = share / th
    if not score:
        return dominant, None
    return dominant, max(score.items(), key=lambda kv: (kv[1], kv[0]))[0]


_ROMAN = ["", " II", " III", " IV", " V", " VI", " VII", " VIII"]


def _dense_weeks(weekly: list[dict]) -> tuple[list[date], list[int]]:
    if not weekly:
        return [], []
    m = {date.fromisoformat(w["week"]): w["commits"] for w in weekly}
    lo, hi = min(m), max(m)
    weeks, vals = [], []
    d = lo
    while d <= hi:
        weeks.append(d)
        vals.append(m.get(d, 0))
        d += timedelta(days=7)
    return weeks, vals


def _split_silence(vals: list[int]) -> list[tuple[int, int]]:
    segs: list[tuple[int, int]] = []
    start: Optional[int] = None
    last_active = -1
    for i, v in enumerate(vals):
        if v > 0:
            if start is None:
                start = i
            elif i - last_active - 1 >= SILENCE_WEEKS:
                segs.append((start, last_active))
                start = i
            last_active = i
    if start is not None:
        segs.append((start, last_active))
    return segs


def _split_density(vals: list[int], i0: int, i1: int, win: int = 13,
                   factor: float = 2.5) -> list[tuple[int, int]]:
    n = i1 - i0 + 1
    if n < 2 * win:
        return [(i0, i1)]
    cands = []
    for i in range(i0 + win, i1 - win + 2):
        a = sum(vals[i - win:i]) / win
        b = sum(vals[i:i + win]) / win
        hi, lo = max(a, b), min(a, b)
        if hi >= 1.5 and hi / max(lo, 0.25) >= factor:
            cands.append((hi / max(lo, 0.25), i))
    cands.sort(reverse=True)
    chosen: list[int] = []
    for _, i in cands:
        if all(abs(i - j) >= win for j in chosen):
            chosen.append(i)
    chosen.sort()
    bounds = [i0] + chosen + [i1 + 1]
    return [(bounds[k], bounds[k + 1] - 1) for k in range(len(bounds) - 1)]


def compute_strata(weekly: list[dict], commits: list[Commit], lang: str = "tr") -> list[dict]:
    weeks, vals = _dense_weeks(weekly)
    if not weeks or not commits:
        return []
    segs: list[tuple[int, int]] = []
    for a, b in _split_silence(vals):
        segs.extend(_split_density(vals, a, b))
    # kenarlardaki boş haftaları kırp
    trimmed = []
    for a, b in segs:
        while a < b and vals[a] == 0:
            a += 1
        while b > a and vals[b] == 0:
            b -= 1
        if sum(vals[a:b + 1]) > 0:
            trimmed.append((a, b))
    segs = trimmed
    while len(segs) > MAX_ERAS:
        cs = [sum(vals[a:b + 1]) for a, b in segs]
        k = min(range(len(segs)), key=lambda j: cs[j])
        if k == 0:
            j = 1
        elif k == len(segs) - 1:
            j = k - 1
        else:
            j = k - 1 if cs[k - 1] <= cs[k + 1] else k + 1
        lo, hi = min(j, k), max(j, k)
        segs[lo:hi + 1] = [(segs[lo][0], segs[hi][1])]

    widx = {w: i for i, w in enumerate(weeks)}
    era_commits: list[list[Commit]] = [[] for _ in segs]
    for c in commits:
        wi = widx.get(_monday(_local_date(c)))
        if wi is None:
            continue
        for k, (a, b) in enumerate(segs):
            if a <= wi <= b:
                era_commits[k].append(c)
                break

    rates = [sum(vals[a:b + 1]) / (b - a + 1) for a, b in segs]
    total_c = sum(sum(vals[a:b + 1]) for a, b in segs)
    total_w = sum(b - a + 1 for a, b in segs)
    overall = total_c / max(total_w, 1)
    max_rate = max(rates) if rates else 0
    names_t = _ERA_NAMES.get(lang, _ERA_NAMES["tr"])
    used: Counter = Counter()
    out = []
    for k, (a, b) in enumerate(segs):
        gap = k > 0 and (a - segs[k - 1][1] - 1) >= SILENCE_WEEKS
        r = rates[k]
        if k == 0:
            key = "found"
        elif r < 0.5 * overall:
            key = "stag"
        elif gap:
            key = "rebirth"
        elif r >= 1.5 * overall:
            key = "boom"
        elif k == len(segs) - 1:
            key = "mature"
        else:
            key = "dev"
        ecs = era_commits[k]
        auth = Counter(c.author for c in ecs)
        dirs: Counter = Counter()
        for c in ecs:
            for ch in c.changes:
                top = ch.path.split("/", 1)[0] if "/" in ch.path else "."
                dirs[top] += ch.added + ch.deleted
        top_dirs = [d for d, _ in dirs.most_common(3)]
        dominant, ckey = _content_era(ecs, top_dirs)
        if k == 0 or ckey is None:
            base, ukey = names_t[key], key
        else:
            base, ukey = _CONTENT_ERA.get(lang, _CONTENT_ERA["tr"])[ckey], "c:" + ckey
        nm = base + _ROMAN[min(used[ukey], len(_ROMAN) - 1)]
        used[ukey] += 1
        dates = [_local_date(c) for c in ecs]
        out.append({
            "name": nm,
            "dominant_type": dominant,
            "start": (min(dates) if dates else weeks[a]).isoformat(),
            "end": (max(dates) if dates else weeks[b]).isoformat(),
            "commits": len(ecs),
            "authors": [n for n, _ in auth.most_common(3)],
            "top_dirs": top_dirs,
            "intensity": round(r / max_rate, 3) if max_rate else 0.0,
        })
    return out


# ------------------------------------------------------------------- hotspots
def compute_hotspots(commits: list[Commit], alive_line_counts: dict[str, int],
                     limit: int = 100) -> list[dict]:
    churn: Counter = Counter()
    ccount: Counter = Counter()
    authors: dict[str, set] = defaultdict(set)
    for c in commits:
        seen = set()
        for ch in c.changes:
            if ch.path not in alive_line_counts:
                continue
            churn[ch.path] += ch.added + ch.deleted
            if ch.path not in seen:
                seen.add(ch.path)
                ccount[ch.path] += 1
                authors[ch.path].add(c.author)
    rows = []
    for p, ch in churn.items():
        lines = alive_line_counts[p]
        if lines <= 0 or ch <= 0:
            continue
        rows.append((p, ch, lines, ch * lines))
    if not rows:
        return []
    mx = max(r[3] for r in rows)
    out = [{"path": p, "churn": ch, "lines": ln, "score": round(100.0 * raw / mx, 1),
            "commits": ccount[p], "authors": len(authors[p]), "kind": _kind(p)} for p, ch, ln, raw in rows]
    out.sort(key=lambda r: (-r["score"], -r["churn"], r["path"]))
    return out[:limit]


# ------------------------------------------------------------------- coupling
def compute_coupling(commits: list[Commit], alive, min_support: int = 3,
                     max_files_per_commit: int = 30, limit: int = 60) -> list[dict]:
    changed: Counter = Counter()
    pairs: Counter = Counter()
    for c in commits:
        files = sorted({ch.path for ch in c.changes if ch.path in alive})
        if len(files) > max_files_per_commit or not files:
            continue
        for f in files:
            changed[f] += 1
        for a, b in combinations(files, 2):
            pairs[(a, b)] += 1
    rows = []
    for (a, b), t in pairs.items():
        if t >= min_support:
            rows.append({"a": a, "b": b, "together": t,
                         "confidence": round(t / min(changed[a], changed[b]), 3)})
    rows.sort(key=lambda r: (-r["together"], -r["confidence"], r["a"], r["b"]))
    return rows[:limit]


# ------------------------------------------------------------------ ownership
def compute_ownership(commits: list[Commit], alive, file_limit: int = 200) -> dict:
    a_commits: Counter = Counter()
    a_added: Counter = Counter()
    a_deleted: Counter = Counter()
    per_file: dict[str, Counter] = defaultdict(Counter)
    for c in commits:
        a_commits[c.author] += 1
        for ch in c.changes:
            a_added[c.author] += ch.added
            a_deleted[c.author] += ch.deleted
            if ch.path in alive and ch.added > 0:
                per_file[ch.path][c.author] += ch.added
    owners: dict[str, tuple[str, float, int]] = {}
    owned: Counter = Counter()
    for p, cnt in per_file.items():
        top = max(cnt.items(), key=lambda kv: (kv[1], kv[0]))
        total = sum(cnt.values())
        owners[p] = (top[0], top[1] / total, total)
        owned[top[0]] += 1
    # bus factor
    total_files = len(owners)
    bus = 0
    if total_files:
        lost = 0
        for _, n in sorted(owned.items(), key=lambda kv: (-kv[1], kv[0])):
            bus += 1
            lost += n
            if lost > total_files * 0.5:
                break
    total_added = sum(a_added.values()) or 1
    authors = [{"name": n, "commits": a_commits[n], "added": a_added[n],
                "deleted": a_deleted[n], "share": round(a_added[n] / total_added, 3),
                "files_owned": owned.get(n, 0)} for n in a_commits]
    authors.sort(key=lambda r: (-r["commits"], r["name"]))
    files = sorted(({"path": p, "owner": o, "share": round(s, 3)}
                    for p, (o, s, t) in owners.items()),
                   key=lambda r: (-owners[r["path"]][2], r["path"]))
    return {"bus_factor": bus, "authors": authors, "files": files[:file_limit]}


# --------------------------------------------------------------------- blame
def _added_by_year(commits: list[Commit]) -> dict[str, dict[int, int]]:
    res: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for c in commits:
        y = _local_dt(c.timestamp, c.tz_offset_minutes).year
        for ch in c.changes:
            if ch.added:
                res[ch.path][y] += ch.added
    return res


def select_blame_files(alive: dict[str, int], commits: Optional[list[Commit]] = None,
                       limit: int = BLAME_LIMIT) -> list[str]:
    cand = [p for p, n in alive.items() if n > 0]
    if len(cand) <= limit:
        return cand
    by_lines = sorted(cand, key=lambda p: (-alive[p], p))
    chosen = by_lines[:limit // 2]
    seen = set(chosen)
    if commits:
        for h in compute_hotspots(commits, alive, limit=limit):
            if len(chosen) >= limit:
                break
            if h["path"] not in seen:
                chosen.append(h["path"])
                seen.add(h["path"])
    for p in by_lines:
        if len(chosen) >= limit:
            break
        if p not in seen:
            chosen.append(p)
            seen.add(p)
    return chosen


def collect_blame(repo: str, alive: dict[str, int], commits: Optional[list[Commit]] = None,
                  limit: int = BLAME_LIMIT) -> dict[str, list[int]]:
    from concurrent.futures import ThreadPoolExecutor
    files = select_blame_files(alive, commits, limit)
    out = {}
    # git alt süreçleri GIL'i bırakır; sıra korunur (map), sonuç deterministik kalır.
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as ex:
        for p, ts in zip(files, ex.map(lambda f: blame_dates(repo, f), files)):
            if ts:
                out[p] = ts
    return out


def _snapshot_counts(alive: dict[str, int], blame_map: dict[str, list[int]],
                     added_year: dict[str, dict[int, int]], fallback_year: int) -> dict[int, float]:
    snap: dict[int, float] = defaultdict(float)
    for p, n in alive.items():
        if n <= 0:
            continue
        if p in blame_map:
            for ts in blame_map[p]:
                snap[_local_dt(ts).year] += 1
        else:
            ay = added_year.get(p)
            tot = sum(ay.values()) if ay else 0
            if tot:
                for y, a in ay.items():
                    snap[y] += n * a / tot
            else:
                snap[fallback_year] += n
    return snap


def compute_layers(repo: str, alive: dict[str, int], blame: bool = True,
                   commits: Optional[list[Commit]] = None,
                   blame_map: Optional[dict[str, list[int]]] = None) -> dict:
    commits = commits or []
    if blame and blame_map is None:
        blame_map = collect_blame(repo, alive, commits)
    blame_map = blame_map if blame else {}
    added_year = _added_by_year(commits)
    last_ts = commits[-1].timestamp if commits else int(time.time())
    last_dt = _local_dt(last_ts, commits[-1].tz_offset_minutes if commits else 0)
    snap = _snapshot_counts(alive, blame_map or {}, added_year, last_dt.year)

    series: list[dict] = []
    # Dosya bazlı yıl kovaları: silme yalnız ilgili dosyanın satırlarını eritir,
    # rename zinciri kovaları taşır; böylece tahmin yaşayan dosya kümesine yaklaşır.
    files: dict[str, dict[int, float]] = {}
    cur_year = None

    def _sum() -> dict[int, float]:
        tot: dict[int, float] = defaultdict(float)
        for fb in files.values():
            for y, v in fb.items():
                tot[y] += v
        return tot

    for c in commits:
        dt = _local_dt(c.timestamp, c.tz_offset_minutes)
        # Yazar tarihleri monoton değildir (rebase/cherry-pick); yıl geri gitmesin.
        year = dt.year if cur_year is None else max(cur_year, dt.year)
        if cur_year is not None and year != cur_year:
            series.append(_series_point(f"{cur_year}-12-31", _sum()))
        cur_year = year
        for ch in c.changes:
            if ch.old_path and ch.old_path != ch.path and ch.old_path in files:
                moved = files.pop(ch.old_path)
                dst = files.setdefault(ch.path, {})
                for y, v in moved.items():
                    dst[y] = dst.get(y, 0.0) + v
            fb = files.setdefault(ch.path, {})
            if ch.deleted:
                tot = sum(fb.values())
                if tot > 0:
                    f = max(0.0, 1.0 - ch.deleted / tot)
                    for y in list(fb):
                        fb[y] *= f
            if ch.added:
                fb[year] = fb.get(year, 0.0) + ch.added
        # artık yaşamayan dosyaların kalıntısını at (silinmiş dosya satırı kalmaz)
        for pth in [q for q, fb in files.items() if sum(fb.values()) < 0.5]:
            del files[pth]
    est_final = _sum()
    # güncel snapshot (blame tabanlı) her zaman son noktadır
    snap_date = last_dt.date().isoformat()
    est_tot, snap_tot = sum(est_final.values()), sum(snap.values())
    if series and est_tot > 0 and snap_tot > 0 and abs(snap_tot - est_tot) / snap_tot > 0.05:
        # Kalan fark: tahmin noktalarını snapshot ile tutarlı olacak şekilde yumuşakça ölçekle
        # (ilk nokta ~1.0, son tahmin noktası snapshot oranına).
        r = snap_tot / est_tot
        n = len(series)
        for i, pt in enumerate(series):
            k = 1.0 + (r - 1.0) * (i + 1) / n
            pt["counts"] = {y: int(round(v * k)) for y, v in pt["counts"].items()}
    series.append(_series_point(snap_date, snap))
    years = sorted({y for p in series for y in map(int, p["counts"])})
    # yıl sütunlarını tüm noktalar için tamamla
    for p in series:
        for y in years:
            p["counts"].setdefault(str(y), 0)
    return {"years": years, "series": series}


def _series_point(d: str, buckets: dict[int, float]) -> dict:
    return {"date": d, "counts": {str(y): int(round(v)) for y, v in sorted(buckets.items())
                                   if round(v) > 0}}


# -------------------------------------------------------------------- fossils
def compute_fossils(alive: dict[str, int], blame_map: Optional[dict[str, list[int]]],
                    commits: list[Commit], now: int, limit: int = 25) -> list[dict]:
    blame_map = blame_map or {}
    first_ts: dict[str, int] = {}
    adds: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for c in commits:
        for ch in c.changes:
            first_ts.setdefault(ch.path, c.timestamp)
            if ch.added:
                adds[ch.path].append((c.timestamp, ch.added))
    rows = []
    for p, n in alive.items():
        if n <= 0:
            continue
        if p in blame_map and blame_map[p]:
            ts = blame_map[p]
            oldest = min(ts)
            med = median(ts)
        elif p in first_ts:
            oldest = first_ts[p]
            ev = sorted(adds.get(p, [(oldest, 1)]))
            half = sum(a for _, a in ev) / 2
            acc = 0
            med = ev[-1][0]
            for t, a in ev:
                acc += a
                if acc >= half:
                    med = t
                    break
        else:
            continue
        rows.append({"path": p, "oldest_line_date": _iso_ts(oldest),
                     "median_age_days": max(0, int((now - med) // 86400)), "lines": n,
                     "_o": oldest})
    rows.sort(key=lambda r: (r["_o"], -r["lines"], r["path"]))
    for r in rows:
        del r["_o"]
    return rows[:limit]


# ----------------------------------------------------------------------- pulse
def compute_pulse(commits: list[Commit]) -> list[list[int]]:
    grid = [[0] * 24 for _ in range(7)]
    for c in commits:
        dt = _local_dt(c.timestamp, c.tz_offset_minutes)
        grid[dt.weekday()][dt.hour] += 1
    return grid




# ------------------------------------------------------------ ortak ara sonuçlar
def shared_stats(commits: list[Commit], alive: dict[str, int]) -> dict:
    """Sonraki analizörlerin yeniden hesaplamaması için ortak ara sonuçlar.

    owners        {path: (author, share, total_added)}   yaşayan dosyalar
    file_commits  {path: commit sayısı}                   yaşayan dosyalar
    file_churn    {path: added+deleted}                   yaşayan dosyalar
    file_authors  {path: {author: commit sayısı}}         yaşayan dosyalar
    author_first  {author: ilk commit timestamp}
    author_last   {author: son commit timestamp}
    author_commits {author: commit sayısı}
    """
    per_file: dict[str, Counter] = defaultdict(Counter)
    fcommits: Counter = Counter()
    fchurn: Counter = Counter()
    fauthors: dict[str, Counter] = defaultdict(Counter)
    first: dict[str, int] = {}
    last: dict[str, int] = {}
    ccount: Counter = Counter()
    for c in commits:
        ccount[c.author] += 1
        first[c.author] = min(first.get(c.author, c.timestamp), c.timestamp)
        last[c.author] = max(last.get(c.author, c.timestamp), c.timestamp)
        seen = set()
        for ch in c.changes:
            if ch.path not in alive:
                continue
            fchurn[ch.path] += ch.added + ch.deleted
            if ch.added > 0:
                per_file[ch.path][c.author] += ch.added
            if ch.path not in seen:
                seen.add(ch.path)
                fcommits[ch.path] += 1
                fauthors[ch.path][c.author] += 1
    owners = {}
    for p, cnt in per_file.items():
        top = max(cnt.items(), key=lambda kv: (kv[1], kv[0]))
        total = sum(cnt.values())
        owners[p] = (top[0], top[1] / total, total)
    return {"owners": owners, "file_commits": dict(fcommits), "file_churn": dict(fchurn),
            "file_authors": {p: dict(c) for p, c in fauthors.items()},
            "author_first": first, "author_last": last, "author_commits": dict(ccount)}


# --------------------------------------------------------------------- analizör
def run(ctx) -> dict:
    commits, alive, now, lang = ctx.commits, ctx.alive, ctx.now, ctx.lang
    ctx.cache.update(shared_stats(commits, alive))
    weekly = compute_weekly(commits)
    ctx.cache["weekly"] = weekly
    layers = compute_layers(ctx.repo, alive, ctx.blame, commits, ctx.blame_map)
    meta = {
        "repo_name": os.path.basename(os.path.abspath(ctx.repo)),
        "generated_at": _iso_ts(now),
        "first_commit": _local_date(commits[0]).isoformat() if commits else None,
        "last_commit": _local_date(commits[-1]).isoformat() if commits else None,
        "commits": len(commits),
        "authors": len({c.author for c in commits}),
        "files_alive": len(alive),
        "lines_alive": sum(alive.values()),
        "version": __version__,
    }
    return {
        "meta": meta,
        "strata": compute_strata(weekly, commits, lang),
        "weekly": weekly,
        "layers": layers,
        "hotspots": compute_hotspots(commits, alive),
        "coupling": compute_coupling(commits, alive),
        "ownership": compute_ownership(commits, alive),
        "fossils": compute_fossils(alive, ctx.blame_map, commits, now),
        "pulse": compute_pulse(commits),
    }
