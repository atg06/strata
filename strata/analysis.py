"""OZ-002/OZ-010: analiz orkestratörü.

`analyze()` imzası geri uyumludur; asıl hesaplar `strata.analyzers` altındadır ve
v1'in tüm adları buradan yeniden dışa aktarılır.
"""
from __future__ import annotations

import os
import time
from typing import Optional

from .analyzers import PIPELINE, Context, run_pipeline
from .analyzers.core import (BLAME_LIMIT, DAYS, EPOCH, MAX_ERAS, SILENCE_WEEKS,  # noqa: F401
                             _added_by_year, _dense_weeks, _iso_ts, _local_date,
                             _local_dt, _monday, _series_point, _snapshot_counts,
                             _split_density, _split_silence, collect_blame,
                             compute_coupling, compute_fossils, compute_hotspots,
                             compute_layers, compute_ownership, compute_pulse,
                             compute_strata, compute_weekly, count_lines,
                             normalize_renames, select_blame_files)
from .analyzers.story import _pl, build_story  # noqa: F401
from .cache import load_commits
from .config import Config
from .filters import PathFilter
from .gitreader import alive_files
from .identity import resolve_identities


def analyze(repo: str, since: Optional[str] = None, max_commits: Optional[int] = None,
            blame: bool = True, lang: str = "en", now: Optional[int] = None,
            config: Optional[Config] = None) -> dict:
    config = config or Config()
    now = int(time.time()) if now is None else int(now)
    repo = str(repo)
    flt = PathFilter.from_config(config)
    raw, log_status = load_commits(repo, since, max_commits, config.path or None,
                                   use_cache=config.cache)
    commits = normalize_renames(raw)
    commits = flt.filter_commits(commits)
    commits = resolve_identities(commits, config.aliases, config.include_bots)
    alive_all = alive_files(repo) if raw or os.path.isdir(repo) else []
    alive: dict[str, int] = {}
    for p in alive_all:
        if not flt.keep(p):
            continue
        n = count_lines(repo, p)
        if n > 0:
            alive[p] = n
    blame_map = collect_blame(repo, alive, commits) if (blame and commits) else {}
    ctx = Context(repo=repo, commits=commits, alive=alive, blame_map=blame_map,
                  now=now, lang=lang, config=config, blame=blame)
    ctx.cache["log_status"] = log_status
    data = run_pipeline(ctx)
    for k in ("meta", "strata", "weekly", "layers", "hotspots", "coupling", "ownership",
              "fossils", "pulse", "story"):  # çökmüş analizörde bile v1 şeması korunur
        data.setdefault(k, {"bus_factor": 0, "authors": [], "files": []} if k == "ownership"
                        else {"years": [], "series": []} if k == "layers"
                        else {} if k == "meta" else [])
    return data
