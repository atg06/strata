"""OZ-012: commit önbelleği."""
import json
import os
import subprocess

from strata import cache
from strata.cache import load_commits


def _two(make_repo):
    make_repo.commit({"a.py": "1\n"}, date="2022-01-03T10:00:00+03:00")
    make_repo.commit({"a.py": "1\n2\n"}, date="2022-02-03T10:00:00+03:00")
    return str(make_repo.path)


def _files(tmp_path):
    return sorted(os.listdir(os.environ["STRATA_CACHE_DIR"]))


def test_full_then_hit(make_repo):
    r = _two(make_repo)
    c1, s1 = load_commits(r)
    c2, s2 = load_commits(r)
    assert (s1, s2) == ("full", "hit")
    assert [c.sha for c in c1] == [c.sha for c in c2]
    assert c2[0].changes[0].path == "a.py" and c2[1].changes[0].added == 1


def test_hit_does_not_read_git_log(make_repo, monkeypatch):
    r = _two(make_repo)
    load_commits(r)
    monkeypatch.setattr(cache, "read_log", lambda *a, **k: (_ for _ in ()).throw(AssertionError))
    assert load_commits(r)[1] == "hit"


def test_incremental(make_repo, monkeypatch):
    r = _two(make_repo)
    load_commits(r)
    make_repo.commit({"b.py": "x\n"}, date="2022-03-03T10:00:00+03:00")
    calls = []
    real = cache.read_log
    monkeypatch.setattr(cache, "read_log", lambda *a, **k: calls.append(k.get("rev_range")) or real(*a, **k))
    commits, st = load_commits(r)
    assert st == "incremental" and len(commits) == 3
    assert calls and ".." in calls[0]
    from strata.gitreader import read_log
    assert [c.sha for c in commits] == [c.sha for c in read_log(r)]
    assert load_commits(r)[1] == "hit"


def test_force_push_full(make_repo):
    r = _two(make_repo)
    load_commits(r)
    make_repo._git("reset", "-q", "--hard", "HEAD~1")
    make_repo.commit({"c.py": "z\n"}, date="2022-04-03T10:00:00+03:00")
    commits, st = load_commits(r)
    assert st == "full" and len(commits) == 2
    assert {x.path for c in commits for x in c.changes} == {"a.py", "c.py"}


def test_corrupt_cache_falls_back(make_repo):
    r = _two(make_repo)
    load_commits(r)
    for root, _, fs in os.walk(os.environ["STRATA_CACHE_DIR"]):
        for f in fs:
            open(os.path.join(root, f), "w").write("{bozuk")
    commits, st = load_commits(r)
    assert st == "full" and len(commits) == 2
    assert load_commits(r)[1] == "hit"


def test_wrong_schema_falls_back(make_repo):
    r = _two(make_repo)
    load_commits(r)
    for root, _, fs in os.walk(os.environ["STRATA_CACHE_DIR"]):
        for f in fs:
            open(os.path.join(root, f), "w").write(json.dumps({"format": 99, "head": "x", "commits": []}))
    assert load_commits(r)[1] == "full"


def test_variants_do_not_collide(make_repo):
    r = _two(make_repo)
    a, _ = load_commits(r)
    b, sb = load_commits(r, max_commits=1)
    c, sc = load_commits(r, since="2022-02-01")
    d, sd = load_commits(r, path="a.py")
    assert (len(a), len(b), len(c), len(d)) == (2, 1, 1, 2)
    assert sb == sc == "full"
    assert load_commits(r, max_commits=1)[1] == "hit"
    assert load_commits(r, since="2022-02-01")[1] == "hit"


def test_max_commits_never_incremental(make_repo):
    r = _two(make_repo)
    load_commits(r, max_commits=2)
    make_repo.commit({"b.py": "x\n"}, date="2022-03-03T10:00:00+03:00")
    commits, st = load_commits(r, max_commits=2)
    assert st == "full" and len(commits) == 2


def test_path_scope_limits_changes(make_repo):
    make_repo.commit({"a/x.py": "1\n", "b/y.py": "1\n"})
    commits, _ = load_commits(str(make_repo.path), path="a")
    assert [x.path for x in commits[0].changes] == ["a/x.py"]


def test_no_cache_writes_nothing(make_repo):
    r = _two(make_repo)
    _, st = load_commits(r, use_cache=False)
    assert st == "disabled" and _files(None) == []


def test_empty_repo(make_repo):
    assert load_commits(str(make_repo.path)) == ([], "disabled")


def test_mailmap_change_invalidates(make_repo):
    r = _two(make_repo)
    load_commits(r)
    (make_repo.path / ".mailmap").write_text("Başka <ayse@example.test>\n")
    _, st = load_commits(r)
    assert st == "full"


def test_env_dir(make_repo, tmp_path, monkeypatch):
    monkeypatch.setenv("STRATA_CACHE_DIR", str(tmp_path / "özel"))
    load_commits(_two(make_repo))
    assert (tmp_path / "özel").is_dir() and cache.cache_root() == tmp_path / "özel"
