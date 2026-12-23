# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-23

### Added

- **Interactive HTML report.** The leaderboard is now sortable by any column,
  filterable by test name and verdict, and every row expands to the evidence
  behind it (failure rate, Wilson bound, Markov rates, flip ratio, the score
  arithmetic, recent failure messages, correlated peers). Sparkline bars name
  their run on hover, and the page follows the system dark/light preference with
  a manual toggle — all from the same single offline file, no CDN, no framework.
- **`--format sarif`.** Standard SARIF 2.1.0 output (rule `FH001`, one finding per
  flaky test, test file as the location, stable fingerprint, score / failure
  rate / impact as properties) for GitHub code scanning and other SARIF consumers.
- **ASCII fallback for narrow terminals.** When stdout's encoding cannot encode
  the block glyphs (a Windows console on cp936, an ASCII pipe), the terminal
  reports degrade to `#`/`X`/`.`/`|`/`-` instead of raising `UnicodeEncodeError`.

### Changed

- Terminal output: coloured section headers with an accent bar, a box-drawing
  rule, and score values coloured against the flakiness threshold.
- The HTML summary card "flaky CI time" is now labelled "wasted CI time" and
  explains its formula in a tooltip.

### Fixed

- The HTML report's embedded `window.__FLAKY_HUNTER__` payload was HTML-escaped
  (`&quot;`) and therefore a JavaScript syntax error on every page load.
- Writing a report to a legacy-encoded pipe no longer crashes with a traceback
  mid-render.

## [1.0.0] - 2026-11-23

First public release.

### Added

- **Ingest**: JUnit XML (pytest, jest-junit, go-junit-report, maven surefire),
  pytest-json-report JSON, generic JSON arrays and a line-oriented fallback
  parser for raw CI logs (pytest `-v`, `go test -v`, surefire text).
- **Statistics**: per-test histories ordered by run timestamp, retry collapsing
  inside one run, failure rate, a 95% Wilson lower bound, a two-state Markov
  chain (P(pass->fail), P(fail->pass)) and a flakiness score that multiplies
  the confidence bound by the flip rate and shrinks small samples to zero.
- **Ranking**: impact = score x average duration x failures, so a slow timeout
  outranks a 20 ms assertion that flakes equally often.
- **Correlations**: error-signature clustering after normalising numbers,
  host:port pairs, paths, UUIDs and timings, plus Jaccard overlap between
  failure run-sets and union-find grouping.
- **Reports**: terminal leaderboard, `--format md`, `--format json` and a
  self-contained `--format html` with inline SVG sparklines.
- **Quarantine**: `flaky-hunter quarantine` writes or merges a `pytest.ini`
  carrying a `quarantine` marker and `addopts = -m "not quarantine"`.
- **Baselines**: `flaky-hunter baseline`, `--baseline FILE`, `--save-baseline`
  and `--fail-on-new` for CI gates.
- **`explain`**: the evidence behind one verdict, including the arithmetic and
  the correlated tests that probably share its root cause.
- **Benchmarks**: a deterministic generator, `benchmarks/run.py` and
  `benchmarks/evaluate.py`, which scores the tool against committed ground
  truth (precision 0.75, recall 1.00 on the bundled corpus).

### Notes

- Zero runtime dependencies; Python 3.10+.
- Exit codes: 0 clean, 1 flaky tests found, 2 usage or input error.
