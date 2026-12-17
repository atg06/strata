# Strata: read your code's history like rock layers

Strata turns a git repository's history into one offline HTML report with a health grade, risk hotspots, hidden coupling, knowledge concentration, and a time machine that replays how the codebase grew.

Interactive sample: [docs/demo-click.html](docs/demo-click.html). Static sample report: [docs/ornek-rapor.html](docs/ornek-rapor.html).

## Highlights

- **Health score (A–F):** a 0–100 score built from six weighted components, each with an explanation and advice. Details in [docs/METRICS.md](docs/METRICS.md).
- **Time machine:** quarterly snapshots with a slider and a play button that animates the treemap through time.
- **Module drill-down:** a directory treemap with breadcrumb navigation and module-to-module coupling.
- **Knowledge loss:** departed authors, the share of code they still own ("abandoned" code), and single-owner knowledge islands.
- **Defect density:** commit types over time (fix, feature, refactor, and so on) and a risk table of fix-heavy files.
- **Indentation complexity:** language-agnostic complexity from indentation depth. Version 2 multiplies it with churn to rank hotspots, with a trend per file.
- **Command palette and file drawer:** Ctrl/Cmd+K searches files, authors and modules; a side drawer shows a file's sparkline, owners, coupled files, fix ratio and age.
- **Eras (Strata), Erosion (hotspots), Fault lines (coupling), Bedrock (bus factor), Fossils (line ages), Pulse (weekday-by-hour heatmap) and Story** (a generated narrative).
- **CI gate:** `strata check` exits with 1 when a threshold is not met. A composite GitHub Action writes a step summary and uploads the report.
- **Compare:** the delta between two JSON reports, as a standalone HTML page or Markdown.
- **Badge:** a shields-style SVG for health, bus factor or abandoned code, with no external requests.
- **Exports:** HTML, JSON, Markdown, and one CSV file per section.
- **Cache:** the commit log is cached per repository and only new commits are read when HEAD moves.
- **Identity handling:** `.mailmap`, configured aliases, and bot filtering (dependabot, renovate, and others).

## Quick start

Requires Python 3.10 or newer and `git` on your `PATH`. Strata has no runtime dependencies.

```bash
git clone <this-repository-url> strata
cd strata
pipx install .          # or: pip install .

cd /path/to/your/repo
strata . -o strata-report.html --open
strata check . --fail-under 70
```

`strata check` prints `RESULT: PASS` or `RESULT: FAIL` and exits with 1 when the health score is below 70.

## Commands

`strata REPO` is the same as `strata report REPO`, so existing scripts keep working.

| Command | Purpose |
|---|---|
| `report` | Analyse a repository and write the HTML report, JSON, Markdown and CSV (default) |
| `check` | CI gate: exit 1 when thresholds are not met |
| `compare` | Delta between two `--json` outputs |
| `badge` | Write a shields-style SVG badge |

The option lists below are the output of `strata <command> --help`.

<details>
<summary><code>strata --help</code></summary>

```text
usage: strata [-h] [--version] {report,check,compare,badge} ...

Strata: read git history like rock layers.

positional arguments:
  {report,check,compare,badge}
    report              analyse a repo and write reports (default)
    check               CI gate: exit 1 when thresholds are not met
    compare             delta between two --json outputs
    badge               write a shields-style SVG badge

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
```

</details>

### report

<details>
<summary><code>strata report --help</code></summary>

```text
usage: strata report [-h] [--since YYYY-MM-DD] [--max-commits N] [--no-blame]
                     [--lang {tr,en}] [--exclude GLOB] [--include GLOB]
                     [--path SUBDIR] [--include-bots] [--no-cache]
                     [--config PATH] [--quiet] [-o OUTPUT]
                     [--format {html,json,md}] [--json PATH]
                     [--markdown OUT.md] [--csv DIR] [--open] [--version]
                     [repo]

positional arguments:
  repo                  path to a git repository (default: .)

options:
  -h, --help            show this help message and exit
  --since YYYY-MM-DD    only analyse commits on or after this date
  --max-commits N       analyse at most N commits
  --no-blame            skip line-age analysis (faster)
  --lang {tr,en}        language (default: en, or .strata.toml)
  --exclude GLOB        exclude files matching GLOB (repeatable; adds to
                        built-in lock/vendored/minified defaults)
  --include GLOB        only analyse files matching GLOB (repeatable;
                        overrides built-in excludes)
  --path SUBDIR         restrict analysis to a sub-directory (monorepo scope)
  --include-bots        keep bot commits (dependabot, renovate, ...)
  --no-cache            do not read/write the commit-log cache
  --config PATH         config file (default: <repo>/.strata.toml)
  --quiet               suppress progress output
  -o, --output OUTPUT   HTML report path (default: strata-report.html when
                        --format html)
  --format {html,json,md}
                        primary output: html -> -o file; json/md -> stdout
                        unless --json/--markdown given
  --json PATH           also write raw analysis data as JSON ('-' = stdout)
  --markdown OUT.md     also write a GitHub-flavoured markdown summary ('-' =
                        stdout, or $GITHUB_STEP_SUMMARY if set)
  --csv DIR             also write one CSV per section into DIR
  --open                open the report in the default browser
  --version             show program's version number and exit
```

</details>

Exit codes: `0` on success, `2` on errors (git missing, not a repository, no commits), `130` when interrupted.

Examples:

```bash
strata . -o report.html --since 2024-01-01 --lang en --open
strata ~/src/big-project --max-commits 5000 --no-blame --json data.json
strata . --format md > summary.md
strata . --csv ./csv --json data.json -o report.html
```

### check

<details>
<summary><code>strata check --help</code></summary>

```text
usage: strata check [-h] [--since YYYY-MM-DD] [--max-commits N] [--no-blame]
                    [--lang {tr,en}] [--exclude GLOB] [--include GLOB]
                    [--path SUBDIR] [--include-bots] [--no-cache]
                    [--config PATH] [--quiet] [--from REPORT.json]
                    [--fail-under N] [--min-bus-factor N]
                    [--max-abandoned-ratio F] [--format {text,json}]
                    [repo]

positional arguments:
  repo                  path to a git repository (default: .)

options:
  -h, --help            show this help message and exit
  --since YYYY-MM-DD    only analyse commits on or after this date
  --max-commits N       analyse at most N commits
  --no-blame            skip line-age analysis (faster)
  --lang {tr,en}        language (default: en, or .strata.toml)
  --exclude GLOB        exclude files matching GLOB (repeatable; adds to
                        built-in lock/vendored/minified defaults)
  --include GLOB        only analyse files matching GLOB (repeatable;
                        overrides built-in excludes)
  --path SUBDIR         restrict analysis to a sub-directory (monorepo scope)
  --include-bots        keep bot commits (dependabot, renovate, ...)
  --no-cache            do not read/write the commit-log cache
  --config PATH         config file (default: <repo>/.strata.toml)
  --quiet               suppress progress output
  --from REPORT.json    use an existing --json output instead of analysing
  --fail-under N        minimum health score (0-100)
  --min-bus-factor N    minimum bus factor
  --max-abandoned-ratio F
                        maximum abandoned-code ratio (0-1)
  --format {text,json}
```

</details>

Thresholds come from the command line or from the `[thresholds]` table of `.strata.toml`; a flag overrides the file. With no thresholds configured, `check` passes and says so. `--format json` prints `passed`, `health`, `checks` and `failures`. To gate on an existing report without analysing again, use `strata check --from data.json --fail-under 70`.

### compare

<details>
<summary><code>strata compare --help</code></summary>

```text
usage: strata compare [-h] [-o diff.html] [--markdown OUT.md] [--lang {tr,en}]
                      A.json B.json

positional arguments:
  A.json
  B.json

options:
  -h, --help            show this help message and exit
  -o, --output diff.html
                        write a standalone HTML page
  --markdown OUT.md     write markdown ('-' = stdout)
  --lang {tr,en}
```

</details>

```bash
strata . --format json --quiet > before.json
strata . --format json --quiet > after.json
strata compare before.json after.json -o diff.html
strata compare before.json after.json --markdown -
```

`compare` without `-o` or `--markdown` writes Markdown to stdout.

### badge

<details>
<summary><code>strata badge --help</code></summary>

```text
usage: strata badge [-h] [--since YYYY-MM-DD] [--max-commits N] [--no-blame]
                    [--lang {tr,en}] [--exclude GLOB] [--include GLOB]
                    [--path SUBDIR] [--include-bots] [--no-cache]
                    [--config PATH] [--quiet] [--from REPORT.json] [-o OUTPUT]
                    [--metric {health,bus-factor,abandoned}]
                    [repo]

positional arguments:
  repo                  path to a git repository (default: .)

options:
  -h, --help            show this help message and exit
  --since YYYY-MM-DD    only analyse commits on or after this date
  --max-commits N       analyse at most N commits
  --no-blame            skip line-age analysis (faster)
  --lang {tr,en}        language (default: en, or .strata.toml)
  --exclude GLOB        exclude files matching GLOB (repeatable; adds to
                        built-in lock/vendored/minified defaults)
  --include GLOB        only analyse files matching GLOB (repeatable;
                        overrides built-in excludes)
  --path SUBDIR         restrict analysis to a sub-directory (monorepo scope)
  --include-bots        keep bot commits (dependabot, renovate, ...)
  --no-cache            do not read/write the commit-log cache
  --config PATH         config file (default: <repo>/.strata.toml)
  --quiet               suppress progress output
  --from REPORT.json    use an existing --json output
  -o, --output OUTPUT   SVG path ('-' = stdout)
  --metric {health,bus-factor,abandoned}
```

</details>

```bash
strata badge . -o health.svg
strata badge . --metric bus-factor -o bus.svg
```

Metrics: `health` shows the score and grade, `bus-factor` shows the bus factor, and `abandoned` shows the abandoned-code percentage.

## Configuration: `.strata.toml`

Strata reads `<repo>/.strata.toml` unless `--config PATH` is given. Command-line lists (`--exclude`, `--include`) replace the list from the file instead of adding to it.

```toml
# Files and folders to analyse
exclude = ["docs/**", "*.snap", "generated/**"]
include = []                 # when not empty, only these globs are analysed
path = ""                    # monorepo: analyse one sub-directory, e.g. "services/api"

lang = "en"                  # "en" or "tr"
include_bots = false         # keep dependabot, renovate and similar commits
cache = true                 # read/write the commit-log cache
use_default_excludes = true  # built-in lock, vendored and minified file patterns

[aliases]
# Map a second name or e-mail to the canonical author name
"jdoe" = "Jane Doe"
"jane@oldmail.example" = "Jane Doe"

[thresholds]
fail_under = 70              # minimum health score for `strata check`
min_bus_factor = 2
max_abandoned_ratio = 0.25   # 0 to 1
inactive_days = 180          # days without commits before an author counts as departed
```

- `include` is a whitelist that overrides the built-in default excludes, but not your own `exclude` patterns.
- `path` restricts analysis to a sub-directory and is equivalent to `--path`.
- `.mailmap` is applied automatically by git. `aliases` is applied on top of it.

## Continuous integration

Use `fetch-depth: 0` in `actions/checkout`. A shallow clone contains too little history, so the time machine, fault lines and fossils would be wrong.

### GitHub Action

The repository root contains a composite action (`action.yml`).

| Input | Default | Description |
|---|---|---|
| `path` | `.` | Repository path to analyse |
| `lang` | `en` | Report language: `en` or `tr` |
| `fail-under` | empty | When set, `strata check` fails the job if the health score is below this value |
| `output` | `strata-report.html` | HTML report path |

```yaml
name: Strata
on: [push, pull_request]

jobs:
  strata:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: atg06/strata@v2
        with:
          fail-under: "70"
```

The action installs Strata with `pip`, writes the Markdown summary to `$GITHUB_STEP_SUMMARY`, runs the gate when `fail-under` is set, and uploads the HTML report as the artifact `strata-report`. The upload runs even when the gate fails. A working example that uses the action in this repository is in [.github/workflows/strata-demo.yml](.github/workflows/strata-demo.yml).

### Plain workflow without the action

```yaml
name: Strata
on: [push, pull_request]

jobs:
  strata:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python -m pip install "git+https://github.com/atg06/strata.git"
      - run: strata . --quiet -o strata-report.html --markdown -
      - run: strata check . --fail-under 70 --min-bus-factor 2 --quiet
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: strata-report
          path: strata-report.html
```

## Privacy

- Strata makes no network requests. It reads the repository with local `git` commands and computes everything in memory.
- The HTML report contains no external URLs, no remote scripts and no tracking.
- The commit-log cache lives outside the repository, in `~/.cache/strata/<repo-hash>/` (the `.cache/strata` folder in your home directory on every platform). Set `STRATA_CACHE_DIR` to choose another folder, or pass `--no-cache` to skip it. The cache holds commit metadata (author names and e-mails, commit messages), so treat it like the repository itself.

## Metrics at a glance

| Metric | Question it answers |
|---|---|
| Health (A–F) | How healthy is the codebase overall? Six weighted components |
| Eras (Strata) | Which periods of activity and which kinds of work shaped the project? |
| Erosion (hotspots) | Which files change most and are most complex? Bugs tend to cluster there |
| Fault lines (coupling) | Which files keep changing together, with no visible link in the code? |
| Bedrock (bus factor) | How many people hold more than half of the surviving files? |
| Fossils | How old are the surviving lines, and which files still carry the oldest ones? |
| Pulse | When does the team commit (weekday by hour)? |
| Knowledge loss | How much living code belongs to departed authors? |
| Defect density | Which files attract fix commits, and how is the mix of commit types changing? |

Formulas, thresholds, limitations and sources are in [docs/METRICS.md](docs/METRICS.md). The internal design is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Roadmap

- Language-aware coupling: group files by import graph, not only by shared commits
- Per-author drill-down pages inside the report
- Pull request comments from the GitHub Action
- Publishing to PyPI so `pip install strata-git` works without a Git URL

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md) first.

Run the tests locally:

```bash
pip install -e . pytest
pytest -q
```

## Documentation

- Turkish translation: [docs/README.tr.md](docs/README.tr.md)
- Metrics: [docs/METRICS.md](docs/METRICS.md)
- Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Changelog: [CHANGELOG.md](CHANGELOG.md)

## License

Strata is released under the [Apache License 2.0](LICENSE).
