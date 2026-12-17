"""K-019: dosya türü etiketi: code | test | docs | config | other."""
from __future__ import annotations

import os
import re

KINDS = ("code", "test", "docs", "config", "other")

_TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs"}
_TEST_NAME = re.compile(r"(^test_.*\.py$|_test\.(py|go)$|\.(spec|test)\.(ts|tsx|js|jsx|mjs)$)", re.I)
_DOC_DIRS = {"docs", "doc", "documentation"}
_DOC_EXT = {".md", ".rst", ".txt", ".adoc", ".markdown"}
_DOC_NAME = re.compile(r"^(readme|changelog|changes|history|license|contributing|authors|notice)(\.|$)", re.I)
_CONF_EXT = {".toml", ".yaml", ".yml", ".json", ".ini", ".cfg", ".conf", ".env", ".lock"}
_CONF_NAME = {"dockerfile", "makefile", ".gitignore", ".gitattributes", ".editorconfig",
              "tox.ini", "setup.cfg", "manifest.in"}
_CODE_EXT = {
    ".py", ".pyi", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".go", ".rs", ".java", ".kt",
    ".kts", ".scala", ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".cs", ".rb", ".php",
    ".swift", ".m", ".mm", ".lua", ".pl", ".r", ".sh", ".bash", ".zsh", ".ps1", ".bat",
    ".sql", ".dart", ".ex", ".exs", ".erl", ".hs", ".clj", ".vue", ".svelte", ".html", ".htm",
    ".css", ".scss", ".sass", ".less", ".gd", ".zig", ".nim", ".jl", ".groovy", ".gradle", ".cmake",
}


def kind(path: str) -> str:
    """Yoldan dosya türünü çıkarır (deterministik, dosya sistemine bakmaz)."""
    p = (path or "").replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    parts = [x for x in p.split("/") if x]
    if not parts:
        return "other"
    name = parts[-1]
    low = name.lower()
    dirs = [d.lower() for d in parts[:-1]]
    ext = os.path.splitext(low)[1]
    if any(d in _TEST_DIRS for d in dirs) or _TEST_NAME.search(name):
        return "test"
    if ".github" in dirs or ".gitlab" in dirs or ".circleci" in dirs:
        return "config"
    if any(d in _DOC_DIRS for d in dirs) or ext in _DOC_EXT or _DOC_NAME.match(name):
        return "docs"
    if ext in _CONF_EXT or low in _CONF_NAME or low.startswith("dockerfile"):
        return "config"
    if ext in _CODE_EXT:
        return "code"
    return "other"
