"""OZ-016: bilgi kaybı."""
import json

from strata.analyzers import Context, core, knowledge
from strata.config import Config
from strata.model import Commit, FileChange

D = 86400
NOW = 1_700_000_000


def mk(author, days_ago, files, now=NOW):
    return Commit(sha=f"{author}{days_ago}{files[0]}", author=author, email="", timestamp=now - days_ago * D,
                  tz_offset_minutes=0, message="x",
                  changes=[FileChange(path=f, added=10, deleted=0) for f in files])


def ctx_for(commits, alive, thresholds=None, now=NOW):
    cfg = Config()
    if thresholds:
        cfg.thresholds = thresholds
    commits = sorted(commits, key=lambda c: c.timestamp)
    ctx = Context(repo=".", commits=commits, alive=alive, blame_map={}, now=now, lang="tr", config=cfg)
    ctx.cache.update(core.shared_stats(commits, alive))
    return ctx


def test_departure_needs_both_conditions():
    # Eski, repo aktif -> ayrıldı; Eski2'nin son commit'i 200g, repo son 150g önce -> ayrılmadı
    cs = [mk("Eski", 400, ["a.py"]), mk("Yeni", 5, ["b.py"])]
    k = knowledge.run(ctx_for(cs, {"a.py": 100, "b.py": 50}))["knowledge"]
    a = {x["name"]: x for x in k["authors"]}
    assert a["Eski"]["active"] is False and a["Yeni"]["active"] is True


def test_dead_repo_nobody_departed():
    cs = [mk("A", 400, ["a.py"]), mk("B", 350, ["b.py"])]
    k = knowledge.run(ctx_for(cs, {"a.py": 10, "b.py": 10}))["knowledge"]
    assert all(x["active"] for x in k["authors"])
    assert k["abandoned"] == [] and k["abandoned_ratio"] == 0.0


def test_inactive_days_threshold_config():
    cs = [mk("A", 120, ["a.py"]), mk("B", 1, ["b.py"])]
    alive = {"a.py": 10, "b.py": 10}
    k1 = knowledge.run(ctx_for(cs, alive))["knowledge"]
    k2 = knowledge.run(ctx_for(cs, alive, {"inactive_days": 100}))["knowledge"]
    assert {x["name"]: x["active"] for x in k1["authors"]}["A"] is True
    assert {x["name"]: x["active"] for x in k2["authors"]}["A"] is False


def test_abandoned_ratio_and_order():
    cs = [mk("Eski", 500, ["a.py", "c.py"]), mk("Yeni", 2, ["b.py"])]
    k = knowledge.run(ctx_for(cs, {"a.py": 300, "c.py": 100, "b.py": 600}))["knowledge"]
    assert [r["path"] for r in k["abandoned"]] == ["a.py", "c.py"]
    assert k["abandoned_ratio"] == 0.4
    assert k["abandoned"][0]["owner"] == "Eski" and k["abandoned"][0]["last_touch"]


def test_last_touch_is_file_last_change():
    cs = [mk("Eski", 500, ["a.py"]), mk("Yeni", 2, ["a.py"]), mk("Yeni", 1, ["b.py"])]
    cs[1].changes[0].added = 1  # Eski sahip kalır
    k = knowledge.run(ctx_for(cs, {"a.py": 50, "b.py": 5}))["knowledge"]
    import datetime as dt
    assert k["abandoned"][0]["last_touch"] == dt.datetime.fromtimestamp(NOW - 2 * D, dt.timezone.utc).strftime("%Y-%m-%d")
    assert k["abandoned"][0]["path"] == "a.py"


def test_lines_owned_and_files_owned():
    cs = [mk("A", 3, ["x/a.py", "x/b.py"]), mk("B", 2, ["y/c.py"])]
    k = knowledge.run(ctx_for(cs, {"x/a.py": 30, "x/b.py": 20, "y/c.py": 7}))["knowledge"]
    a = {x["name"]: x for x in k["authors"]}
    assert a["A"]["lines_owned"] == 50 and a["A"]["files_owned"] == 2 and a["B"]["lines_owned"] == 7


def test_knowledge_island():
    cs = [mk("Solo", 10 + i, [f"core/m/f{i}.py"]) for i in range(4)]
    cs += [mk("A", 5, ["lib/u/a.py", "lib/u/b.py", "lib/u/c.py"]),
           mk("B", 4, ["lib/u/a.py", "lib/u/b.py", "lib/u/c.py"])]
    alive = {f"core/m/f{i}.py": 10 for i in range(4)}
    alive.update({"lib/u/a.py": 5, "lib/u/b.py": 5, "lib/u/c.py": 5})
    isl = knowledge.run(ctx_for(cs, alive))["knowledge"]["knowledge_islands"]
    assert [i["module"] for i in isl] == ["core/m"] and isl[0]["owner"] == "Solo"


def test_island_needs_three_files():
    cs = [mk("Solo", 3, ["m/n/a.py", "m/n/b.py"])]
    assert knowledge.run(ctx_for(cs, {"m/n/a.py": 1, "m/n/b.py": 1}))["knowledge"]["knowledge_islands"] == []


def test_knowledge_map_top5_and_cap():
    cs = [mk("A", 3, [f"d{i}/s/f.py" for i in range(7)])]
    alive = {f"d{i}/s/f.py": 10 + i for i in range(7)}
    km = knowledge.run(ctx_for(cs, alive))["knowledge"]["knowledge_map"]
    assert len(km["A"]) == 5 and km["A"][0]["share"] == 1.0
    cs = [mk(f"u{i}", 3, [f"p{i}/f.py"]) for i in range(20)]
    km = knowledge.run(ctx_for(cs, {f"p{i}/f.py": 5 + i for i in range(20)}))["knowledge"]["knowledge_map"]
    assert len(km) == 15


def test_empty_repo_and_json():
    k = knowledge.run(ctx_for([], {}))["knowledge"]
    assert k["authors"] == [] and k["abandoned_ratio"] == 0.0 and k["knowledge_islands"] == []
    cs = [mk("A", 400, ["a.py"]), mk("B", 1, ["b.py"])]
    json.dumps(knowledge.run(ctx_for(cs, {"a.py": 3, "b.py": 4})))
