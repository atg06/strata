"""OZ-019 (health): 0-100 sağlık skoru + harf notu, alt skorlar (TR/EN açıklama + öneri).

Eksik girdi (knowledge/defects/complexity yoksa) olan bileşen atlanır; ağırlık
kalanlara orantılı dağıtılır.
"""
from __future__ import annotations

from typing import Optional

WEIGHTS = {"bus_factor": 0.25, "abandonment": 0.20, "hotspot_concentration": 0.15,
           "fix_trend": 0.15, "coupling_density": 0.10, "complexity": 0.15}

LABELS = {
    "tr": {"bus_factor": "Bus factor", "abandonment": "Terk edilme",
           "hotspot_concentration": "Hotspot yoğunlaşması", "fix_trend": "Hata düzeltme trendi",
           "coupling_density": "Bağımlılık yoğunluğu", "complexity": "Karmaşıklık"},
    "en": {"bus_factor": "Bus factor", "abandonment": "Abandonment",
           "hotspot_concentration": "Hotspot concentration", "fix_trend": "Fix trend",
           "coupling_density": "Coupling density", "complexity": "Complexity"},
}


def grade(score: float) -> str:
    for g, lo in (("A", 85), ("B", 70), ("C", 55), ("D", 40)):
        if score >= lo:
            return g
    return "F"


def _lin(x: float, good: float, bad: float) -> float:
    """good -> 100, bad -> 0 doğrusal; sınırlandırılmış."""
    if good == bad:
        return 100.0
    t = (x - bad) / (good - bad)
    return max(0.0, min(1.0, t)) * 100.0


def _pct(x: float) -> int:
    return int(round(x * 100))


def _t(lang: str, tr: str, en: str) -> str:
    return en if lang == "en" else tr


def bus_factor_score(bus: int) -> float:
    return {0: 0.0, 1: 15.0, 2: 45.0, 3: 70.0, 4: 85.0}.get(bus, 100.0 if bus >= 5 else 0.0)


# ------------------------------------------------------------------ bileşenler
def _bus(ctx, lang):
    own = ctx.data.get("ownership") or {}
    if "bus_factor" not in own:
        return None
    bus = int(own["bus_factor"])
    n_auth = len(own.get("authors") or [])
    s = bus_factor_score(bus)
    if n_auth:  # küçük ekipte tavan: yazar sayısını aşan skor olmaz
        s = min(s, bus_factor_score(n_auth))
    return {
        "score": s, "value": bus,
        "explanation": _t(lang,
                          f"Dosyaların yarısından fazlası yalnızca {bus} kişide toplanıyor ({n_auth} yazar içinden).",
                          f"More than half of the files are held by just {bus} {"person" if bus == 1 else "people"} (out of {n_auth} author{"" if n_auth == 1 else "s"})."),
        "advice": _t(lang, "Kritik modüllerde eşli çalışma ve kod incelemesi ile bilgiyi yayın.",
                     "Spread knowledge of critical modules through pair work and code review."),
    }


def _aband(ctx, lang):
    k = ctx.data.get("knowledge")
    if not isinstance(k, dict) or not isinstance(k.get("abandoned_ratio"), (int, float)):
        return None
    r = float(k["abandoned_ratio"])
    top = ""
    ab = k.get("abandoned") or []
    if ab and isinstance(ab[0], dict) and ab[0].get("path"):
        top = ab[0]["path"]
    ex_tr = f"Yaşayan kodun %{_pct(r)}'i ayrılmış yazarlara ait." + (f" En büyüğü: {top}." if top else "")
    ex_en = f"{_pct(r)}% of living code belongs to departed authors." + (f" Largest: {top}." if top else "")
    return {"score": _lin(r, 0.0, 1.0), "value": round(r, 3),
            "explanation": _t(lang, ex_tr, ex_en),
            "advice": _t(lang, "Terk edilmiş dosyalar için yeni sahip atayın ve bilgi aktarımı yapın.",
                         "Assign new owners to abandoned files and run knowledge-transfer sessions.")}


def _hot(ctx, lang):
    churn = ctx.cache.get("file_churn") or {}
    vals = sorted(((v, p) for p, v in churn.items() if v > 0), reverse=True)
    total = sum(v for v, _ in vals)
    if not vals or total <= 0:
        return None
    k = max(1, int(len(vals) * 0.1))
    share = sum(v for v, _ in vals[:k]) / total
    top_v, top_p = vals[0]
    ts = top_v / total
    return {"score": _lin(share, 0.3, 0.8), "value": round(share, 3),
            "explanation": _t(lang,
                              f"En sıcak %10 dosya ({k} dosya) değişikliklerin %{_pct(share)}'ini alıyor; {top_p} tek başına %{_pct(ts)}'i.",
                              f"The hottest 10% of files ({k}) take {_pct(share)}% of all changes; {top_p} alone accounts for {_pct(ts)}%."),
            "advice": _t(lang, "Sıcak dosyaları daha küçük, tek sorumluluklu parçalara bölün.",
                         "Split the hottest files into smaller single-responsibility pieces.")}


def _fix(ctx, lang):
    d = ctx.data.get("defects")
    if not isinstance(d, dict):
        return None
    tot = d.get("types_over_time")
    if not isinstance(tot, list):
        return None
    ratios = []
    for row in sorted((r for r in tot if isinstance(r, dict) and isinstance(r.get("counts"), dict)),
                      key=lambda r: str(r.get("period"))):
        n = sum(v for v in row["counts"].values() if isinstance(v, (int, float)))
        if n > 0:
            ratios.append(row["counts"].get("fix", 0) / n)
    if len(ratios) < 2:
        return None
    recent = ratios[-4:]
    prev = ratios[-8:-4] or ratios[:-len(recent)]
    if not prev:
        return None
    rm, pm = sum(recent) / len(recent), sum(prev) / len(prev)
    delta = rm - pm
    return {"score": _lin(delta, -0.05, 0.15), "value": round(delta, 3),
            "explanation": _t(lang,
                              f"Son çeyreklerde düzeltme oranı %{_pct(rm)}, öncesinde %{_pct(pm)} ({'artış' if delta > 0 else 'düşüş veya sabit'}).",
                              f"Fix ratio is {_pct(rm)}% in recent quarters vs {_pct(pm)}% before ({'rising' if delta > 0 else 'falling or flat'})."),
            "advice": _t(lang, "Hata oranı artıyorsa test kapsamını ve kod incelemesini güçlendirin.",
                         "If the fix ratio is rising, strengthen test coverage and code review.")}


def _coup(ctx, lang):
    cp = ctx.data.get("coupling")
    if not isinstance(cp, list) or not ctx.alive:
        return None
    n = sum(1 for r in cp if r.get("confidence", 0) >= 0.7 and r.get("together", 0) >= 5)
    dens = n / len(ctx.alive)
    return {"score": _lin(dens, 0.05, 0.5), "value": round(dens, 3),
            "explanation": _t(lang,
                              f"{len(ctx.alive)} dosyada {n} güçlü bağlı çift var (yoğunluk {dens:.2f}).",
                              f"{n} strongly coupled file pairs across {len(ctx.alive)} files (density {dens:.2f})."),
            "advice": _t(lang, "Birlikte değişen dosyalar için ortak arayüz çıkarın ya da aynı modülde toplayın.",
                         "Extract a shared interface for files that change together, or colocate them.")}


def _cx(ctx, lang):
    hs = [h for h in (ctx.data.get("hotspots") or [])[:10] if "complexity_mean" in h]
    if not hs:
        return None
    m = sum(h["complexity_mean"] for h in hs) / len(hs)
    return {"score": _lin(m, 1.5, 4.0), "value": round(m, 2),
            "explanation": _t(lang,
                              f"İlk {len(hs)} hotspot'un ortalama girinti düzeyi {m:.2f} ({hs[0]['path']} en sıcak).",
                              f"Top {len(hs)} hotspots average indentation depth {m:.2f} ({hs[0]['path']} is hottest)."),
            "advice": _t(lang, "İç içe blokları erken dönüş ve yardımcı fonksiyonlarla düzleştirin.",
                         "Flatten nested blocks with early returns and helper functions.")}


_BUILDERS = [("bus_factor", _bus), ("abandonment", _aband), ("hotspot_concentration", _hot),
             ("fix_trend", _fix), ("coupling_density", _coup), ("complexity", _cx)]


def run(ctx) -> dict:
    lang = ctx.lang if ctx.lang in LABELS else "tr"
    raw = []
    for cid, fn in _BUILDERS:
        r = fn(ctx, lang)
        if r is not None:
            r["id"] = cid
            raw.append(r)
    wsum = sum(WEIGHTS[r["id"]] for r in raw)
    comps = []
    total = 0.0
    for r in raw:
        w = WEIGHTS[r["id"]] / wsum
        total += r["score"] * w
        comps.append({"id": r["id"], "label": LABELS[lang][r["id"]], "score": int(round(r["score"])),
                      "weight": round(w, 4), "value": r["value"],
                      "explanation": r["explanation"], "advice": r["advice"]})
    score = int(round(total)) if comps else 0
    return {"health": {"score": score, "grade": grade(score), "components": comps}}
