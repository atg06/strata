"""OZ-018: girinti karmaşıklığı, hotspot yeniden puanlama, trend."""
import json
from unittest import mock

from strata import gitreader
from strata.analysis import analyze, compute_hotspots
from strata.analyzers import complexity
from strata.analyzers.complexity import indent_complexity
from strata.analyzers.context import Context
from strata.config import Config
from strata.model import Commit, FileChange


def test_indent_basic():
    r = indent_complexity("a\n    b\n        c\n")
    assert r == {"total": 3.0, "mean": 1.0, "max": 2.0, "lines": 3}


def test_indent_unit_two_spaces_and_blank_lines_skipped():
    r = indent_complexity("a\n\n  b\n\n    c\n")
    assert r["lines"] == 3 and r["total"] == 3.0 and r["max"] == 2.0


def test_indent_tab_equals_four_spaces():
    assert indent_complexity("a\n\tb\n\t\tc\n") == indent_complexity("a\n    b\n        c\n")


def test_indent_binary_none_and_empty():
    assert indent_complexity("ab\0cd") is None
    assert indent_complexity(None) is None
    assert indent_complexity("\n\n")["lines"] == 0


def test_indent_default_unit_when_flat():
    r = indent_complexity("a\nb\n")
    assert r["total"] == 0 and r["mean"] == 0


def _deep(n):
    return "".join("    " * (i % 4) + f"x{i}\n" for i in range(n))


def _repo(make_repo):
    r = make_repo
    for i in range(6):
        r.commit({"hot.py": _deep(20 + i * 5), "flat.py": "\n".join(f"l{j}" for j in range(40 + i)) + "\n",
                  "tiny.py": f"a{i}\n"}, date=f"2022-0{i+1}-03T10:00:00+03:00", message=f"m{i}")
    return r


def test_hotspot_rescored_and_v1_kept(make_repo):
    _repo(make_repo)
    d = analyze(str(make_repo.path), blame=False, now=1700000000)
    hs = d["hotspots"]
    assert hs and all("score_v1" in h and "complexity" in h and "complexity_mean" in h for h in hs)
    assert hs[0]["path"] == "hot.py" and hs[0]["score"] == 100.0
    flat = next(h for h in hs if h["path"] == "flat.py")
    assert flat["complexity"] == 0 and flat["score"] == 0
    assert flat["score_v1"] > 0
    assert [h["score"] for h in hs] == sorted((h["score"] for h in hs), reverse=True)


def test_compute_hotspots_v1_contract_unchanged():
    c = Commit("a", "x", "e", 1, 0, "m", [FileChange("a.py", 10, 0)])
    out = compute_hotspots([c], {"a.py": 10})
    assert "score_v1" not in out[0] and "complexity" not in out[0] and out[0]["score"] == 100.0


def test_files_section_sorted_and_json(make_repo):
    _repo(make_repo)
    d = analyze(str(make_repo.path), blame=False, now=1700000000)
    f = d["complexity"]["files"]
    assert f[0]["path"] == "hot.py" and set(f[0]) == {"path", "total", "mean", "max", "kind"}
    assert [x["total"] for x in f] == sorted((x["total"] for x in f), reverse=True)
    json.dumps(d["complexity"])


def test_trend_points_and_growth(make_repo):
    _repo(make_repo)
    d = analyze(str(make_repo.path), blame=False, now=1700000000)
    t = next(x for x in d["complexity"]["trends"] if x["path"] == "hot.py")
    assert 2 <= len(t["points"]) <= 12
    totals = [p["total"] for p in t["points"]]
    assert totals == sorted(totals) and totals[0] < totals[-1]
    assert set(t["points"][0]) == {"date", "total", "mean"}


def test_trend_follows_rename(make_repo):
    r = make_repo
    r.commit({"old.py": _deep(10)}, date="2022-01-03T10:00:00+03:00")
    r.commit({"old.py": _deep(20)}, date="2022-02-03T10:00:00+03:00")
    r.rename("old.py", "new.py", date="2022-03-03T10:00:00+03:00")
    r.commit({"new.py": _deep(40)}, date="2022-04-03T10:00:00+03:00")
    d = analyze(str(make_repo.path), blame=False, now=1700000000)
    t = next(x for x in d["complexity"]["trends"] if x["path"] == "new.py")
    # rename öncesi commit'lerin noktaları da var (4 commit -> 4 nokta)
    assert len(t["points"]) == 4
    assert t["points"][0]["total"] < t["points"][-1]["total"]


def test_git_call_budget(make_repo):
    r = make_repo
    for i in range(14):
        r.commit({f"f{k}.py": _deep(10 + i) for k in range(20)}, date=f"2022-01-{i+1:02d}T10:00:00+03:00")
    calls = []
    real = gitreader.show_file

    def spy(*a):
        calls.append(a)
        return real(*a)
    with mock.patch.object(gitreader, "show_file", spy):
        d = analyze(str(make_repo.path), blame=False, now=1700000000)
    assert 0 < len(calls) <= 180
    assert len(d["complexity"]["trends"]) <= 15


def test_run_without_hotspots_safe():
    ctx = Context(repo=".", commits=[], alive={}, blame_map={}, now=0, lang="tr", config=Config())
    out = complexity.run(ctx)
    assert out == {"complexity": {"files": [], "trends": []}}


def test_binary_file_skipped(make_repo):
    r = make_repo
    r.commit({"a.py": _deep(10), "b.bin": b"\0\1\2\n" * 50})
    r.commit({"a.py": _deep(12), "b.bin": b"\0\1\2\n" * 60})
    d = analyze(str(make_repo.path), blame=False, now=1700000000)
    assert all(f["path"] != "b.bin" for f in d["complexity"]["files"])


def test_show_file_missing_returns_none(make_repo):
    make_repo.commit({"a.py": "x\n"})
    assert gitreader.show_file(str(make_repo.path), "HEAD", "nope.py") is None
    assert gitreader.show_file(str(make_repo.path), "HEAD", "a.py") == "x\n"
