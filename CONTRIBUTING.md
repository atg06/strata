# Contributing to Strata

Thank you for considering a contribution. Strata is small on purpose, and that is the first thing to protect.

## Ground rules

- **No runtime dependencies.** Strata uses only the Python standard library at run time. Test-only tools such as `pytest` are fine.
- **No network access.** Strata must not fetch, send or phone home with any data. The HTML report must not reference external URLs.
- **One HTML file.** Reports stay self-contained: inline CSS, JavaScript and SVG, no CDN.
- **Tests for every change.** Put tests in `tests/` and name them after the feature they cover, for example `tests/test_oz001_gitreader.py`.

## Development setup

```bash
git clone <this-repository-url> strata
cd strata
pip install -e . pytest
pytest -q
```

## Making a change

1. Open an issue first for anything larger than a small fix, so we can agree on the approach.
2. Create a branch from `main`.
3. Keep commits focused and write clear commit messages in the imperative mood.
4. Make sure `pytest -q` passes on your machine.
5. Update `README.md` and `docs/README.tr.md` if you change options or metrics, and add an entry to `CHANGELOG.md` under "Unreleased".
6. Open a pull request and fill in the template.

## Code style

- Follow PEP 8 and add type hints to public functions.
- Keep functions short and documented where the logic is not obvious, especially metric formulas.
- Prefer clear names over clever code.

## Reporting bugs and requesting features

Use the issue templates. For bugs, include the Strata version, your operating system, Python version, and the smallest repository or command that reproduces the problem.

## Code of Conduct

By participating you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## License

By contributing, you agree that your contributions are licensed under the [Apache License 2.0](LICENSE).
