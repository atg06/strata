# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-12-17

### Added
- Subcommands: `report` (default; `strata REPO` still works), `check` (CI gate with `--fail-under`, `--min-bus-factor`, `--max-abandoned-ratio`, `--format json`, `--from`), `compare` (delta between two JSON reports as HTML or Markdown), and `badge` (shields-style SVG for `health`, `bus-factor` or `abandoned`).
- Health score (0-100, grades A-F) with six weighted components, each with an explanation and advice in English or Turkish.
- Module tree with directory drill-down and module-to-module coupling.
- Time machine with quarterly snapshots, a slider and playback.
- Knowledge loss: departed authors, abandoned-code ratio, knowledge islands and an author-by-module map.
- Defect density: commit-type classification over time, fix ratio trend and a per-file risk table.
- Indentation complexity (language-independent) that feeds the hotspot score, with per-file trend lines.
- Report UI: command palette (Ctrl/Cmd+K), file detail drawer with sparklines, deep links in the URL hash and a print layout.
- Story section with era names, a health summary and about 8 to 12 sentences.
- Identity handling: `.mailmap`, `[aliases]` in `.strata.toml`, and bot filtering (`--include-bots` to keep bot commits).
- File filters: default excludes for lock, vendored, minified and generated files, plus `--exclude`, `--include` and `--path` for monorepos.
- Configuration file `.strata.toml` with `exclude`, `include`, `path`, `lang`, `include_bots`, `cache`, `use_default_excludes`, `aliases` and `thresholds`.
- Commit-log cache under `~/.cache/strata` (or `STRATA_CACHE_DIR`) that reads only new commits when `HEAD` moves; `--no-cache` disables it.
- Exports: `--format html|json|md`, `--json`, `--markdown` (writes to `$GITHUB_STEP_SUMMARY` when set), and `--csv DIR` with one CSV file per section.
- GitHub composite action (`action.yml`) with step summary, optional health gate and report artifact, plus an example workflow in `.github/workflows/strata-demo.yml`.
- Documentation: `docs/METRICS.md` (formulas, thresholds, limitations and sources), `docs/ARCHITECTURE.md` (data flow, analyzer pipeline, data contract and how to add an analyzer), and a rewritten English and Turkish README.
- CI smoke test that runs `strata` on the repository's own history.

### Changed
- The analysis is split into an analyzer pipeline under `strata/analyzers/`. `strata.analysis.analyze()` keeps its signature and gains a `config` parameter.
- The hotspot `score` now combines churn and indentation complexity. The version 1 value is kept in `score_v1`.
- Configuration lists from the command line (`--exclude`, `--include`) replace the lists in `.strata.toml` instead of adding to them.
- A failing analyzer no longer stops the report; its error is listed in `warnings`.
- Version 1 JSON fields are unchanged; version 2 only adds fields.

## [1.0.0] - 2026-12-17

### Added
- Git history reader based on `git log --numstat` and `git blame --line-porcelain`, with rename resolution, binary-file skipping and merge-commit skipping.
- Analyses: eras (Strata), hotspots (Erosion), coupling (Fault lines), ownership and bus factor (Bedrock), line-age fossils, and a weekday-by-hour heatmap (Pulse).
- Single-file HTML report with inline CSS, JavaScript and SVG, light and dark themes, and an automatically generated story section.
- Command-line interface with `-o/--output`, `--json`, `--since`, `--max-commits`, `--no-blame`, `--lang`, `--open` and `--quiet`; also runnable as `python -m strata`.
- Test suite run on Ubuntu, Windows and macOS with Python 3.10 to 3.13.
- Apache-2.0 license.
