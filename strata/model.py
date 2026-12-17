from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FileChange:
    path: str
    added: int
    deleted: int
    old_path: Optional[str] = None


@dataclass
class Commit:
    sha: str
    author: str
    email: str
    timestamp: int
    tz_offset_minutes: int
    message: str
    changes: list[FileChange] = field(default_factory=list)
