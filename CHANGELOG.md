# Changelog

All notable changes to `power-flowkit` are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `flowkit` command line: `check`, `build`, `new` and `diff`; `python -m flowkit` works too.
- `flowkit diff`: compares a built flow with an exported flow.json or solution zip to detect drift.
- `flowkit import`: turns an exported flow.json or solution zip into a `flows/<name>/flow.py` using flowkit's helpers where they rebuild the action exactly, and raw dicts with an `# unmapped:` comment elsewhere; `--strict` fails if anything is unmapped.
- `response()` takes `after`.
- `scripts/check_file_size.py` (run in CI) and a test that every name in `flowkit.__all__` resolves.

### Fixed
- CONTRIBUTING.md no longer mentions the non-existent `expressions.py`.

## [2.5.2]

### Changed
- Package metadata, README and docstrings link to the official documentation.
- Standalone onboarding: README, `examples/minimal-flow` and CONTRIBUTING reworked for open-source use.

## [2.5.1]

### Changed
- CI workflows moved to Node 24 actions; the build backend is pinned to `uv_build` below 0.14.
- Release steps use an annotated tag.

## [2.5.0]

### Added
- First release from the standalone repository (extracted from `power-kit`, which published 2.4.0 to 2.5.0).
