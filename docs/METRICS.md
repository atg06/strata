# Metrics

This page defines every metric in Strata: what it measures, the formula the code uses, the thresholds, the known limitations, and where the idea comes from. The formulas below match the analyzers in `strata/analyzers/`. If a number in a report disagrees with this page, the code is the reference and this page should be fixed.

Strata counts only files that still exist at `HEAD` ("alive" files) unless a metric says otherwise. Merge commits are skipped. Bot commits are dropped unless `--include-bots` is given. Files matched by the default excludes (lock files, `vendor/`, `node_modules/`, `dist/`, minified and generated files) are ignored unless `--include` overrides them.

## Health score

<a id="health-score"></a>

The health score combines six components into one value from 0 to 100 and a letter grade. Components that cannot be computed (for example, complexity when no hotspot has a readable text file) are left out, and the remaining weights are scaled up so they still sum to 1.

| Component | Weight | Measured value | Score rule (linear between the two bounds, clamped to 0–100) |
|---|---:|---|---|
| Bus factor | 0.25 | Bus factor (see Bedrock) | Lookup: 0 → 0, 1 → 15, 2 → 45, 3 → 70, 4 → 85, 5 or more → 100. The score is capped at the number of authors. |
| Abandonment | 0.20 | Abandoned-code ratio (see Knowledge loss) | 0 → 100, 1 → 0 |
| Hotspot concentration | 0.15 | Share of all churn taken by the hottest 10% of files | 30% → 100, 80% → 0 |
| Fix trend | 0.15 | Fix ratio of the last 4 quarters minus the 4 before them | −0.05 → 100, +0.15 → 0 |
| Coupling density | 0.10 | Strong pairs (confidence ≥ 0.7 and together ≥ 5) divided by alive files | 0.05 → 100, 0.50 → 0 |
| Complexity | 0.15 | Mean indentation level of the top 10 hotspots (see Indentation complexity) | 1.5 → 100, 4.0 → 0 |

```
score = round( Σ score_i × w_i ),   w_i = weight_i / Σ weight_j over the components present
```

Grades:

| Grade | Score |
|---|---|
| A | 85 to 100 |
| B | 70 to 84 |
| C | 55 to 69 |
| D | 40 to 54 |
| F | below 40 |

Every component carries an explanation and a piece of advice in English or Turkish, which the report shows next to the score.

**Limitations.** The weights and bounds are editorial choices, not statistical results. They reward small, widely shared teams less than the absolute numbers suggest, and they cannot judge whether the code works. Use the score to start a conversation about a repository, not as a quality certificate. `strata check --fail-under` gates on this score.

**Inspiration.** The component set follows the hotspot, coupling and knowledge-loss ideas in Tornhill's *Your Code as a Crime Scene*. The bus-factor lookup is a simplified version of the truck-factor work by Avelino et al.

## Eras (Strata)

Weekly commit counts form a series. Strata splits it into eras where there is a silence of at least 8 weeks (`SILENCE_WEEKS`) or where the activity density changes by a factor of 2.5 or more within a 13-week window. At most 8 eras are shown. Each era is named after its dominant commit type. An era also gets a content name when at least 5 classified commits show a share at or above these thresholds: fix 40%, refactor 25%, test 30%, docs 30%. Test and docs folders at the top of the era get a bonus of 0.15 on their share. The first era is always the founding era.

**Limitations.** Era boundaries depend on the thresholds above. A quiet team and a team on holiday look the same. Commit messages drive the names, so teams that write vague messages get vague names.

**Inspiration.** Tornhill's layered history view and the code-maat style of analysis of commit activity over time.

## Erosion (hotspots)

For every alive file:

- `churn` = total lines added plus deleted over the file's history.
- `lines` = lines the file has today.
- `complexity` = indentation complexity of the file today (see below), and `complexity_mean` is the mean level per line.

Version 1 score (`score_v1`):

```
score_v1 = 100 × (churn × lines) / max(churn × lines)
```

Version 2 score (`score`, the one shown in the report):

```
score = 100 × (churn / max churn) × (complexity / max complexity)
```

Both maxima are taken over the hotspot list, which holds the top 100 files by score. Files with no readable text (binary files) get complexity 0 and drop to the bottom. The complexity component is only computed for up to 1,500 files with at most 20,000 lines each. Larger files are not measured.

**Limitations.** Churn counts line changes, not commits, so one large reformat makes a file look hot. Complexity is a total, so long files score higher even when each line is simple. Use the hotspot list as a reading list, not a verdict.

**Inspiration.** Tornhill, *Your Code as a Crime Scene*: hotspots are files with high churn that are also complex.

## Fault lines (change coupling)

For each pair of alive files `(a, b)`:

- `together` = number of commits that changed both files.
- `confidence = together / min(changes(a), changes(b))`, where `changes(x)` is the number of commits that touched file `x`.

Only pairs with `together ≥ 3` are reported, and at most 60 pairs are kept, ordered by `together` and then by confidence. Commits that touch more than 30 files are skipped, because they are usually bulk changes. A confidence near 1.0 means one file almost never changes without the other.

**Limitations.** Co-change shows that files change together, not that they depend on each other. Large cross-cutting changes (renames, formatting, dependency bumps) create false pairs. Module coupling (`module_coupling`) uses the same formula over directories two levels deep.

**Inspiration.** code-maat's logical (change) coupling, from Tornhill's work on hidden dependencies.

## Bedrock (bus factor)

- The owner of a file is the author who added the most lines to it over its history. Only alive files with added lines are counted, and the owner's share is that author's added lines divided by all added lines in the file.
- Authors are sorted by the number of files they own, most first. The bus factor is the number of authors needed until more than 50% of the owned files are covered.

A bus factor of 1 means one person owns more than half of the surviving files. The same rule is applied per directory in the module tree (`bus_factor`).

**Limitations.** The rule uses added lines, not the current `git blame`. A person who rewrote a file last year still owns it in this model. Small repositories have a low bus factor by construction.

**Inspiration.** Avelino, Valente, Hora et al., "A Novel Approach for Estimating Truck Factors" (ICPC 2016), which uses file authorship to estimate the truck factor.

## Fossils

For each alive file, Strata records the date of the oldest line that still survives today and the median age of its surviving lines, based on `git blame --line-porcelain`. Blame runs only on a bounded set of files (`BLAME_LIMIT`, 400 by default). The yearly layer chart is built from these ages. With `--no-blame`, ages are estimated from the commit history instead, which is faster and less exact.

**Limitations.** Blame reports the last commit that touched a line, so a moved line looks young. Fossils show how long code has survived, not how good it is.

**Inspiration.** The "geological layers" idea of the project itself, and git blame as used in Tornhill's analyses.

## Pulse

Commits are counted into a 7 × 24 grid by weekday and hour, using the author's local commit time (from the commit's time-zone offset). The heatmap shows when the team works. It does not measure productivity.

## Knowledge loss

- **Departed author.** An author is departed when both are true: their last commit is at least `inactive_days` days old (180 by default, set in `[thresholds]`), and their last commit is at least 90 days older than the repository's last commit. The second condition stops a dead or archived repository from marking everyone as departed.
- **Abandoned code.** An alive file is abandoned when its owner has departed. `abandoned_ratio` = lines in abandoned files ÷ lines in all files that have an owner.
- **Knowledge islands.** A module (directory two levels deep) is an island when it has at least 3 alive files and one author accounts for at least 80% of the commits to those files.
- **Author map.** Each author's share of each module is listed, so the report can show who knows which area.

**Limitations.** Departure is inferred from commit activity. Someone on leave, or someone who works in another repository, can look departed. Aliases matter: an unmerged identity makes a person look departed. Check `.mailmap` and `[aliases]`.

**Inspiration.** Tornhill's knowledge-loss analysis, and the truck-factor literature cited above.

## Defect density

Each commit is classified by its subject line:

1. Conventional Commit prefix (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `build`, `ci`, `perf`, `style`, `revert`), as defined by the Conventional Commits specification. `revert` counts as `fix`, and `build` and `ci` count as `chore`.
2. Otherwise, the first line is matched against English and Turkish keywords with word boundaries (for example "fix", "bug", "hata", "düzelt" for `fix`).
3. Otherwise the type is `other`.

For each alive file with at least 3 commits:

```
fix_ratio = fix_commits / commits
risk      = 100 × (fix_ratio × ln(1 + commits)) / max(risk)
```

The report also shows the type mix per quarter and the fix ratio trend. The fix-trend component of the health score uses that trend.

**Limitations.** Classification depends on how the team writes messages. Squash merges hide the original messages. A file with a single large fix is not the same as a file with many small ones; the ratio does not show severity.

**Inspiration.** Conventional Commits (conventionalcommits.org), used as the primary rule, and code-maat's use of commit messages to find defect-prone areas.

## Indentation complexity

A language-independent proxy for control-flow depth, after Tornhill.

1. Read the file as text. Binary files (containing a NUL byte) are skipped.
2. For each non-blank line, measure the leading whitespace in columns (tabs advance to the next multiple of 4).
3. Find the indentation unit: the smallest step between two indentation levels that at least 3% of the lines support. If no step qualifies, the unit is 4 columns.
4. Level = leading columns ÷ unit.

```
total = Σ level over non-blank lines
mean  = total ÷ non-blank lines
max   = largest level
```

The report uses `total` for hotspot complexity and `mean` for the health score and trend lines. Trends are sampled at up to 12 points per file for the 15 top hotspots, within a budget of 180 `git show` calls.

**Limitations.** This is a proxy: it counts depth, not branches. Data files (JSON, YAML, lock-like content) can look complex. Languages with significant indentation or long continuation lines are measured less accurately. Use it to compare files of the same language, not across languages.

**Inspiration.** Tornhill, *Your Code as a Crime Scene*, which uses indentation as a cheap, language-neutral complexity measure.

## Timeline

Quarterly snapshots (at most 60 quarters) of the top 200 files by size, each with its lines, churn and owner, plus the number of active authors and total lines. The time machine in the report replays these snapshots. The snapshots are a sample, not a full history.

## References

- Adam Tornhill, *Your Code as a Crime Scene* (Pragmatic Bookshelf, 2015).
- Adam Tornhill, code-maat: https://github.com/adamtornhill/code-maat
- Guilherme Avelino, Marco Tulio Valente, Andre Hora et al., "A Novel Approach for Estimating Truck Factors", ICPC 2016.
- Conventional Commits 1.0.0: https://www.conventionalcommits.org/en/v1.0.0/
