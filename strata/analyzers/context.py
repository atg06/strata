"""OZ-010: analizörlerin paylaştığı bağlam."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from ..model import Commit


@dataclass
class Context:
    """Bir analiz çalışmasının girdileri ve ara durumu.

    repo       depo yolu
    commits    filtrelenmiş, alias birleşmiş, rename-normalize commit'ler (eskiden yeniye)
    alive      {path: satır} yaşayan (filtrelenmiş) dosyalar
    blame_map  {path: [author-time]} (blame kapalıysa {})
    now        epoch saniye
    lang       "tr" | "en"
    config     strata.config.Config
    cache      analizörler arası ara sonuç paylaşımı (bkz. core.shared_stats)
    data       o ana kadar üretilmiş çıktı (analizör sonuçları birleştirilir)
    """
    repo: str
    commits: list[Commit]
    alive: dict[str, int]
    blame_map: dict[str, list[int]]
    now: int
    lang: str
    config: Any
    cache: dict = field(default_factory=dict)
    data: dict = field(default_factory=dict)
    blame: bool = True
