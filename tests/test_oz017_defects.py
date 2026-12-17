"""OZ-017: hata yoğunluğu."""
import json

import pytest

from strata.analyzers import Context, defects
from strata.config import Config
from strata.model import Commit, FileChange

D = 86400
T0 = 1_680_000_000  # 2023-Q1 sonu civarı


@pytest.mark.parametrize("msg,exp", [
    ("fix: null pointer", "fix"), ("fix(core)!: boom", "fix"), ("feat(ui): düğme", "feature"),
    ("refactor: tidy", "refactor"), ("docs: readme", "docs"), ("test: add", "test"),
    ("chore: x", "chore"), ("build: y", "chore"), ("ci: z", "chore"), ("perf: faster", "perf"),
    ("style: fmt", "style"), ("revert: bad", "fix"),
    ("Fixed crash on start", "fix"), ("hotfix for prod", "fix"), ("Revert \"x\"", "fix"),
    ("Hata düzeltildi", "fix"), ("login hatası onarıldı", "fix"), ("Yeni sayfa ekle", "feature"),
    ("Implement parser", "feature"), ("Add support", "feature"), ("cleanup code", "refactor"),
    ("yeniden düzenleme", "refactor"), ("update README", "docs"), ("Bump version", "chore"),
    ("Merge branch x", "chore"), ("deps update", "chore"), ("random words", "other"),
    ("debug output", "other"), ("prefix tool", "other"), ("latest things", "other"), ("", "other"),
    ("feat: add test and fix", "feature"),
])
def test_classify(msg, exp):
    assert defects.classify(msg) == exp


def mk(msg, days, path="a.py", tz=0):
    return Commit(sha=f"{msg}{days}{path}", author="A", email="", timestamp=T0 + days * D,
                  tz_offset_minutes=tz, message=msg, changes=[FileChange(path, 1, 0)])


def run(commits, alive):
    ctx = Context(repo=".", commits=commits, alive=alive, blame_map={}, now=T0 + 999 * D,
                  lang="en", config=Config())
    return defects.run(ctx)["defects"]


def test_risk_ordering_and_min_commits():
    cs = [mk("fix: a", i, "bad.py") for i in range(4)]
    cs += [mk("feat: a", i + 10, "ok.py") for i in range(4)]
    cs += [mk("fix: only", 30, "tiny.py")]
    cs += [mk("fix: x", 40, "mid.py"), mk("feat: y", 41, "mid.py"), mk("fix: z", 42, "mid.py")]
    d = run(cs, {"bad.py": 1, "ok.py": 1, "tiny.py": 1, "mid.py": 1})
    names = [f["path"] for f in d["files"]]
    assert names == ["bad.py", "mid.py", "ok.py"]
    assert d["files"][0]["risk"] == 100 and d["files"][2]["risk"] == 0
    assert d["files"][0]["fix_ratio"] == 1.0 and d["files"][1]["fix_commits"] == 2


def test_only_alive_files():
    cs = [mk("fix: a", i, "gone.py") for i in range(5)]
    assert run(cs, {}) ["files"] == []


def test_summary_and_types_over_time_quarters():
    cs = [mk("fix: a", 0), mk("feat: b", 1), mk("fix: c", 200)]
    d = run(cs, {"a.py": 1})
    assert d["summary"] == {"fix": 2, "feature": 1}
    qs = [t["period"] for t in d["types_over_time"]]
    assert qs == sorted(qs) and all("-Q" in q for q in qs) and len(qs) >= 2
    assert sum(sum(t["counts"].values()) for t in d["types_over_time"]) == 3


def test_fix_ratio_trend():
    cs = [mk("fix: a", 0), mk("fix: b", 1), mk("feat: c", 2),
          mk("feat: d", 200), mk("feat: e", 201)]
    d = run(cs, {"a.py": 1})
    tr = d["fix_ratio_trend"]
    assert tr[0]["ratio"] > tr[-1]["ratio"] == 0.0


def test_quarter_uses_tz_offset():
    # 2023-03-31 23:00 UTC, +120 dk -> 2023-04-01 01:00 yerel -> Q2
    ts = 1680303600
    c = Commit("s", "A", "", ts, 120, "fix: x", [FileChange("a.py", 1, 0)])
    assert run([c], {"a.py": 1})["types_over_time"][0]["period"] == "2023-Q2"


def test_top_100_cap():
    cs = []
    for i in range(120):
        cs += [mk("fix: a", j, f"f{i}.py") for j in range(3)]
    d = run(cs, {f"f{i}.py": 1 for i in range(120)})
    assert len(d["files"]) == 100


def test_empty_repo_and_json():
    d = run([], {})
    assert d == {"types_over_time": [], "files": [], "summary": {}, "fix_ratio_trend": []}
    json.dumps(run([mk("fix: a", 0)], {"a.py": 1}))
