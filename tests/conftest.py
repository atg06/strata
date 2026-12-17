import os
import subprocess
from pathlib import Path

import pytest


class Repo:
    def __init__(self, path: Path):
        self.path = path
        self.path.mkdir(exist_ok=True)
        self._git("init", "-q")
        self._git("config", "commit.gpgsign", "false")
        self._git("config", "init.defaultBranch", "main")
        self._git("symbolic-ref", "HEAD", "refs/heads/main")
        self._git("config", "core.autocrlf", "false")

    def _git(self, *args, env=None):
        e = dict(os.environ)
        e["GIT_CONFIG_GLOBAL"] = os.devnull
        e["GIT_CONFIG_SYSTEM"] = os.devnull
        if env:
            e.update(env)
        subprocess.run(["git", "-C", str(self.path), *args], check=True,
                       capture_output=True, env=e)

    def _commit(self, author, date, message, email=None):
        em = email or f"{author.lower()}@example.test"
        env = {
            "GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": em,
            "GIT_AUTHOR_DATE": date,
            "GIT_COMMITTER_NAME": author, "GIT_COMMITTER_EMAIL": em,
            "GIT_COMMITTER_DATE": date,
        }
        self._git("add", "-A")
        self._git("commit", "-q", "--allow-empty", "-m", message, env=env)

    def commit(self, files, author="Ayşe", date="2022-01-03T10:00:00+03:00",
               message="değişiklik", email=None):
        for name, content in files.items():
            p = self.path / name
            if content is None:
                p.unlink()
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(content, bytes):
                    p.write_bytes(content)
                else:
                    p.write_bytes(content.encode("utf-8"))
        self._commit(author, date, message, email)

    def rename(self, old, new, author="Ayşe", date="2022-01-03T10:00:00+03:00",
               message="yeniden adlandır"):
        (self.path / new).parent.mkdir(parents=True, exist_ok=True)
        self._git("mv", old, new)
        self._commit(author, date, message)


@pytest.fixture
def make_repo(tmp_path):
    d = tmp_path / "repo"
    d.mkdir()
    return Repo(d)


@pytest.fixture(autouse=True)
def _isolated_cache(tmp_path_factory, monkeypatch):
    """Testler kullanıcı cache dizinine yazmasın."""
    monkeypatch.setenv("STRATA_CACHE_DIR", str(tmp_path_factory.mktemp("strata-cache")))
