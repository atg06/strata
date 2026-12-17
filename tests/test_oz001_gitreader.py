"""OZ-001 testleri: git okuyucu."""
import pytest

from strata.gitreader import (GitError, alive_files, blame_dates,
                              is_git_repo, read_log)

BODY = "".join(f"satır {i}\n" for i in range(10))


def test_siralama_eskiden_yeniye(make_repo):
    r = make_repo
    r.commit({"a.py": "x\n"}, date="2022-01-03T10:00:00+03:00", message="bir")
    r.commit({"a.py": "x\ny\n"}, date="2022-03-03T10:00:00+03:00", message="iki")
    r.commit({"b.py": "z\n"}, date="2023-01-03T10:00:00+03:00", message="üç")
    cs = read_log(str(r.path))
    assert [c.message for c in cs] == ["bir", "iki", "üç"]
    assert cs[0].timestamp < cs[1].timestamp < cs[2].timestamp
    assert cs[0].author == "Ayşe" and cs[0].tz_offset_minutes == 180


def test_numstat_sayilari(make_repo):
    r = make_repo
    r.commit({"a.py": "1\n2\n3\n"})
    r.commit({"a.py": "1\n3\n4\n5\n"}, date="2022-01-04T10:00:00+03:00")
    cs = read_log(str(r.path))
    assert (cs[0].changes[0].added, cs[0].changes[0].deleted) == (3, 0)
    assert (cs[1].changes[0].added, cs[1].changes[0].deleted) == (2, 1)


def test_rename_suslu_parantez(make_repo):
    r = make_repo
    r.commit({"src/old/f.py": BODY})
    r.rename("src/old/f.py", "src/new/f.py", date="2022-01-04T10:00:00+03:00")
    ch = read_log(str(r.path))[1].changes[0]
    assert ch.path == "src/new/f.py" and ch.old_path == "src/old/f.py"


def test_rename_oklu_biçim(make_repo):
    r = make_repo
    r.commit({"old.py": BODY})
    r.rename("old.py", "new.py", date="2022-01-04T10:00:00+03:00")
    ch = read_log(str(r.path))[1].changes[0]
    assert ch.path == "new.py" and ch.old_path == "old.py"


def test_binary_atlanir(make_repo):
    r = make_repo
    r.commit({"img.bin": b"\x00\x01\x02\x03" * 10, "t.txt": "a\n"})
    paths = [c.path for c in read_log(str(r.path))[0].changes]
    assert paths == ["t.txt"]


def test_silme(make_repo):
    r = make_repo
    r.commit({"a.py": "1\n2\n"})
    r.commit({"a.py": None}, date="2022-01-04T10:00:00+03:00")
    cs = read_log(str(r.path))
    assert (cs[1].changes[0].added, cs[1].changes[0].deleted) == (0, 2)
    assert alive_files(str(r.path)) == []


def test_since_filtresi(make_repo):
    r = make_repo
    r.commit({"a.py": "1\n"}, date="2021-01-03T10:00:00+03:00", message="eski")
    r.commit({"a.py": "1\n2\n"}, date="2023-01-03T10:00:00+03:00", message="yeni")
    cs = read_log(str(r.path), since="2022-01-01")
    assert [c.message for c in cs] == ["yeni"]


def test_max_commits(make_repo):
    r = make_repo
    for i in range(4):
        r.commit({"a.py": "x\n" * (i + 1)}, date=f"2022-01-0{i+1}T10:00:00+03:00",
                 message=f"c{i}")
    cs = read_log(str(r.path), max_commits=2)
    assert [c.message for c in cs] == ["c2", "c3"]  # en yeni 2, kronolojik


def test_turkce_ve_bosluklu_dosya_adi(make_repo):
    r = make_repo
    r.commit({"belgeler/Çiçek dosyası ğüşiöı.txt": "a\nb\n"})
    assert read_log(str(r.path))[0].changes[0].path == "belgeler/Çiçek dosyası ğüşiöı.txt"
    assert alive_files(str(r.path)) == ["belgeler/Çiçek dosyası ğüşiöı.txt"]


def test_blame_tarihleri(make_repo):
    r = make_repo
    r.commit({"a.py": "1\n2\n"}, date="2022-01-03T10:00:00+00:00")
    r.commit({"a.py": "1\n2\n3\n"}, date="2023-01-03T10:00:00+00:00")
    d = blame_dates(str(r.path), "a.py")
    assert len(d) == 3 and d[0] == d[1] < d[2]
    assert blame_dates(str(r.path), "yok.py") == []


def test_git_olmayan_dizin(tmp_path):
    assert not is_git_repo(str(tmp_path))
    with pytest.raises(GitError):
        read_log(str(tmp_path))
