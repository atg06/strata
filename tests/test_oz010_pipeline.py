"""OZ-010: analizör hattı."""
import types

from strata.analysis import analyze, compute_weekly, build_story, _pl  # geri uyum
from strata.analyzers import PIPELINE, Context, run_pipeline, core, story
from strata.config import Config


def _ctx():
    return Context(repo=".", commits=[], alive={}, blame_map={}, now=0, lang="en",
                   config=Config())


def test_pipeline_order_and_stubs():
    names = [m.__name__.rsplit(".", 1)[-1] for m in PIPELINE]
    assert names == ["core", "modules", "timeline", "knowledge", "defects",
                     "complexity", "health", "story"]
    for m in PIPELINE:
        assert callable(m.run)
    assert PIPELINE[1].run(_ctx()) == {}


def test_context_fields():
    c = _ctx()
    assert c.cache == {} and c.data == {}
    assert {"repo", "commits", "alive", "blame_map", "now", "lang", "config",
            "cache", "data"} <= set(Context.__dataclass_fields__)


def test_results_merge_into_data():
    mod = types.SimpleNamespace(__name__="x.extra", run=lambda ctx: {"extra": 1})
    ctx = _ctx()
    run_pipeline(ctx, [mod])
    assert ctx.data["extra"] == 1 and ctx.data["warnings"] == []


def test_analyzer_error_goes_to_warnings():
    def boom(ctx):
        raise ValueError("kırık")
    bad = types.SimpleNamespace(__name__="x.bad", run=boom)
    ok = types.SimpleNamespace(__name__="x.ok", run=lambda ctx: {"ok": True})
    ctx = _ctx()
    run_pipeline(ctx, [bad, ok])
    assert ctx.data["ok"] is True
    assert len(ctx.data["warnings"]) == 1 and "bad" in ctx.data["warnings"][0] \
        and "kırık" in ctx.data["warnings"][0]


def test_analyze_survives_failing_analyzer(make_repo, monkeypatch):
    make_repo.commit({"a.py": "x\n"})
    monkeypatch.setattr(PIPELINE[1], "run", lambda ctx: 1 / 0)
    d = analyze(str(make_repo.path), lang="en")
    assert d["meta"]["commits"] == 1
    assert any("modules" in w and "ZeroDivisionError" in w for w in d["warnings"])


def test_analyze_survives_core_failure(make_repo, monkeypatch):
    make_repo.commit({"a.py": "x\n"})
    monkeypatch.setattr(core, "run", lambda ctx: (_ for _ in ()).throw(RuntimeError("c")))
    d = analyze(str(make_repo.path), lang="en")
    assert d["weekly"] == [] and d["ownership"]["bus_factor"] == 0
    assert d["warnings"]


def test_shared_cache_keys(make_repo, monkeypatch):
    make_repo.commit({"a.py": "1\n2\n"}, author="Ayşe", date="2022-01-03T10:00:00+03:00")
    make_repo.commit({"a.py": "1\n2\n3\n"}, author="Can", date="2022-02-03T10:00:00+03:00")
    seen = {}
    monkeypatch.setattr(PIPELINE[1], "run", lambda ctx: seen.update(ctx.cache) or {})
    analyze(str(make_repo.path), lang="en")
    for k in ("owners", "file_commits", "file_churn", "file_authors", "author_first",
              "author_last", "author_commits", "weekly", "log_status"):
        assert k in seen
    assert seen["owners"]["a.py"][0] == "Ayşe"
    assert seen["file_commits"]["a.py"] == 2
    assert seen["author_last"]["Can"] > seen["author_first"]["Ayşe"]


def test_v1_reexports():
    assert compute_weekly([]) == [] and _pl(1, "commit") == "1 commit"
    assert story.build_story is build_story
    assert core.compute_weekly is compute_weekly


def test_story_present_and_version(make_repo):
    make_repo.commit({"a.py": "x\n"})
    d = analyze(str(make_repo.path), lang="en")
    assert d["story"] and d["meta"]["version"] == "2.0.0" and d["warnings"] == []
