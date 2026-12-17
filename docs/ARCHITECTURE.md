# Architecture

This page describes how Strata turns a git repository into a report: the data flow, the analyzer pipeline, the data contract between the analysis and the renderers, and how to add a new analyzer. Strata has no runtime dependencies; everything below uses the Python 3.10+ standard library.

## Data flow

```
cli.py                        command parsing, subcommands, exit codes
  └─ config.py                load <repo>/.strata.toml, merge CLI flags
  └─ analysis.analyze()       orchestrator
       ├─ cache.load_commits  commit log from cache, or gitreader.read_log
       ├─ core.normalize_renames   follow renames to current file names
       ├─ filters.PathFilter       --exclude / --include / --path, default excludes
       ├─ identity.resolve_identities  bot filter, .mailmap-style aliases, name merge
       ├─ gitreader.alive_files + count_lines   files and line counts at HEAD
       ├─ core.collect_blame       git blame --line-porcelain (bounded file set)
       ├─ analyzers.Context        the shared input and scratch state
       └─ analyzers.run_pipeline   PIPELINE, in order (see below)
              │
              ▼
       data (dict)  ──►  report.render_html  (single HTML file)
                    ──►  exporters.markdown  (step summaries, --format md)
                    ──►  exporters.csv_export  (one CSV per section)
                    ──►  exporters.badge_svg   (shields-style SVG)
                    ──►  compare.diff_reports + exporters.compare_html / markdown
```

The cache stores the commit list only (`~/.cache/strata/<repo-hash>/log-<variant>-<head>.json`, or `STRATA_CACHE_DIR`). It never writes into the repository. A new `HEAD` reads only the commits after the cached one (`git log OLD..HEAD`). `--max-commits` disables incremental reuse.

`cli.py` owns the commands: `report` (default), `check`, `compare` and `badge`. `check` and `badge` accept `--from REPORT.json` to render from an earlier `--json` output without analysing again. Exit codes are 0 for success, 1 for a failed `check`, 2 for errors and 130 for an interrupt.

## Analyzer pipeline

`strata/analyzers/__init__.py` defines the order:

```python
PIPELINE = [core, modules, timeline, knowledge, defects, complexity, health, story]
```

Every analyzer exposes `run(ctx) -> dict`. The returned keys are merged into `ctx.data`. Analyzers run in order, so a later analyzer can read what an earlier one wrote. If an analyzer raises an exception, `run_pipeline` records a message in `data["warnings"]` and continues, so one failing analyzer never stops the report.

| Analyzer | Module | Adds to data | Reads |
|---|---|---|---|
| core | `analyzers/core.py` | `meta`, `strata`, `weekly`, `layers`, `hotspots`, `coupling`, `ownership`, `fossils`, `pulse` | commits, alive files, blame |
| modules | `modules.py` | `modules` (tree root), `module_coupling` | `ctx.alive`, `ctx.cache` from core |
| timeline | `timeline.py` | `timeline` (quarterly snapshots) | commits |
| knowledge | `knowledge.py` | `knowledge` | `ctx.cache` (owners, first/last dates, file_authors) |
| defects | `defects.py` | `defects` | commits, alive files |
| complexity | `complexity.py` | `complexity`; rewrites `hotspots[].score` and adds `complexity`, `complexity_mean` | file contents at HEAD, `data["hotspots"]`, history for trends |
| health | `health.py` | `health` | `ownership`, `knowledge`, `hotspots`, `defects`, `coupling`, `ctx.cache` |
| story | `story.py` | `story` (list of sentences) | everything above |

`core.shared_stats()` computes the figures that several analyzers need (owners, commit counts per file, churn, authors per file, first and last commit per author). It stores them in `ctx.cache` so that nothing is computed twice. `analysis.analyze()` fills in empty defaults for the v1 keys, so the data contract keeps its shape even when an analyzer fails.

## Data contract

The top-level JSON from `strata report --json` is the public contract. Version 1 keys are kept for backward compatibility; version 2 only adds keys and new fields.

| Key | Shape (summary) |
|---|---|
| `meta` | `repo_name`, `generated_at`, `first_commit`, `last_commit`, `commits`, `authors`, `files_alive`, `lines_alive`, `version` |
| `strata` | eras: `name`, `start`, `end`, `dominant_type`, `commits`, `authors`, `top_dirs`, `intensity` |
| `weekly` | weekly commit counts |
| `layers` | `years`, `series` (line-age layer chart) |
| `hotspots` | `[{path, churn, lines, score, commits, authors, kind, complexity, complexity_mean, score_v1}]` |
| `coupling` | `[{a, b, together, confidence}]` |
| `ownership` | `bus_factor`, `authors`, `files` (path, owner, share) |
| `fossils` | `[{path, oldest_line_date, median_age_days, lines}]` |
| `pulse` | 7 × 24 integer grid |
| `modules` | root node: `path, name, files, lines, churn, commits, authors, owner, owner_share, bus_factor, hotspot_score, age_median_days, children` |
| `module_coupling` | `[{a, b, together, confidence}]` between directories |
| `timeline` | `[{date, files: {path: {lines, churn, owner}}, authors_active, lines_total}]` (`files` is a dict keyed by path) |
| `knowledge` | `authors`, `abandoned`, `abandoned_ratio`, `knowledge_islands`, `knowledge_map` |
| `defects` | `types_over_time`, `files`, `summary`, `fix_ratio_trend` |
| `complexity` | `files` (total, mean, max per file), `trends` (sampled points per hotspot) |
| `health` | `score`, `grade`, `components` (id, label, score, weight, value, explanation, advice) |
| `story` | list of sentences |
| `warnings` | messages from analyzers that failed |

Renderers and `compare` must only read keys that exist. Use `.get()` with a default, as the existing renderers do, so that an older JSON file still works. `check --from` and `badge --from` rely on the same contract.

## Adding an analyzer

1. Create `strata/analyzers/<name>.py` with a module docstring that names the feature (for example `OZ-024 (name): ...`) and a `run(ctx) -> dict` function.
2. Read input from `ctx.commits`, `ctx.alive`, `ctx.blame_map`, `ctx.config`, and from earlier results in `ctx.data` or shared values in `ctx.cache`. Do not change `ctx.commits` or `ctx.alive`.
3. Return a small dict of new top-level keys. Do not reuse an existing key, unless the analyzer is meant to extend it, as `complexity` does for `hotspots`.
4. Insert the module into `PIPELINE` in `strata/analyzers/__init__.py` at the position where its inputs are ready.
5. Add a test file `tests/test_<feature>.py` that builds a small `Context` with fake data, the way the existing `test_oz0xx_*.py` files do. Keep test data synthetic.
6. Document the new keys in this file, in `docs/METRICS.md` if the analyzer defines a metric, in both READMEs if it adds a user-facing option, and in `CHANGELOG.md`.
7. If the analyzer adds a section to the HTML report, add its template under `strata/templates/` and keep the report free of external URLs.

## Module map

| Path | Responsibility |
|---|---|
| `cli.py` | Argument parsing, subcommands, exit codes |
| `analysis.py` | `analyze()` orchestrator, keeps the v1 signature |
| `analyzers/` | Pipeline and analyzers (see above) |
| `gitreader.py` | Calls `git log --numstat`, `git blame --line-porcelain`, `git show` |
| `cache.py` | Commit-log cache |
| `config.py` | `.strata.toml` parsing (uses `tomllib` on Python 3.11+, a small fallback on 3.10) and CLI merge |
| `filters.py` | Default and user path filters |
| `identity.py` | Bot filter and author merge |
| `filekind.py` | Labels files as code, test, docs, config or other |
| `model.py` | `Commit` and `FileChange` dataclasses |
| `compare.py` | Delta between two data dicts |
| `report.py` | HTML renderer, which fills `templates/report.html` with inline CSS and JavaScript |
| `exporters/` | Markdown, CSV, SVG badge and comparison HTML |
| `templates/` | HTML, CSS and JavaScript for the single-file report |

## Design rules

- Standard library only at run time. Tests may use `pytest`.
- No network access, and no external URLs in generated output.
- One self-contained HTML report.
- Analyzers never crash the report; they report to `warnings`.
- Every change comes with a test.
