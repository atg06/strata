"""OZ-004: Komut satırı arayüzü."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence

from . import __version__
from .analysis import analyze
from .config import ConfigError, load_config, merge_cli
from .gitreader import GitError, is_git_repo
from .compare import diff_reports
from .exporters.badge_svg import METRICS, render_badge
from .exporters.compare_html import render_compare_html
from .exporters.csv_export import write_csvs
from .exporters.markdown import render_compare_markdown, render_markdown
from .report import render_html


def _since(value: str) -> str:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid date '{value}' (expected: YYYY-MM-DD)")
    return value


def _positive(value: str) -> int:
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid number '{value}'")
    if n <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return n


SUBCOMMANDS = ("report", "check", "compare", "badge")
DEFAULT_HTML = "strata-report.html"


def _add_analysis_args(p: argparse.ArgumentParser, repo: bool = True) -> None:
    if repo:
        p.add_argument("repo", nargs="?", default=".", help="path to a git repository (default: .)")
    p.add_argument("--since", type=_since, metavar="YYYY-MM-DD",
                   help="only analyse commits on or after this date")
    p.add_argument("--max-commits", type=_positive, metavar="N", help="analyse at most N commits")
    p.add_argument("--no-blame", action="store_true", help="skip line-age analysis (faster)")
    p.add_argument("--lang", choices=["tr", "en"], default=None,
                   help="language (default: en, or .strata.toml)")
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                   help="exclude files matching GLOB (repeatable; adds to built-in lock/vendored/minified defaults)")
    p.add_argument("--include", action="append", default=[], metavar="GLOB",
                   help="only analyse files matching GLOB (repeatable; overrides built-in excludes)")
    p.add_argument("--path", metavar="SUBDIR", help="restrict analysis to a sub-directory (monorepo scope)")
    p.add_argument("--include-bots", action="store_true", help="keep bot commits (dependabot, renovate, ...)")
    p.add_argument("--no-cache", action="store_true", help="do not read/write the commit-log cache")
    p.add_argument("--config", metavar="PATH", help="config file (default: <repo>/.strata.toml)")
    p.add_argument("--quiet", action="store_true", help="suppress progress output")


def build_parser() -> argparse.ArgumentParser:
    """`strata report` ayrıştırıcısı (geri uyumlu: `strata REPO` = `strata report REPO`)."""
    p = argparse.ArgumentParser(
        prog="strata",
        description="Read a git repository's history like rock layers and write a single offline HTML report. "
                    "Subcommands: report (default), check, compare, badge.")
    _add_analysis_args(p)
    p.add_argument("-o", "--output", default=None,
                   help=f"HTML report path (default: {DEFAULT_HTML} when --format html)")
    p.add_argument("--format", choices=["html", "json", "md"], default="html",
                   help="primary output: html -> -o file; json/md -> stdout unless --json/--markdown given")
    p.add_argument("--json", metavar="PATH", help="also write raw analysis data as JSON ('-' = stdout)")
    p.add_argument("--markdown", metavar="OUT.md",
                   help="also write a GitHub-flavoured markdown summary ('-' = stdout, or $GITHUB_STEP_SUMMARY if set)")
    p.add_argument("--csv", metavar="DIR", help="also write one CSV per section into DIR")
    p.add_argument("--open", action="store_true", help="open the report in the default browser")
    p.add_argument("--version", action="version", version=f"strata {__version__}")
    return p


def build_main_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="strata", description="Strata: read git history like rock layers.")
    p.add_argument("--version", action="version", version=f"strata {__version__}")
    sub = p.add_subparsers(dest="cmd")
    rp = build_parser()
    sub.add_parser("report", parents=[rp], add_help=False, conflict_handler="resolve",
                   help="analyse a repo and write reports (default)")
    c = sub.add_parser("check", help="CI gate: exit 1 when thresholds are not met")
    _add_analysis_args(c)
    c.add_argument("--from", dest="from_json", metavar="REPORT.json", help="use an existing --json output instead of analysing")
    c.add_argument("--fail-under", type=float, metavar="N", help="minimum health score (0-100)")
    c.add_argument("--min-bus-factor", type=int, metavar="N", help="minimum bus factor")
    c.add_argument("--max-abandoned-ratio", type=float, metavar="F", help="maximum abandoned-code ratio (0-1)")
    c.add_argument("--format", choices=["text", "json"], default="text")
    cp = sub.add_parser("compare", help="delta between two --json outputs")
    cp.add_argument("a", metavar="A.json")
    cp.add_argument("b", metavar="B.json")
    cp.add_argument("-o", "--output", metavar="diff.html", help="write a standalone HTML page")
    cp.add_argument("--markdown", metavar="OUT.md", help="write markdown ('-' = stdout)")
    cp.add_argument("--lang", choices=["tr", "en"], default="en")
    b = sub.add_parser("badge", help="write a shields-style SVG badge")
    _add_analysis_args(b)
    b.add_argument("--from", dest="from_json", metavar="REPORT.json", help="use an existing --json output")
    b.add_argument("-o", "--output", default="health.svg", help="SVG path ('-' = stdout)")
    b.add_argument("--metric", choices=list(METRICS), default="health")
    return p


def normalize_argv(argv: Sequence[str]) -> list[str]:
    """İlk argüman bilinen alt komut (ya da genel -h/--version) değilse `report` varsay."""
    a = list(argv)
    if a and a[0] in SUBCOMMANDS:
        return a
    if a and a[0] in ("-h", "--help", "--version") :
        return a
    return ["report"] + a


def _setup_streams() -> None:
    for s in (sys.stderr, sys.stdout):
        try:
            s.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def _write(path: str, text: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _emit(path: str, text: str) -> None:
    """'-' stdout, aksi halde dosya."""
    if path == "-":
        sys.stdout.write(text if text.endswith("\n") else text + "\n")
    else:
        _write(path, text)


def _emit_markdown(path: str, text: str) -> None:
    """--markdown '-' ve GITHUB_STEP_SUMMARY varsa oraya ekler (append)."""
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if path == "-" and summary:
        with open(summary, "a", encoding="utf-8", newline="\n") as f:
            f.write(text if text.endswith("\n") else text + "\n")
    else:
        _emit(path, text)


class _Fail(Exception):
    def __init__(self, msg: str, code: int = 2):
        super().__init__(msg)
        self.code = code


def _analyze_from_args(args, say) -> tuple[dict, str]:
    """Ortak: ön kontroller + analiz. (data, lang) döndürür; hatada _Fail."""
    if shutil.which("git") is None:
        raise _Fail("git was not found on PATH; please install git")
    if not os.path.isdir(args.repo):
        raise _Fail(f"not a directory: {args.repo}")
    if not is_git_repo(args.repo):
        raise _Fail(f"not a git repository: {args.repo}")
    try:
        cfg = merge_cli(load_config(args.repo, args.config), exclude=args.exclude,
                        include=args.include, path=args.path, lang=args.lang,
                        include_bots=args.include_bots, no_cache=args.no_cache)
    except ConfigError as e:
        raise _Fail(f"config: {e}")
    lang = cfg.lang or "en"
    say("Reading history…")
    say("Analyzing…")
    try:
        data = analyze(args.repo, since=args.since, max_commits=args.max_commits,
                       blame=not args.no_blame, lang=lang, config=cfg)
    except GitError as e:
        raise _Fail(str(e))
    if not data["meta"]["commits"]:
        hints = ["empty repository", "--since excludes all"]
        if args.path or getattr(cfg, "path", ""):
            hints.append("--path matches nothing")
        if args.exclude or cfg.exclude:
            hints.append("--exclude removes every file")
        if not cfg.include_bots:
            hints.append("only bot commits? try --include-bots")
        raise _Fail("no commits to analyze (" + "; ".join(hints) + ")")
    data["_config_thresholds"] = dict(cfg.thresholds)
    return data, lang


def _load_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except OSError as e:
        raise _Fail(f"could not read {path}: {e}")
    except ValueError as e:
        raise _Fail(f"not valid JSON: {path}: {e}")
    if not isinstance(d, dict) or "meta" not in d:
        raise _Fail(f"not a strata --json report: {path}")
    return d


def _say_factory(args):
    def say(msg: str) -> None:
        if not getattr(args, "quiet", False):
            print(msg, file=sys.stderr)
    return say


def _data_for(args, say) -> tuple[dict, str]:
    if getattr(args, "from_json", None):
        d = _load_json(args.from_json)
        return d, args.lang or "en"
    return _analyze_from_args(args, say)


# ------------------------------------------------------------------- report
def cmd_report(args) -> int:
    say = _say_factory(args)
    t0 = time.time()
    data, lang = _analyze_from_args(args, say)
    data.pop("_config_thresholds", None)
    html_path = args.output or (DEFAULT_HTML if args.format == "html" else None)
    try:
        if html_path:
            say("Rendering…")
            _write(html_path, render_html(data, lang))
        jtxt = None
        if args.json or args.format == "json":
            jtxt = json.dumps(data, ensure_ascii=False, indent=2)
        if args.json:
            _emit(args.json, jtxt)
        elif args.format == "json":
            _emit("-", jtxt)
        if args.markdown or args.format == "md":
            md = render_markdown(data, lang)
            _emit_markdown(args.markdown or "-", md)
        if args.csv:
            files = write_csvs(data, args.csv)
            say(f"CSV: {len(files)} files in {Path(args.csv).resolve()}")
    except OSError as e:
        raise _Fail(f"could not write output: {e}")
    elapsed = time.time() - t0
    where = f", report: {Path(html_path).resolve()}" if html_path else ""
    say(f"Done: {data['meta']['commits']} commits in {elapsed:.1f}s, "
        f"bus factor {data['ownership']['bus_factor']}{where}")
    if args.open and html_path:
        try:
            webbrowser.open(Path(html_path).resolve().as_uri())
        except Exception:
            pass
    return 0


# -------------------------------------------------------------------- check
def run_checks(data: dict, fail_under=None, min_bus=None, max_aband=None) -> list[dict]:
    """Eşik denetimleri; her biri {name, actual, threshold, passed, message}."""
    out = []
    if fail_under is not None:
        sc = (data.get("health") or {}).get("score")
        ok = isinstance(sc, (int, float)) and sc >= fail_under
        out.append({"name": "health", "actual": sc, "threshold": fail_under, "passed": ok,
                    "message": f"health score {sc if sc is not None else 'n/a'} "
                               f"{'>=' if ok else '<'} {fail_under:g}"})
    if min_bus is not None:
        bf = (data.get("ownership") or {}).get("bus_factor")
        ok = isinstance(bf, (int, float)) and bf >= min_bus
        out.append({"name": "bus_factor", "actual": bf, "threshold": min_bus, "passed": ok,
                    "message": f"bus factor {bf if bf is not None else 'n/a'} {'>=' if ok else '<'} {min_bus}"})
    if max_aband is not None:
        r = (data.get("knowledge") or {}).get("abandoned_ratio")
        ok = isinstance(r, (int, float)) and r <= max_aband
        out.append({"name": "abandoned_ratio", "actual": r, "threshold": max_aband, "passed": ok,
                    "message": f"abandoned ratio {r if r is not None else 'n/a'} {'<=' if ok else '>'} {max_aband:g}"})
    return out


def _cfg_num(th: dict, *keys):
    for k in keys:
        v = th.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return v
    return None


def cmd_check(args) -> int:
    say = _say_factory(args)
    data, _lang = _data_for(args, say)
    th = data.pop("_config_thresholds", {}) or {}
    fu = args.fail_under if args.fail_under is not None else _cfg_num(th, "fail_under", "health")
    mb = args.min_bus_factor if args.min_bus_factor is not None else _cfg_num(th, "min_bus_factor", "bus_factor")
    ma = args.max_abandoned_ratio if args.max_abandoned_ratio is not None else _cfg_num(th, "max_abandoned_ratio", "abandoned_ratio")
    if mb is not None:
        mb = int(mb)
    checks = run_checks(data, fu, mb, ma)
    passed = all(c["passed"] for c in checks)
    hl = data.get("health") or {}
    if args.format == "json":
        print(json.dumps({"passed": passed,
                          "health": {"score": hl.get("score"), "grade": hl.get("grade")},
                          "checks": checks,
                          "failures": [c["message"] for c in checks if not c["passed"]]},
                         ensure_ascii=False, indent=2))
    else:
        head = f"strata check: {data['meta'].get('repo_name', 'repo')} health {hl.get('score', 'n/a')} {hl.get('grade', '')}".rstrip()
        print(head)
        if not checks:
            print("no thresholds configured; nothing to enforce")
        for c in checks:
            print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['message']}")
        print("RESULT: " + ("PASS" if passed else "FAIL"))
    return 0 if passed else 1


# ------------------------------------------------------------------ compare
def cmd_compare(args) -> int:
    a, b = _load_json(args.a), _load_json(args.b)
    delta = diff_reports(a, b)
    try:
        if args.output:
            _write(args.output, render_compare_html(delta, args.lang))
        if args.markdown or not args.output:
            _emit_markdown(args.markdown or "-", render_compare_markdown(delta, args.lang))
    except OSError as e:
        raise _Fail(f"could not write output: {e}")
    return 0


# -------------------------------------------------------------------- badge
def cmd_badge(args) -> int:
    say = _say_factory(args)
    data, _lang = _data_for(args, say)
    try:
        _emit(args.output, render_badge(data, args.metric))
    except OSError as e:
        raise _Fail(f"could not write output: {e}")
    return 0


_HANDLERS = {"report": cmd_report, "check": cmd_check, "compare": cmd_compare, "badge": cmd_badge}


def main(argv: Optional[Sequence[str]] = None) -> int:
    _setup_streams()
    raw = sys.argv[1:] if argv is None else list(argv)
    args = build_main_parser().parse_args(normalize_argv(raw))
    try:
        return _HANDLERS[args.cmd](args)
    except _Fail as e:
        print(f"strata: error: {e}", file=sys.stderr)
        return e.code
    except GitError as e:
        print(f"strata: error: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("strata: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
