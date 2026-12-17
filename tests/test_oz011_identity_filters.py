"""OZ-011: kimlik birleştirme, bot filtresi, dosya filtreleri."""
from strata.analysis import analyze
from strata.config import Config
from strata.filters import DEFAULT_EXCLUDES, PathFilter
from strata.identity import is_bot, normalize_name, resolve_identities
from strata.model import Commit, FileChange


def C(author, email, ts=1, files=("a.py",)):
    return Commit("s%d" % ts, author, email, ts, 0, "m", [FileChange(f, 1, 0) for f in files])


def test_normalize_name_turkish_and_separators():
    assert normalize_name("Şükrü  Öztürk") == normalize_name("sukru.ozturk") == "sukruozturk"
    assert normalize_name("İsmail Çağlar") == "ismailcaglar"
    assert normalize_name("john_doe") == normalize_name("John Doe")


def test_same_email_merges_case_insensitive():
    out = resolve_identities([C("Ali", "A@x.io", 1), C("Ali V", "a@x.io", 2), C("Ali V", "a@x.io", 3)])
    assert {c.author for c in out} == {"Ali V"} and {c.email for c in out} == {"a@x.io"}


def test_same_normalized_name_merges():
    out = resolve_identities([C("Ayşe Yılmaz", "a@1", 1), C("ayse.yilmaz", "b@2", 2),
                              C("ayse.yilmaz", "b@2", 3)])
    assert len({c.author for c in out}) == 1
    assert out[0].author == "ayse.yilmaz"  # en çok commit'li yazım


def test_distinct_people_stay_distinct():
    out = resolve_identities([C("Ali", "a@x", 1), C("Veli", "v@x", 2)])
    assert {c.author for c in out} == {"Ali", "Veli"}


def test_config_aliases_applied():
    out = resolve_identities([C("ayse", "a@x", 1), C("Ayşe Yılmaz", "b@x", 2), C("ayse", "a@x", 3)],
                             aliases={"ayse": "Ayşe Yılmaz"})
    assert {c.author for c in out} == {"Ayşe Yılmaz"}


def test_bot_detection():
    assert is_bot("dependabot[bot]", "49699333+dependabot[bot]@users.noreply.github.com")
    assert is_bot("renovate[bot]") and is_bot("github-actions") and is_bot("greenkeeper[bot]")
    assert is_bot("snyk-bot", "snyk-bot@snyk.io")
    assert is_bot("github-actions", "noreply@github.com")
    assert not is_bot("Robert Botha", "r@x.io")
    assert not is_bot("GitHub", "noreply@github.com")


def test_bots_filtered_by_default_and_optional():
    cs = [C("Ali", "a@x", 1), C("dependabot[bot]", "d@x", 2)]
    assert [c.author for c in resolve_identities(cs)] == ["Ali"]
    assert len(resolve_identities(cs, include_bots=True)) == 2


def test_default_excludes():
    f = PathFilter()
    for p in ["package-lock.json", "web/yarn.lock", "app.min.js", "a/b.min.css", "x.js.map",
              "vendor/lib/x.go", "pkg/node_modules/a/b.js", "dist/main.js", "build/o.c",
              "third_party/z.c", "api.pb.go", "svc_pb2.py", "foo.generated.ts", "Cargo.lock"]:
        assert not f.keep(p), p
    for p in ["src/main.py", "README.md", "distance/a.py", "lib/vendorish.py"]:
        assert f.keep(p), p
    assert "poetry.lock" in DEFAULT_EXCLUDES


def test_user_exclude_include_path():
    f = PathFilter(exclude=["docs/**", "*.svg"], path="src")
    assert f.keep("src/a.py") and not f.keep("lib/a.py") and not f.keep("src/x.svg")
    assert not f.keep("src/docs/a.md")
    g = PathFilter(include=["vendor/**"])
    assert g.keep("vendor/a.go") and not g.keep("src/a.py")
    h = PathFilter(include=["*.py"], exclude=["gen_*.py"])
    assert h.keep("a.py") and not h.keep("gen_a.py")
    assert PathFilter(use_defaults=False).keep("package-lock.json")


def test_filter_commits_and_alive():
    f = PathFilter()
    cs = f.filter_commits([C("a", "a@x", 1, files=("x.py", "yarn.lock"))])
    assert [c.path for c in cs[0].changes] == ["x.py"]
    assert f.filter_alive({"x.py": 3, "dist/a.js": 9}) == {"x.py": 3}


def test_gitreader_mailmap(make_repo):
    make_repo.commit({"a.py": "1\n"}, author="Eski Ad", email="eski@x.io")
    (make_repo.path / ".mailmap").write_text("Yeni Ad <yeni@x.io> <eski@x.io>\n")
    from strata.gitreader import read_log
    assert read_log(str(make_repo.path))[0].author == "Yeni Ad"


def test_analyze_end_to_end(make_repo):
    make_repo.commit({"a.py": "1\n2\n", "package-lock.json": "{}\n{}\n"}, author="Ayşe",
                     email="ayse@x.io", date="2022-01-03T10:00:00+03:00")
    make_repo.commit({"a.py": "1\n2\n3\n", "sub/b.py": "x\n"}, author="ayse.", email="ayse@x.io",
                     date="2022-01-04T10:00:00+03:00")
    make_repo.commit({"a.py": "1\n2\n3\n4\n"}, author="dependabot[bot]", email="d@x.io",
                     date="2022-01-05T10:00:00+03:00")
    d = analyze(str(make_repo.path), lang="en")
    assert d["meta"]["authors"] == 1 and d["meta"]["commits"] == 2
    assert "package-lock.json" not in {h["path"] for h in d["hotspots"]}
    assert d["meta"]["files_alive"] == 2
    d2 = analyze(str(make_repo.path), lang="en", config=Config(include_bots=True))
    assert d2["meta"]["commits"] == 3 and d2["meta"]["authors"] == 2
    d3 = analyze(str(make_repo.path), lang="en", config=Config(path="sub"))
    assert d3["meta"]["files_alive"] == 1 and list(d3["ownership"]["files"])[0]["path"] == "sub/b.py"
    d4 = analyze(str(make_repo.path), lang="en", config=Config(exclude=["sub/**"]))
    assert d4["meta"]["files_alive"] == 1
