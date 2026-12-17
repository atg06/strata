"""OZ-002 testleri: analiz motoru."""
import json
from datetime import datetime, timedelta, timezone

from strata.analysis import (analyze, build_story, compute_coupling,
                             compute_fossils, compute_hotspots, compute_layers,
                             compute_ownership, compute_pulse, compute_strata,
                             compute_weekly, normalize_renames, count_lines)
from strata.gitreader import read_log
from strata.model import Commit, FileChange

KEYS = {"meta", "strata", "weekly", "layers", "hotspots", "coupling",
        "ownership", "fossils", "pulse", "story"}


def ts(y, m, d, h=12, tz=0):
    return int(datetime(y, m, d, h, tzinfo=timezone.utc).timestamp()) - tz * 60


def mk(i, when, author="A", files=(("a.py", 1, 0),), tz=0):
    return Commit(f"s{i}", author, f"{author}@x", when, tz, "m",
                  [FileChange(p, a, d) for p, a, d in files])


def weekly_commits(start, weeks, per=2, author="A"):
    base = datetime(*start, 12, tzinfo=timezone.utc)
    out = []
    for w in range(weeks):
        for k in range(per):
            out.append(mk(len(out), int((base + timedelta(weeks=w, hours=k)).timestamp()), author))
    return out


def test_weekly_bosluk_doldurma_ve_toplam():
    cs = [mk(1, ts(2022, 1, 3), files=(("a", 5, 1),)),
          mk(2, ts(2022, 1, 5), files=(("a", 2, 0),)),
          mk(3, ts(2022, 1, 24), files=(("a", 1, 1),))]
    w = compute_weekly(cs)
    assert [x["week"] for x in w] == ["2022-01-03", "2022-01-10", "2022-01-17", "2022-01-24"]
    assert w[0] == {"week": "2022-01-03", "commits": 2, "added": 7, "deleted": 1}
    assert w[1]["commits"] == 0 and w[3]["deleted"] == 1
    assert compute_weekly([]) == []


def test_sessizlik_cag_boler():
    cs = weekly_commits((2020, 1, 6), 10) + weekly_commits((2021, 1, 4), 10)
    st = compute_strata(compute_weekly(cs), cs, "tr")
    assert len(st) == 2
    assert st[0]["name"] == "Kuruluş Çağı"
    assert st[1]["name"] == "Yeniden Doğuş"
    assert st[0]["end"] < "2020-04" and st[1]["start"] >= "2021-01-04"
    assert sum(e["commits"] for e in st) == len(cs)
    assert all(0 <= e["intensity"] <= 1 for e in st)


def test_kisa_sessizlik_bolmez_ve_en_isim():
    cs = weekly_commits((2020, 1, 6), 5) + weekly_commits((2020, 3, 30), 5)
    st = compute_strata(compute_weekly(cs), cs, "en")
    assert len(st) == 1 and st[0]["name"] == "Founding Era"


def test_cag_sayisi_en_fazla_8():
    cs = []
    for k in range(12):
        cs += weekly_commits((2010 + k, 1, 4), 3)
    st = compute_strata(compute_weekly(cs), cs)
    assert 1 <= len(st) <= 8
    assert sum(e["commits"] for e in st) == len(cs)


def test_yogunluk_degisimi_boler():
    cs = weekly_commits((2020, 1, 6), 30, per=1) + weekly_commits((2020, 8, 3), 30, per=6)
    st = compute_strata(compute_weekly(cs), cs)
    assert len(st) >= 2
    assert st[-1]["intensity"] == 1.0


def test_hotspot_skor_ve_yalniz_yasayan():
    cs = [mk(1, ts(2022, 1, 3), files=(("hot.py", 50, 10), ("cold.py", 1, 0), ("gone.py", 99, 0))),
          mk(2, ts(2022, 1, 4), "B", files=(("hot.py", 20, 20),))]
    hs = compute_hotspots(cs, {"hot.py": 100, "cold.py": 10})
    assert [h["path"] for h in hs] == ["hot.py", "cold.py"]
    assert hs[0]["score"] == 100.0 and hs[0]["churn"] == 100
    assert hs[0]["commits"] == 2 and hs[0]["authors"] == 2
    assert 0 < hs[1]["score"] < 1


def test_coupling_esik_ve_buyuk_commit_atlama():
    cs = []
    for i in range(3):
        cs.append(mk(i, ts(2022, 1, 3 + i), files=(("a", 1, 0), ("b", 1, 0))))
    cs.append(mk(10, ts(2022, 2, 1), files=(("a", 1, 0), ("c", 1, 0))))
    cs.append(mk(11, ts(2022, 2, 2), files=(("a", 1, 0), ("c", 1, 0))))
    alive = {"a", "b", "c"}
    r = compute_coupling(cs, alive)
    assert r == [{"a": "a", "b": "b", "together": 3, "confidence": 1.0}]
    assert len(compute_coupling(cs, alive, min_support=2)) == 2
    big = [mk(i, ts(2022, 1, 3 + i), files=tuple((f"f{j}", 1, 0) for j in range(31)))
           for i in range(4)]
    assert compute_coupling(big, {f"f{j}" for j in range(31)}) == []
    assert compute_coupling(big, {f"f{j}" for j in range(31)}, max_files_per_commit=31)


def test_coupling_guven_min_degisime_gore():
    cs = [mk(i, ts(2022, 1, 3 + i), files=(("a", 1, 0), ("b", 1, 0))) for i in range(3)]
    cs += [mk(10 + i, ts(2022, 2, 1 + i), files=(("a", 1, 0),)) for i in range(5)]
    r = compute_coupling(cs, {"a", "b"})
    assert r[0]["together"] == 3 and r[0]["confidence"] == 1.0  # min(8,3)=3


def test_bus_factor_bilinen_senaryo():
    cs = [mk(1, ts(2022, 1, 3), "Ali", files=tuple((f"a{i}", 10, 0) for i in range(6))),
          mk(2, ts(2022, 1, 4), "Veli", files=tuple((f"b{i}", 10, 0) for i in range(4))),
          mk(3, ts(2022, 1, 5), "Veli", files=(("a0", 3, 0),))]
    alive = {f"a{i}" for i in range(6)} | {f"b{i}" for i in range(4)}
    o = compute_ownership(cs, alive)
    assert o["bus_factor"] == 1  # Ali 6/10 > %50
    names = {a["name"]: a for a in o["authors"]}
    assert names["Ali"]["files_owned"] == 6 and names["Veli"]["files_owned"] == 4
    assert {f["path"]: f["owner"] for f in o["files"]}["a0"] == "Ali"
    # eşit dağılım: 3 kişi 2'şer dosya -> 2 kişi gidince >%50
    cs2 = [mk(i, ts(2022, 1, 3 + i), n, files=((f"{n}{k}", 5, 0) for k in range(2)))
           for i, n in enumerate(["X", "Y", "Z"])]
    alive2 = {f"{n}{k}" for n in "XYZ" for k in range(2)}
    assert compute_ownership(cs2, alive2)["bus_factor"] == 2
    assert compute_ownership([], set())["bus_factor"] == 0


def test_pulse_yerel_saat_ve_gun():
    # 2022-01-03 Pazartesi 23:30 UTC, tz +03:00 -> Salı 02:30
    c1 = mk(1, ts(2022, 1, 3, 23) + 1800, tz=180)
    # Pazartesi 10:00 yerel (UTC-05:00)
    c2 = mk(2, ts(2022, 1, 3, 10, tz=-300), tz=-300)
    p = compute_pulse([c1, c2])
    assert len(p) == 7 and all(len(r) == 24 for r in p)
    assert p[1][2] == 1 and p[0][10] == 1
    assert sum(map(sum, p)) == 2


def test_rename_normalizasyonu():
    cs = [mk(1, ts(2022, 1, 3), files=(("old.py", 5, 0),)),
          Commit("s2", "A", "a", ts(2022, 1, 4), 0, "r", [FileChange("new.py", 0, 0, "old.py")]),
          mk(3, ts(2022, 1, 5), files=(("new.py", 2, 0),))]
    n = normalize_renames(cs)
    assert [c.changes[0].path for c in n] == ["new.py"] * 3


def test_fosil_blame_varsa_ve_yoksa():
    cs = [mk(1, ts(2020, 1, 1), files=(("a", 10, 0),)), mk(2, ts(2022, 1, 1), files=(("b", 4, 0),))]
    now = ts(2023, 1, 1)
    f = compute_fossils({"a": 10, "b": 4}, {"b": [ts(2021, 1, 1), ts(2022, 1, 1)]}, cs, now)
    assert [x["path"] for x in f] == ["a", "b"]
    assert f[0]["oldest_line_date"] == "2020-01-01" and f[0]["median_age_days"] == 1096
    assert f[1]["oldest_line_date"] == "2021-01-01"
    assert 500 < f[1]["median_age_days"] < 600


def test_layers_snapshot_ve_yillik_seri(make_repo):
    r = make_repo
    r.commit({"a.py": "1\n2\n3\n4\n"}, date="2020-06-01T10:00:00+00:00")
    r.commit({"b.py": "1\n2\n"}, date="2021-06-01T10:00:00+00:00")
    cs = normalize_renames(read_log(str(r.path)))
    alive = {"a.py": 4, "b.py": 2}
    L = compute_layers(str(r.path), alive, True, cs)
    assert L["years"] == [2020, 2021]
    assert L["series"][-1]["counts"] == {"2020": 4, "2021": 2}
    assert L["series"][0]["date"] == "2020-12-31" and L["series"][0]["counts"]["2020"] == 4
    L2 = compute_layers(str(r.path), alive, False, cs)
    assert L2["series"][-1]["counts"]["2020"] == 4


def test_layers_silme_orantili():
    cs = [mk(1, ts(2020, 3, 1), files=(("a", 100, 0),)),
          mk(2, ts(2021, 3, 1), files=(("a", 100, 0),)),
          mk(3, ts(2022, 3, 1), files=(("a", 0, 100),))]
    L = compute_layers("/nonexistent", {"a": 100}, False, cs)
    y2021 = [p for p in L["series"] if p["date"] == "2021-12-31"][0]["counts"]
    assert y2021 == {"2020": 100, "2021": 100}
    y2022 = [p for p in L["series"] if p["date"] == "2022-12-31"]
    assert not y2022  # son yıl yerine snapshot var


def test_analyze_json_ve_anahtarlar(make_repo):
    r = make_repo
    for i in range(4):
        r.commit({"src/a.py": "x\n" * (i + 1), "src/b.py": "y\n" * (i + 1)},
                 author="Ayşe", date=f"2022-01-0{3 + i}T10:00:00+03:00")
    r.commit({"README.md": "merhaba\n"}, author="Can", date="2022-02-01T22:00:00+03:00")
    d = analyze(str(r.path), now=ts(2023, 1, 1))
    assert KEYS <= set(d)
    assert {"repo_name", "generated_at", "first_commit", "last_commit", "commits", "authors",
            "files_alive", "lines_alive", "version"} <= set(d["meta"])
    assert d["meta"]["commits"] == 5 and d["meta"]["authors"] == 2
    assert d["meta"]["files_alive"] == 3 and d["meta"]["first_commit"] == "2022-01-03"
    assert json.loads(json.dumps(d)) == d
    assert len(d["pulse"]) == 7 and d["coupling"][0]["together"] == 4
    assert d["fossils"] and 5 <= len(d["story"]) <= 12
    assert d["ownership"]["bus_factor"] >= 1
    assert d["layers"]["years"] == [2022]
    assert d["layers"]["series"][-1]["counts"]["2022"] == d["meta"]["lines_alive"]


def test_analyze_no_blame_ve_bos_repo(make_repo):
    d = analyze(str(make_repo.path), now=ts(2023, 1, 1))
    assert KEYS <= set(d) and d["meta"]["commits"] == 0 and d["weekly"] == []
    json.dumps(d)
    make_repo.commit({"a.py": "1\n2\n"})
    d = analyze(str(make_repo.path), blame=False, now=ts(2023, 1, 1))
    assert d["fossils"][0]["path"] == "a.py"
    json.dumps(d)


def test_story_en_ingilizce_ve_tr(make_repo):
    r = make_repo
    for i in range(4):
        r.commit({"a.py": "x\n" * (i + 1), "b.py": "y\n" * (i + 1)},
                 date=f"2022-01-0{3 + i}T10:00:00+03:00")
    en = analyze(str(r.path), lang="en", now=ts(2023, 1, 1))
    tr = analyze(str(r.path), lang="tr", now=ts(2023, 1, 1))
    joined = " ".join(en["story"])
    assert "commits" in joined and "hottest" in joined and "Founding Era" in joined
    assert "commit ve" not in joined
    assert "En sıcak" in " ".join(tr["story"])
    assert build_story(en, "en") == en["story"]


def test_count_lines(tmp_path):
    (tmp_path / "t.txt").write_bytes(b"a\nb")
    (tmp_path / "bin").write_bytes(b"\0\1\2")
    assert count_lines(str(tmp_path), "t.txt") == 2
    assert count_lines(str(tmp_path), "bin") == 0
    assert count_lines(str(tmp_path), "yok") == 0
