"""OZ-014: modül ağacı ve modül coupling."""
import json
import time

from strata.analyzers import modules
from strata.analyzers.context import Context
from strata.config import Config
from strata.model import Commit, FileChange

DAY = 86400
T0 = 1_600_000_000


def mk(ts, author, files, i=[0]):
    i[0] += 1
    return Commit(f"s{i[0]}", author, author + "@x", ts, 0, "m",
                  [FileChange(p, a, d) for p, a, d in files])


def ctx_for(commits, alive, owners=None, hotspots=None, blame=None):
    ctx = Context(repo=".", commits=commits, alive=alive, blame_map=blame or {},
                  now=T0 + 1000 * DAY, lang="en", config=Config())
    from strata.analyzers import core
    ctx.cache.update(core.shared_stats(commits, alive))
    ctx.data["hotspots"] = hotspots or []
    return ctx


def walk(n):
    yield n
    for c in n["children"]:
        yield from walk(c)


def basic():
    cs = [mk(T0, "A", [("src/a/x.py", 10, 0), ("src/b/y.py", 20, 0), ("top.py", 5, 0)]),
          mk(T0 + DAY, "B", [("src/a/z.py", 30, 0)]),
          mk(T0 + 2 * DAY, "A", [("src/a/x.py", 4, 1)])]
    alive = {"src/a/x.py": 13, "src/b/y.py": 20, "top.py": 5, "src/a/z.py": 30}
    return cs, alive


def test_tree_totals_equal_file_totals():
    cs, alive = basic()
    ctx = ctx_for(cs, alive)
    root = modules.run(ctx)["modules"]
    assert root["path"] == "" and root["lines"] == sum(alive.values())
    assert root["churn"] == sum(ctx.cache["file_churn"].values())
    src = next(c for c in root["children"] if c["path"] == "src")
    a = next(c for c in src["children"] if c["path"] == "src/a")
    assert a["lines"] == 43 and src["lines"] == 63 and a["files"] == 2
    assert root["commits"] == 3 and a["commits"] == 3 and a["authors"] == 2


def test_children_lines_leq_parent_and_fields():
    cs, alive = basic()
    root = modules.run(ctx_for(cs, alive))["modules"]
    for n in walk(root):
        assert {"path", "lines", "churn", "commits", "authors", "owner", "owner_share",
                "bus_factor", "hotspot_score", "age_median_days", "children"} <= set(n)
        assert sum(c["lines"] for c in n["children"]) <= n["lines"]


def test_depth_limit():
    p = "a/b/c/d/e/f/g.py"
    cs = [mk(T0, "A", [(p, 5, 0)])]
    root = modules.run(ctx_for(cs, {p: 5}))["modules"]

    def depth(n):
        return 1 + max(depth(c) for c in n["children"]) if n["children"] else 0
    assert depth(root) == 4
    deepest = [n for n in walk(root) if not n["children"]][0]
    assert deepest["path"] == "a/b/c/d" and deepest["lines"] == 5


def test_other_grouping_over_40_siblings():
    cs, alive = [], {}
    for i in range(50):
        p = f"d{i:02d}/f.py"
        alive[p] = 100 - i
        cs.append(mk(T0 + i, "A", [(p, 100 - i, 0)]))
    root = modules.run(ctx_for(cs, alive))["modules"]
    assert len(root["children"]) == 40
    other = root["children"][-1]
    assert other["name"] == "(other)" and other["path"] == "(other)"
    assert other["files"] == 11
    assert sum(c["lines"] for c in root["children"]) == root["lines"]


def test_bus_factor_hotspot_age_owner():
    cs, alive = basic()
    hot = [{"path": "src/a/x.py", "score": 80.0}, {"path": "src/b/y.py", "score": 100.0}]
    blame = {"src/b/y.py": [T0 + 900 * DAY] * 3}
    root = modules.run(ctx_for(cs, alive, hotspots=hot, blame=blame))["modules"]
    src = next(c for c in root["children"] if c["path"] == "src")
    a = next(c for c in src["children"] if c["path"] == "src/a")
    b = next(c for c in src["children"] if c["path"] == "src/b")
    assert src["hotspot_score"] == 100.0 and a["hotspot_score"] == 80.0
    assert b["age_median_days"] == 100 and a["age_median_days"] is None
    assert b["bus_factor"] == 1 and b["owner"] == "A" and b["owner_share"] == 1.0
    assert root["bus_factor"] >= 1


def test_module_coupling_threshold_and_confidence():
    cs = []
    for i in range(3):
        cs.append(mk(T0 + i, "A", [("m1/x/a.py", 1, 0), ("m2/y/b.py", 1, 0)]))
    cs.append(mk(T0 + 10, "A", [("m1/x/a.py", 1, 0), ("m3/z.py", 1, 0)]))
    cs.append(mk(T0 + 11, "A", [("m1/x/a.py", 1, 0), ("m3/z.py", 1, 0)]))
    alive = {"m1/x/a.py": 5, "m2/y/b.py": 3, "m3/z.py": 2}
    out = modules.run(ctx_for(cs, alive))
    mc = out["module_coupling"]
    assert len(mc) == 1  # m1/x–m3 yalnız 2 kez
    assert mc[0] == {"a": "m1/x", "b": "m2/y", "together": 3, "confidence": 1.0}


def test_json_and_empty_and_speed():
    cs, alive = basic()
    out = modules.run(ctx_for(cs, alive))
    json.dumps(out)
    empty = Context(repo=".", commits=[], alive={}, blame_map={}, now=0, lang="en",
                    config=Config())
    assert modules.run(empty) == {}
    big_cs = [mk(T0 + i, "A", [(f"p{i % 30}/q{i % 7}/f{i}.py", 3, 1)]) for i in range(2000)]
    big_alive = {f"p{i % 30}/q{i % 7}/f{i}.py": 2 for i in range(2000)}
    t = time.time()
    modules.run(ctx_for(big_cs, big_alive))
    assert time.time() - t < 5
