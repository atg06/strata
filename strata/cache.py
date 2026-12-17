"""OZ-012: commit listesi önbelleği (yalnızca kullanıcı cache dizini, repo'ya yazılmaz).

Düzen: <cache>/<repo-hash>/log-<varyant>-<head>.json
Varyant = since/max_commits/path (+ .mailmap özeti) kombinasyonu.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Optional

from .gitreader import head_sha, is_ancestor, read_log
from .model import Commit, FileChange

FORMAT = 2  # 2: C-tırnaklı yollar çözülür


def cache_root() -> Path:
    env = os.environ.get("STRATA_CACHE_DIR")
    return Path(env) if env else Path.home() / ".cache" / "strata"


def _repo_dir(repo: str) -> Path:
    h = hashlib.sha1(os.path.realpath(str(repo)).encode("utf-8")).hexdigest()[:16]
    return cache_root() / h


def _variant(repo: str, since, max_commits, path) -> str:
    mm = b""
    try:
        with open(os.path.join(str(repo), ".mailmap"), "rb") as f:
            mm = f.read()
    except OSError:
        pass
    raw = json.dumps([since, max_commits, path or "", hashlib.sha1(mm).hexdigest()])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]


def _dump(commits: list[Commit], head: str) -> str:
    return json.dumps({"format": FORMAT, "head": head, "commits": [
        [c.sha, c.author, c.email, c.timestamp, c.tz_offset_minutes, c.message,
         [[x.path, x.added, x.deleted, x.old_path] for x in c.changes]] for c in commits]},
        ensure_ascii=False)


def _load(path: Path) -> Optional[tuple[str, list[Commit]]]:
    """Bozuk/uyumsuz dosyada sessizce None."""
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        if d["format"] != FORMAT or not isinstance(d["head"], str):
            return None
        commits = [Commit(r[0], r[1], r[2], int(r[3]), int(r[4]), r[5],
                          [FileChange(x[0], int(x[1]), int(x[2]), x[3]) for x in r[6]])
                   for r in d["commits"]]
        return d["head"], commits
    except Exception:  # noqa: BLE001
        return None


def _store(path: Path, commits: list[Commit], head: str) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(_dump(commits, head), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass  # önbellek başarısızlığı analizi durdurmaz


def load_commits(repo: str, since: Optional[str] = None, max_commits: Optional[int] = None,
                 path: Optional[str] = None, use_cache: bool = True) -> tuple[list[Commit], str]:
    """(commits, durum) döner. durum: hit | incremental | full | disabled."""
    head = head_sha(repo) if use_cache else None
    if not head:
        return read_log(repo, since, max_commits, path), "disabled"
    d = _repo_dir(repo)
    var = _variant(repo, since, max_commits, path)
    target = d / f"log-{var}-{head}.json"
    if target.is_file():
        got = _load(target)
        if got and got[0] == head:
            return got[1], "hit"
    # artımlı: max_commits penceresi kayacağı için yalnız max_commits yokken
    if max_commits is None and d.is_dir():
        olds = sorted(d.glob(f"log-{var}-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in olds:
            if old == target:
                continue
            got = _load(old)
            if not got:
                continue
            oldhead, old_commits = got
            if oldhead != head and is_ancestor(repo, oldhead, head):
                new = read_log(repo, since, None, path, rev_range=f"{oldhead}..{head}")
                seen = {c.sha for c in old_commits}
                commits = old_commits + [c for c in new if c.sha not in seen]
                _store(target, commits, head)
                try:
                    old.unlink()
                except OSError:
                    pass
                return commits, "incremental"
            break  # en yeni önbellek ata değilse (force-push) tam okuma
    commits = read_log(repo, since, max_commits, path)
    _store(target, commits, head)
    return commits, "full"
