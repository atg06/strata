"""OZ-022 (temel: OZ-010): hikâye üretimi."""
from __future__ import annotations

from datetime import date

from ..filekind import kind as _kind
from .core import DAYS


def _pl(n, word: str) -> str:
    """EN tekil/çoğul: 1 commit, 2 commits."""
    return f"{n} {word}" + ("" if n == 1 else "s")


def fmt_num(n, lang: str = "en", dec: int = 0) -> str:
    """Binlik ayraçlı sayı: EN 42,126 / TR 42.126 (ondalık: TR virgül)."""
    try:
        txt = f"{float(n):,.{dec}f}" if dec else f"{int(round(float(n))):,}"
    except (TypeError, ValueError):
        return str(n)
    if lang == "en":
        return txt
    return txt.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _pl(n, word: str) -> str:
    """EN tekil/çoğul: 1 commit, 2 commits."""
    return f"{n} {word}" + ("" if n == 1 else "s")


def _plf(n, word: str, lang: str) -> str:
    return f"{fmt_num(n, lang)} {word}" + ("" if n == 1 else "s")


def _kind_of(h: dict) -> str:
    return h.get("kind") or _kind(h.get("path", ""))


def _fix_delta(defects: dict):
    tr = defects.get("fix_ratio_trend") if isinstance(defects, dict) else None
    if not isinstance(tr, list):
        return None
    ratios = [r["ratio"] for r in tr if isinstance(r, dict) and isinstance(r.get("ratio"), (int, float))]
    if len(ratios) < 2:
        return None
    recent = ratios[-4:]
    prev = ratios[-8:-4] or ratios[:-len(recent)]
    if not prev:
        return None
    return sum(recent) / len(recent), sum(prev) / len(prev)


def build_story(data: dict, lang: str = "tr") -> list[str]:
    """8-12 cümlelik anlatı; eksik veri bölümleri atlanır, asla çökmez."""
    tr = lang != "en"
    L = "tr" if tr else "en"
    N = lambda x, d=0: fmt_num(x, L, d)  # noqa: E731
    S: list[str] = []
    meta = data.get("meta") or {}
    if not meta.get("commits"):
        return ["Bu depoda analiz edilecek commit yok." if tr else "There are no commits to analyze in this repository."]
    if tr:
        S.append(f"{meta['repo_name']}, {meta['first_commit']} ile {meta['last_commit']} arasında "
                 f"{N(meta['commits'])} commit ve {N(meta['authors'])} yazarla yazıldı; bugün "
                 f"{N(meta['files_alive'])} dosyada {N(meta['lines_alive'])} satır yaşıyor.")
    else:
        la = meta["lines_alive"]
        S.append(f"{meta['repo_name']} was written between {meta['first_commit']} and {meta['last_commit']} "
                 f"with {_plf(meta['commits'], 'commit', L)} by {_plf(meta['authors'], 'author', L)}; today "
                 f"{_plf(la, 'line', L)} {'lives' if la == 1 else 'live'} in {_plf(meta['files_alive'], 'file', L)}.")

    hl = data.get("health") or {}
    comps = [c for c in (hl.get("components") or []) if isinstance(c, dict) and "score" in c]
    if isinstance(hl.get("score"), (int, float)) and hl.get("grade"):
        if comps:
            w = min(comps, key=lambda c: (c["score"], c.get("id", "")))
            S.append((f"Sağlık notu {hl['grade']} ({N(hl['score'])}/100); en zayıf bileşen “{w.get('label', w.get('id'))}” "
                      f"({N(w['score'])}/100).") if tr else
                     (f"The health grade is {hl['grade']} ({N(hl['score'])}/100); the weakest component is "
                      f"“{w.get('label', w.get('id'))}” at {N(w['score'])}/100."))
        else:
            S.append(f"Sağlık notu {hl['grade']} ({N(hl['score'])}/100)." if tr else
                     f"The health grade is {hl['grade']} ({N(hl['score'])}/100).")

    hs = data.get("hotspots") or []
    if hs:
        h = next((x for x in hs if _kind_of(x) == "code"), hs[0])
        cx = h.get("complexity_mean")
        if tr:
            s = (f"En sıcak {'kod ' if _kind_of(h) == 'code' else ''}dosyası {h['path']}: {N(h['churn'])} satırlık değişim ve "
                 f"{N(h['commits'])} commit ile erozyon skoru {N(h['score'], 1)}")
            s += f", ortalama girinti karmaşıklığı {N(cx, 2)}." if cx else "."
        else:
            s = (f"The hottest {'code ' if _kind_of(h) == 'code' else ''}file is {h['path']}: {_plf(h['churn'], 'line', L)} of churn "
                 f"over {_plf(h['commits'], 'commit', L)}, erosion score {N(h['score'], 1)}")
            s += f", with a mean indentation complexity of {N(cx, 2)}." if cx else "."
        S.append(s)

    cp = data.get("coupling") or []
    if cp:
        c = cp[0]
        pct = int(round(c["confidence"] * 100))
        S.append((f"En güçlü fay hattı {c['a']} ile {c['b']} arasında: {N(c['together'])} kez birlikte değişti "
                  f"(güven %{pct}).") if tr else
                 (f"The strongest fault line runs between {c['a']} and {c['b']}: they changed together "
                  f"{N(c['together'])} times ({pct}% confidence)."))

    own = data.get("ownership") or {}
    bf = own.get("bus_factor", 0)
    if bf:
        if tr:
            s = f"Bus factor {N(bf)}: dosyaların yarısından fazlasının bilgisi yalnızca {N(bf)} kişide."
            if bf <= 1:
                s += " Bu ciddi bir risk."
        else:
            s = f"Bus factor is {N(bf)}: more than half of the files depend on just {N(bf)} "
            s += "person." if bf == 1 else "people."
            if bf <= 1:
                s += " That is a serious risk."
        S.append(s)

    kn = data.get("knowledge") or {}
    if isinstance(kn.get("abandoned_ratio"), (int, float)) and kn["abandoned_ratio"] > 0:
        pct = int(round(kn["abandoned_ratio"] * 100))
        ab = kn.get("abandoned") or []
        top = ab[0] if ab and isinstance(ab[0], dict) and ab[0].get("path") else None
        if tr:
            s = f"Yaşayan kodun %{pct}'i artık projede olmayan yazarlara ait"
            s += (f"; en büyük terk edilmiş dosya {top['path']} ({N(top['lines'])} satır, sahibi {top['owner']})." if top else ".")
        else:
            s = f"{pct}% of the living code belongs to authors who have left"
            s += (f"; the largest abandoned file is {top['path']} ({_plf(top['lines'], 'line', L)}, owned by {top['owner']})." if top else ".")
        S.append(s)
    isl = kn.get("knowledge_islands") or []
    if isl and isinstance(isl[0], dict) and isl[0].get("module"):
        i = isl[0]
        p = int(round(float(i.get("share", 0)) * 100))
        S.append((f"{i['module']} bir bilgi adacığı: işlerin %{p}'i yalnızca {i['owner']} tarafından yapılmış.") if tr else
                 (f"{i['module']} is a knowledge island: {p}% of the work there was done by {i['owner']} alone."))

    fd = _fix_delta(data.get("defects") or {})
    if fd:
        rm, pm = int(round(fd[0] * 100)), int(round(fd[1] * 100))
        d = fd[0] - fd[1]
        if tr:
            trend = "artıyor" if d > 0.02 else "azalıyor" if d < -0.02 else "yatay seyrediyor"
            S.append(f"Hata düzeltme oranı {trend}: son çeyreklerde %{rm}, öncesinde %{pm}.")
        else:
            trend = "is rising" if d > 0.02 else "is falling" if d < -0.02 else "is flat"
            S.append(f"The fix ratio {trend}: {rm}% in recent quarters versus {pm}% before.")

    st = data.get("strata") or []
    if st:
        def span(e):
            return (date.fromisoformat(e["end"]) - date.fromisoformat(e["start"])).days
        e = max(st, key=span)
        S.append((f"En uzun çağ “{e['name']}” ({e['start']} – {e['end']}, {N(e['commits'])} commit).") if tr else
                 (f"The longest era is “{e['name']}” ({e['start']} to {e['end']}, {_plf(e['commits'], 'commit', L)})."))

    fo = data.get("fossils") or []
    if fo:
        f = fo[0]
        S.append((f"En eski fosil {f['path']}: {f['oldest_line_date']} tarihli satırlar hâlâ yaşıyor.") if tr else
                 (f"The oldest fossil is {f['path']}: lines from {f['oldest_line_date']} are still alive."))
    ly = data.get("layers") or {}
    if ly.get("series") and len(S) < 11:
        snap = ly["series"][-1]["counts"]
        if snap:
            y, n = max(snap.items(), key=lambda kv: kv[1])
            if n > 0:
                S.append((f"En kalın katman {y} yılından: bugünkü satırların {N(n)} tanesi o yıl yazıldı.") if tr else
                         (f"The thickest layer is from {y}: {N(n)} of today's lines were written that year."))
    pulse = data.get("pulse") or []
    if pulse and any(any(r) for r in pulse):
        hour_tot = [sum(pulse[d][h] for d in range(7)) for h in range(24)]
        day_tot = [sum(r) for r in pulse]
        h = hour_tot.index(max(hour_tot))
        d = day_tot.index(max(day_tot))
        S.append((f"En yoğun saat {h:02d}:00 civarı; en yoğun gün {DAYS['tr'][d]}.") if tr else
                 (f"The busiest hour is around {h:02d}:00 and the busiest day is {DAYS['en'][d]}."))
    return S[:12]


def run(ctx) -> dict:
    return {"story": build_story(ctx.data, ctx.lang)}
