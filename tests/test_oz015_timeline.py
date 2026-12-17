"""OZ-015: zaman makinesi."""
import json

from strata.analyzers import timeline
from strata.analyzers import core
from strata.analyzers.context import Context
from strata.config import Config
from strata.model import Commit, FileChange

DAY = 86400
T2020 = 1577836800  # 2020-01-01


def mk(ts, author, files, i=[0]):
    i[0] += 1
    return Commit(f"t{i[0]}", author, author + "@x", ts, 0, "m",
                  [FileChange(p, a, d) for p, a, d in files])


def ctx_for(commits, alive):
    ctx = Context(repo=".", commits=commits, alive=alive, blame_map={}, now=T2020 + 10 * 365 * DAY,
                  lang="en", config=Config())
    ctx.cache.update(core.shared_stats(commits, alive))
    return ctx


def tl(commits, alive):
    return timeline.run(ctx_for(commits, alive))["timeline"]


def test_quarter_count_and_dates():
    cs = [mk(T2020 + 10 * DAY, "A", [("a.py", 10, 0)]),
          mk(T2020 + 200 * DAY, "B", [("a.py", 5, 0)])]
    out = tl(cs, {"a.py": 15})
    assert [s["date"] for s in out[:2]] == ["2020-03-31", "2020-06-30"]
    assert len(out) == 3  # Q1, Q2, Q3 (200. gün = Temmuz)
    assert out[-1]["date"] == "2020-07-19"  # son commit tarihi


def test_sampling_to_60():
    cs = [mk(T2020 + i * 91 * DAY, "A", [("a.py", 1, 0)]) for i in range(100)]
    out = tl(cs, {"a.py": 100})
    assert len(out) == 60
    assert out[0]["date"] < out[-1]["date"]


def test_rename_and_delete_replay():
    cs = [mk(T2020, "A", [("old.py", 10, 0), ("gone.py", 7, 0)]),
          mk(T2020 + 100 * DAY, "A", [("gone.py", 0, 7)]),
          mk(T2020 + 200 * DAY, "B", [("new.py", 4, 0)])]  # normalize: old.py -> new.py
    cs[2].changes[0].old_path = "old.py"
    alive = {"new.py": 14}
    cs2 = [mk(T2020, "A", [("new.py", 10, 0), ("gone.py", 7, 0)]),
           cs[1], cs[2]]
    out = tl(cs2, alive)
    assert set(out[0]["files"]) == {"new.py", "gone.py"}
    assert "gone.py" not in out[1]["files"] and out[1]["lines_total"] == 10
    assert set(out[-1]["files"]) == {"new.py"}


def test_lines_nonnegative_and_owner_and_churn():
    cs = [mk(T2020, "A", [("a.py", 5, 0)]),
          mk(T2020 + 100 * DAY, "B", [("a.py", 8, 20)])]
    out = tl(cs, {"a.py": 1})
    f0 = out[0]["files"]["a.py"]
    assert f0 == {"lines": 5, "churn": 5, "owner": "A"}
    assert all(v["lines"] >= 0 for s in out for v in s["files"].values())
    last = out[-1]["files"]["a.py"]
    assert last["owner"] == "B" and last["churn"] == 33
    assert out[0]["authors_active"] == 1 and out[1]["authors_active"] == 1


def test_top200_and_last_snapshot_matches_alive():
    files = {f"f{i}.py": i + 1 for i in range(300)}
    cs = [mk(T2020, "A", [(p, n, 0) for p, n in files.items()])]
    out = tl(cs, files)
    assert len(out[-1]["files"]) == 200
    assert "f299.py" in out[-1]["files"] and "f0.py" not in out[-1]["files"]
    assert out[-1]["lines_total"] == sum(files.values())


def test_size_limit_and_json():
    cs, alive = [], {}
    for q in range(60):
        fs = [(f"dir{q}/{'x' * 60}/file_{q}_{i}.py", 50 + i, 1) for i in range(200)]
        cs.append(mk(T2020 + q * 91 * DAY, "Author Name", fs))
        alive.update({p: 10 for p, _, _ in fs})
    out = tl(cs, alive)
    raw = json.dumps(out)
    assert len(raw) <= 1_500_000
    assert len(out) >= 55
    json.loads(raw)


def test_empty_repo():
    ctx = Context(repo=".", commits=[], alive={}, blame_map={}, now=0, lang="en",
                  config=Config())
    assert timeline.run(ctx) == {}
