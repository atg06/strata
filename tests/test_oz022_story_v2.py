"""OZ-022: hikâye v2."""
import json
from pathlib import Path

from strata.analysis import analyze
from strata.analyzers.core import compute_strata, compute_weekly
from strata.analyzers.story import build_story, fmt_num
from strata.model import Commit, FileChange

FIX = Path(__file__).parent / "fixtures" / "sample_v2.json"


def _sample():
    return json.loads(FIX.read_text(encoding="utf-8"))


def test_binlik_ayrac_tr_en():
    assert fmt_num(42126, "en") == "42,126" and fmt_num(42126, "tr") == "42.126"
    assert fmt_num(1234567.5, "tr", 1) == "1.234.567,5" and fmt_num(1234567.5, "en", 1) == "1,234,567.5"
    d = _sample()
    n = int(d["meta"]["lines_alive"])        # fixture yenilenince sabit sayıya bağımlı kalmasın
    en = " ".join(build_story(d, "en"))
    tr = " ".join(build_story(d, "tr"))
    assert f"{n:,}" in en and f"{n:,}".replace(",", ".") in tr and str(n) not in en + tr


def test_cumle_sayisi_8_12():
    d = _sample()
    for lang in ("en", "tr"):
        n = len(build_story(d, lang))
        assert 8 <= n <= 12, (lang, n)


def test_icerik_saglik_terk_fix():
    s = " ".join(build_story(_sample(), "en"))
    assert "health grade is" in s and "weakest component" in s
    assert "abandoned" in s and "fix ratio" in s.lower()
    t = " ".join(build_story(_sample(), "tr"))
    assert "Sağlık notu" in t and "terk edilmiş" in t


def test_code_tercih_edilir():
    d = _sample()
    d["hotspots"] = [{"path": "tests/test_x.py", "kind": "test", "churn": 900, "lines": 10, "score": 100.0, "commits": 9},
                     {"path": "src/real.py", "kind": "code", "churn": 500, "lines": 10, "score": 80.0, "commits": 5,
                      "complexity_mean": 2.5}]
    s = build_story(d, "en")
    hot = [x for x in s if "hottest" in x][0]
    assert "src/real.py" in hot and "test_x" not in hot and "2.50" in hot
    # code yoksa herhangi biri
    d["hotspots"] = [d["hotspots"][0]]
    assert "tests/test_x.py" in [x for x in build_story(d, "en") if "hottest" in x][0]


def _commits(msgs, files):
    cs = []
    base = 1_600_000_000
    for i, m in enumerate(msgs):
        cs.append(Commit(sha=f"{i:040d}", author="A", email="a@x", timestamp=base + i * 3 * 86400,
                         tz_offset_minutes=0, message=m,
                         changes=[FileChange(path=files[i % len(files)], added=3, deleted=1)]))
    return cs


def _eras(msgs, files=("src/a.py",), lang="en"):
    cs = _commits(msgs, list(files))
    return compute_strata(compute_weekly(cs), cs, lang)


def test_cag_adlari_icerikten():
    msgs = ["init"] * 6 + ["fix: crash"] * 3  # tek çağ: ilk çağ = Kuruluş
    assert _eras(msgs)[0]["name"] == "Founding Era"
    # ilk çağ kuruluş; sonraki çağ hata avı
    cs = _commits(["init"] * 8, ["src/a.py"])
    late = _commits(["fix: boom"] * 8, ["src/a.py"])
    for i, c in enumerate(late):
        c.timestamp += 400 * 86400
        c.sha = f"{100 + i:040d}"
    allc = cs + late
    st = compute_strata(compute_weekly(allc), allc, "en")
    assert st[0]["name"] == "Founding Era" and st[-1]["name"] == "Bug Hunt"
    assert st[-1]["dominant_type"] == "fix"
    tr = compute_strata(compute_weekly(allc), allc, "tr")
    assert tr[-1]["name"] == "Hata Avı"


def test_cag_adi_tur_ve_dizin():
    def second(msgs, f):
        a = _commits(["init"] * 8, ["src/a.py"])
        b = _commits(msgs, f)
        for i, c in enumerate(b):
            c.timestamp += 400 * 86400
            c.sha = f"{200 + i:040d}"
        al = a + b
        return compute_strata(compute_weekly(al), al, "en")[-1]
    assert second(["refactor: split"] * 8, ["src/a.py"])["name"] == "Great Refactor"
    assert second(["docs: update"] * 8, ["docs/a.md"])["name"] == "Documentation Period"
    assert second(["test: cover"] * 8, ["tests/test_a.py"])["name"] == "Age of Tests"
    assert second(["tweak"] * 8, ["src/a.py"])["dominant_type"] == "other"


def test_tekrar_roma_rakami():
    parts = []
    for k in range(3):
        grp = _commits(["init" if k == 0 else "fix: x"] * 8, ["src/a.py"])
        for i, c in enumerate(grp):
            c.timestamp += k * 400 * 86400
            c.sha = f"{k * 50 + i:040d}"
        parts += grp
    st = compute_strata(compute_weekly(parts), parts, "en")
    assert [e["name"] for e in st] == ["Founding Era", "Bug Hunt", "Bug Hunt II"]


def test_eksik_bilesenlerle_cokmez():
    d = {"meta": {"repo_name": "r", "first_commit": "2020-01-01", "last_commit": "2020-02-01",
                  "commits": 3, "authors": 1, "files_alive": 1, "lines_alive": 1234}}
    s = build_story(d, "tr")
    assert len(s) == 1 and "1.234" in s[0]
    d["health"] = {"score": 50, "grade": "C", "components": [{"id": "x"}]}
    d["knowledge"] = {"abandoned_ratio": "?", "abandoned": [None]}
    d["defects"] = {"fix_ratio_trend": [{"ratio": None}]}
    d["hotspots"] = [{"path": "a", "churn": 1, "commits": 1, "score": 1.0}]
    assert build_story(d, "en")
    assert build_story({}, "en") and build_story({"meta": {"commits": 0}}, "tr")


def test_analyze_uctan_uca_story(make_repo):
    r = make_repo
    for i in range(6):
        r.commit({"src/a.py": "if x:\n    y\n" * (i + 1)}, author="Ali" if i < 3 else "Veli",
                 date=f"2022-01-{3 + i:02d}T10:00:00+00:00", message="fix: a")
    d = analyze(str(r.path), blame=False, lang="tr", now=1700000000)
    assert d["story"] and all(e.get("dominant_type") for e in d["strata"])
    assert d["warnings"] == []
