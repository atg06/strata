"""OZ-019: sağlık skoru."""
import json

from strata.analysis import analyze
from strata.analyzers import health
from strata.analyzers.context import Context
from strata.config import Config


def _ctx(lang="en", **data):
    c = Context(repo=".", commits=[], alive={f"f{i}.py": 10 for i in range(20)}, blame_map={},
                now=0, lang=lang, config=Config())
    c.cache["file_churn"] = {f"f{i}.py": 10 + i for i in range(20)}
    c.data.update(data)
    return c


def _full(lang="en", bus=5, ab=0.0):
    types = [{"period": f"2022-Q{q}", "counts": {"fix": 1, "feature": 9}} for q in range(1, 5)]
    types += [{"period": f"2023-Q{q}", "counts": {"fix": 1, "feature": 9}} for q in range(1, 5)]
    return _ctx(lang,
                ownership={"bus_factor": bus, "authors": [{"name": str(i)} for i in range(8)], "files": []},
                knowledge={"abandoned_ratio": ab, "abandoned": [{"path": "old.py"}]},
                defects={"types_over_time": types},
                coupling=[],
                hotspots=[{"path": "a.py", "complexity_mean": 1.0}])


def test_full_components_weights_sum_to_one():
    h = health.run(_full())["health"]
    assert [c["id"] for c in h["components"]] == list(health.WEIGHTS)
    assert abs(sum(c["weight"] for c in h["components"]) - 1) < 1e-3
    assert isinstance(h["score"], int) and 0 <= h["score"] <= 100


def test_bus_factor_table():
    assert [health.bus_factor_score(n) for n in (1, 2, 3, 4, 5, 9)] == [15, 45, 70, 85, 100, 100]


def test_missing_components_redistribute_weights():
    c = _ctx(ownership={"bus_factor": 5, "authors": [{}] * 6, "files": []})
    h = health.run(c)["health"]
    ids = [x["id"] for x in h["components"]]
    assert ids == ["bus_factor", "hotspot_concentration"]
    w = {x["id"]: x["weight"] for x in h["components"]}
    assert abs(w["bus_factor"] - 0.25 / 0.40) < 1e-3
    assert abs(sum(w.values()) - 1) < 1e-3


def test_incomplete_fields_skipped():
    c = _full()
    c.data["knowledge"] = {"authors": []}
    c.data["defects"] = {"files": []}
    ids = [x["id"] for x in health.run(c)["health"]["components"]]
    assert "abandonment" not in ids and "fix_trend" not in ids


def test_grades():
    assert [health.grade(s) for s in (100, 85, 84, 70, 69, 55, 54, 40, 39, 0)] == \
        list("AABBCCDDFF")


def test_fix_trend_rising_is_worse():
    c = _full()
    c.data["defects"]["types_over_time"][-4:] = [
        {"period": f"2023-Q{q}", "counts": {"fix": 6, "feature": 4}} for q in range(1, 5)]
    fx = next(x for x in health.run(c)["health"]["components"] if x["id"] == "fix_trend")
    assert fx["score"] < 30
    steady = next(x for x in health.run(_full())["health"]["components"] if x["id"] == "fix_trend")
    assert steady["score"] > fx["score"]


def test_abandonment_and_complexity_scores():
    c = _full(ab=0.5)
    c.data["hotspots"] = [{"path": "a.py", "complexity_mean": 4.5}]
    comps = {x["id"]: x for x in health.run(c)["health"]["components"]}
    assert comps["abandonment"]["score"] == 50 and comps["complexity"]["score"] == 0


def test_concentration_names_top_file():
    c = _ctx(ownership={"bus_factor": 3, "authors": [{}] * 4, "files": []})
    c.cache["file_churn"] = {"src/core.py": 31, **{f"x{i}.py": 1 for i in range(69)}}
    comp = next(x for x in health.run(c)["health"]["components"] if x["id"] == "hotspot_concentration")
    assert "src/core.py" in comp["explanation"] and "31%" in comp["explanation"]


def test_tr_en_text():
    tr = health.run(_full("tr", bus=1, ab=0.4))["health"]["components"]
    en = health.run(_full("en", bus=1, ab=0.4))["health"]["components"]
    assert tr[0]["label"] != "" and tr[1]["explanation"] != en[1]["explanation"]
    assert "%40" in tr[1]["explanation"] and "40%" in en[1]["explanation"]
    assert all(c["advice"] for c in tr + en)


def test_empty_context_and_json():
    c = Context(repo=".", commits=[], alive={}, blame_map={}, now=0, lang="tr", config=Config())
    h = health.run(c)["health"]
    assert h == {"score": 0, "grade": "F", "components": []}
    json.dumps(health.run(_full()))


def test_e2e_pipeline(make_repo):
    for i in range(5):
        make_repo.commit({"a.py": "x\n" * (3 + i) + "    y\n", "b.py": f"b{i}\n"},
                         date=f"2022-0{i+1}-03T10:00:00+03:00")
    d = analyze(str(make_repo.path), blame=False, now=1700000000)
    h = d["health"]
    assert 0 <= h["score"] <= 100 and h["grade"] in "ABCDF"
    assert {"bus_factor", "hotspot_concentration"} <= {c["id"] for c in h["components"]}
    json.dumps(d)
