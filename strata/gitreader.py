"""OZ-001: git geçmişini okuyan katman (yalnızca subprocess + git)."""
from __future__ import annotations

import re
import subprocess
from typing import Optional

from .model import Commit, FileChange


class GitError(Exception):
    pass


_GIT = ["git", "-c", "core.quotepath=false"]
_RS = "\x1e"
_US = "\x1f"
_FMT = _RS + _US.join(["%H", "%aN", "%aE", "%ad", "%s"]) + _US


def _run(repo: str, args: list[str], check: bool = True) -> str:
    try:
        p = subprocess.run(
            _GIT + ["-C", str(repo)] + args,
            capture_output=True,
        )
    except FileNotFoundError as e:
        raise GitError("git not found") from e
    if p.returncode != 0 and check:
        raise GitError(p.stderr.decode("utf-8", "replace").strip() or "git error")
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else ""


def is_git_repo(path: str) -> bool:
    try:
        return _run(path, ["rev-parse", "--is-inside-work-tree"]).strip() == "true"
    except GitError:
        return False


_BRACE = re.compile(r"^(.*)\{(.*) => (.*)\}(.*)$")


_ESC = {"a": 7, "b": 8, "f": 12, "n": 10, "r": 13, "t": 9, "v": 11, "\\": 92, '"': 34}


def _unquote(s: str) -> str:
    """git'in C tarzı tırnaklı yolunu ("a\\"b", \\303\\247 ...) çözer; tırnaksızsa aynen döner."""
    if len(s) < 2 or s[0] != '"' or s[-1] != '"':
        return s
    body, out, i = s[1:-1], bytearray(), 0
    while i < len(body):
        c = body[i]
        if c == "\\" and i + 1 < len(body):
            n = body[i + 1]
            if n in _ESC:
                out.append(_ESC[n]); i += 2; continue
            if n in "01234567":
                j = i + 1
                while j < len(body) and j < i + 4 and body[j] in "01234567":
                    j += 1
                out.append(int(body[i + 1:j], 8) & 255); i = j; continue
        out += c.encode("utf-8"); i += 1
    return out.decode("utf-8", "replace")


def _parse_rename(spec: str) -> tuple[str, Optional[str]]:
    if spec.startswith('"') and spec.endswith('"'):
        spec = _unquote(spec)
    elif ' => ' in spec and '"' in spec and "{" not in spec:
        old, new = spec.split(" => ", 1)
        return _unquote(new), _unquote(old)
    m = _BRACE.match(spec)
    if m:
        pre, old, new, post = m.groups()
        join = lambda mid: (pre + mid + post).replace("//", "/")
        return join(new), join(old)
    if " => " in spec:
        old, new = spec.split(" => ", 1)
        return new, old
    return spec, None


def _parse_tz(raw: str) -> int:
    # raw: "1641193200 +0300"
    ts, tz = raw.split()
    sign = -1 if tz[0] == "-" else 1
    return int(ts), sign * (int(tz[1:3]) * 60 + int(tz[3:5]))


def head_sha(repo: str) -> Optional[str]:
    out = _run(repo, ["rev-parse", "--verify", "-q", "HEAD"], check=False).strip()
    return out or None


def is_ancestor(repo: str, old: str, new: str = "HEAD") -> bool:
    try:
        p = subprocess.run(_GIT + ["-C", str(repo), "merge-base", "--is-ancestor", old, new],
                           capture_output=True)
    except FileNotFoundError:
        return False
    return p.returncode == 0


def read_log(repo: str, since: Optional[str] = None,
             max_commits: Optional[int] = None, path: Optional[str] = None,
             rev_range: Optional[str] = None) -> list[Commit]:
    """`.mailmap` git tarafından %aN/%aE ile otomatik uygulanır.
    rev_range (örn. "OLD..HEAD") verilirse yalnız o aralık okunur."""
    if not is_git_repo(repo):
        raise GitError(f"not a git repository: {repo}")
    args = ["log", "--no-merges", "--numstat", "--date=raw",
            "--format=" + _FMT]
    if since:
        args.append(f"--since={since}")
    if max_commits is not None:
        args.append(f"--max-count={int(max_commits)}")
    # HEAD'siz (commit'siz) depo
    if _run(repo, ["rev-parse", "--verify", "-q", "HEAD"], check=False).strip() == "":
        return []
    if rev_range:
        args.append(rev_range)
    if path:
        args += ["--", path]
    out = _run(repo, args)
    commits: list[Commit] = []
    for rec in out.split(_RS):
        if not rec.strip():
            continue
        parts = rec.split(_US, 5)
        if len(parts) < 6:
            continue
        sha, an, ae, ad, subj, rest = parts
        ts, tz = _parse_tz(ad)
        changes: list[FileChange] = []
        for line in rest.split("\n"):
            if not line.strip():
                continue
            cols = line.split("\t", 2)
            if len(cols) != 3:
                continue
            a, d, spec = cols
            if a == "-" or d == "-":
                continue
            path, old = _parse_rename(spec)
            changes.append(FileChange(path, int(a), int(d), old))
        commits.append(Commit(sha, an, ae, ts, tz, subj, changes))
    commits.reverse()
    return commits


def alive_files(repo: str) -> list[str]:
    out = _run(repo, ["ls-files", "-z"])
    return [f for f in out.split("\0") if f]


def blame_dates(repo: str, path: str) -> list[int]:
    try:
        out = _run(repo, ["blame", "--line-porcelain", "HEAD", "--", path])
    except GitError:
        return []
    dates = []
    for line in out.split("\n"):
        if line.startswith("author-time "):
            dates.append(int(line[12:]))
    return dates


def show_file(repo: str, sha: str, path: str) -> Optional[str]:
    """`git show sha:path` içeriği (metin); yoksa/binary ise None. (OZ-018)"""
    try:
        p = subprocess.run(_GIT + ["-C", str(repo), "show", f"{sha}:{path}"],
                           capture_output=True)
    except FileNotFoundError:
        return None
    if p.returncode != 0:
        return None
    if b"\0" in p.stdout[:8000]:
        return None
    return p.stdout.decode("utf-8", "replace")
