"""OZ-011: yazar kimliği birleştirme ve bot filtresi."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Optional

from .model import Commit

_TR = str.maketrans({"İ": "i", "I": "i", "ı": "i", "Ş": "s", "ş": "s", "Ğ": "g", "ğ": "g",
                     "Ç": "c", "ç": "c", "Ö": "o", "ö": "o", "Ü": "u", "ü": "u"})
_SEP = re.compile(r"[\s.\-_]+")

BOT_NAMES = ("dependabot", "renovate", "github-actions", "greenkeeper", "snyk-bot")


def normalize_name(name: str) -> str:
    """Küçük harf, aksan/Türkçe karakter sadeleştirme, boşluk/nokta/tire kaldırma."""
    s = unicodedata.normalize("NFKD", (name or "").translate(_TR))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    return _SEP.sub("", s)


def is_bot(name: str, email: str = "") -> bool:
    n = (name or "").strip().lower()
    e = (email or "").strip().lower()
    if n.endswith("[bot]") or "[bot]@" in e:
        return True
    base = n.replace(" ", "-")
    if any(base == b or base.startswith(b + "-") or base.startswith(b + "[") for b in BOT_NAMES):
        return True
    if e.endswith("noreply@github.com") and any(b in base for b in BOT_NAMES):
        return True
    return False


class _UF:
    def __init__(self):
        self.p: dict = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def resolve_identities(commits: list[Commit], aliases: Optional[dict] = None,
                       include_bots: bool = False) -> list[Commit]:
    """Botları (isteğe bağlı) eler ve aynı kişinin yazımlarını tek kimliğe indirir.

    Aynı küçük harfli e-posta VEYA aynı normalize isim => aynı kişi. config.aliases
    {"Takma Ad": "Gerçek Ad"} önce uygulanır; kanonik ad = (alias hedefi) yoksa en
    çok commit'li yazım. Kanonik e-posta = grubun en sık e-postası.
    """
    if not include_bots:
        commits = [c for c in commits if not is_bot(c.author, c.email)]
    amap: dict[str, str] = {}
    for k, v in (aliases or {}).items():
        amap[normalize_name(k)] = v
        amap["@" + str(k).strip().lower()] = v
    targets = set((aliases or {}).values())

    def aliased(c: Commit) -> str:
        return amap.get(normalize_name(c.author)) or amap.get("@" + (c.email or "").strip().lower()) \
            or c.author

    uf = _UF()
    names: list[str] = []
    for c in commits:
        nm = aliased(c)
        names.append(nm)
        keys = []
        em = (c.email or "").strip().lower()
        if em:
            keys.append(("e", em))
        nn = normalize_name(nm)
        if nn:
            keys.append(("n", nn))
        keys.append(("c", id(c)))
        for k in keys[1:]:
            uf.union(keys[0], k)
    spell: dict = {}
    mails: dict = {}
    for c, nm in zip(commits, names):
        root = uf.find(("c", id(c)))
        spell.setdefault(root, Counter())[nm] += 1
        mails.setdefault(root, Counter())[(c.email or "").strip().lower()] += 1
    canon: dict = {}
    for root, cnt in spell.items():
        pick = [n for n in cnt if n in targets]
        pool = {n: cnt[n] for n in (pick or cnt)}
        name = max(pool.items(), key=lambda kv: (kv[1], kv[0]))[0]
        email = max(mails[root].items(), key=lambda kv: (kv[1], kv[0]))[0]
        canon[root] = (name, email)
    out = []
    for c in commits:
        name, email = canon[uf.find(("c", id(c)))]
        out.append(Commit(c.sha, name, email, c.timestamp, c.tz_offset_minutes,
                          c.message, c.changes))
    return out
