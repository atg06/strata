"""K-019: dosya türü etiketi."""
import pytest

from strata.filekind import kind

CASES = [
    ("src/app.py", "code"), ("main.go", "code"), ("lib/util.ts", "code"), ("web/app.jsx", "code"),
    ("src/Main.java", "code"), ("a/b/c.rs", "code"), ("scripts/run.sh", "code"), ("style/site.css", "code"),
    ("tests/test_a.py", "test"), ("test/helper.py", "test"), ("pkg/foo_test.go", "test"),
    ("src/a.spec.ts", "test"), ("web/b.test.js", "test"), ("src/__tests__/x.js", "test"),
    ("test_standalone.py", "test"), ("tests/conftest.py", "test"),
    ("docs/index.rst", "docs"), ("README.md", "docs"), ("CHANGELOG", "docs"), ("notes.txt", "docs"),
    ("docs/conf.py", "docs"), ("CHANGELOG.rst", "docs"), ("sub/readme.md", "docs"),
    ("pyproject.toml", "config"), ("ci.yaml", "config"), ("ci.yml", "config"), ("package.json", "config"),
    ("tox.ini", "config"), ("setup.cfg", "config"), (".github/workflows/x.yml", "config"),
    (".github/CODEOWNERS", "config"), ("Dockerfile", "config"), ("Makefile", "config"),
    ("logo.png", "other"), ("data.bin", "other"), ("archive.zip", "other"), ("", "other"),
    ("./src/app.py", "code"), ("src\\app.py", "code"),
]


@pytest.mark.parametrize("path,expected", CASES)
def test_kind(path, expected):
    assert kind(path) == expected


def test_kind_in_analysis_outputs(make_repo):
    from strata.analysis import analyze
    r = make_repo
    for i in range(3):
        r.commit({"src/a.py": "x\n" * (i + 2), "tests/test_a.py": "y\n" * (i + 2),
                  "README.md": "z\n" * (i + 1)}, author="Eski" if i == 0 else "Yeni",
                 date=f"2020-0{i + 1}-0{i + 3}T10:00:00+00:00", message="fix bug")
    d = analyze(str(r.path), blame=False, now=1900000000)
    got = {h["path"]: h["kind"] for h in d["hotspots"]}
    assert got["src/a.py"] == "code" and got["tests/test_a.py"] == "test" and got["README.md"] == "docs"
    assert all("kind" in f for f in d["complexity"]["files"])
    assert all("kind" in f for f in d["defects"]["files"])
    assert all("kind" in f for f in d["knowledge"]["abandoned"])
