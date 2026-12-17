"""OZ-011: dosya hariç tutma/dahil etme (fnmatch tabanlı)."""
from __future__ import annotations

import fnmatch
from typing import Iterable, Optional

from .model import Commit, FileChange

DEFAULT_EXCLUDES = [
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Cargo.lock",
    "composer.lock", "Gemfile.lock", "*.lock", "go.sum", "bun.lockb", "npm-shrinkwrap.json",
    "*.min.js", "*.min.css", "*.map",
    "vendor/**", "node_modules/**", "dist/**", "build/**", "third_party/**",
    "*.pb.go", "*_pb2.py", "*.generated.*",
]


def _norm(p: str) -> str:
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


def _match(path: str, pat: str) -> bool:
    """Deseni dosya yoluna uygular. '/' içermeyen desen dosya adına, diğerleri
    tam yola ya da herhangi bir alt dizinden itibaren yola uygulanır."""
    pat = _norm(pat)
    if pat.endswith("/"):
        pat += "**"
    if "/" not in pat:
        return fnmatch.fnmatchcase(path.rsplit("/", 1)[-1], pat) or fnmatch.fnmatchcase(path, pat)
    if pat.startswith("/"):
        return fnmatch.fnmatchcase(path, pat[1:])
    return fnmatch.fnmatchcase(path, pat) or fnmatch.fnmatchcase(path, "*/" + pat)


class PathFilter:
    """Kural: --path kapsamı dışındakiler atılır. --include verilmişse yalnız onunla
    eşleşenler kalır (varsayılan hariç tutmaları ezer, kullanıcı --exclude'ları ezmez).
    Aksi halde varsayılan + kullanıcı hariç tutmaları uygulanır."""

    def __init__(self, exclude: Iterable[str] = (), include: Iterable[str] = (),
                 path: Optional[str] = None, use_defaults: bool = True):
        self.user_exclude = [e for e in exclude if e]
        self.include = [i for i in include if i]
        self.path = _norm(path or "").strip("/")
        self.use_defaults = use_defaults

    @classmethod
    def from_config(cls, cfg) -> "PathFilter":
        return cls(cfg.exclude, cfg.include, cfg.path,
                   getattr(cfg, "use_default_excludes", True))

    def keep(self, path: str) -> bool:
        path = _norm(path)
        if self.path and not (path == self.path or path.startswith(self.path + "/")):
            return False
        if any(_match(path, p) for p in self.user_exclude):
            return False
        if self.include:
            return any(_match(path, p) for p in self.include)
        if self.use_defaults and any(_match(path, p) for p in DEFAULT_EXCLUDES):
            return False
        return True

    def filter_alive(self, alive: dict[str, int]) -> dict[str, int]:
        return {p: n for p, n in alive.items() if self.keep(p)}

    def filter_commits(self, commits: list[Commit]) -> list[Commit]:
        out = []
        for c in commits:
            ch = [FileChange(x.path, x.added, x.deleted, x.old_path)
                  for x in c.changes if self.keep(x.path)]
            out.append(Commit(c.sha, c.author, c.email, c.timestamp,
                              c.tz_offset_minutes, c.message, ch))
        return out
