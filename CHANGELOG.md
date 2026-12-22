# Changelog

All notable changes to `power-flowkit` are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [2.8.0]

### Changed
- `recurrence()` raises `ValueError` for hours/minutes on a frequency other than Day or Week, and for week_days on a frequency other than Week. Power Automate accepted such a flow file but refused to turn it on (`InvalidWorkflowTriggerRecurrenceSchedule`).

### Added
- `check()` flags the same schedules in a definition not built with `recurrence()` (imported or edited by hand).

## [2.7.0]

### Added
- Approvals helpers `start_and_wait_for_approval`, `create_approval` and `wait_for_approval`, and Excel Online (Business) helpers `excel_rows` and `excel_add_row`. Their operation ids and parameters were checked against several independent public flow exports.
- `connector()` takes `api_id` and `authentication` (`None` leaves the key out), so actions of a second connection or without authentication can be rebuilt.

- `create_planner_task()` (Planner, CreateTask_V3), checked in the designer's code view and against a public export.
- `power_apps_trigger()` for "When Power Apps calls a flow (V2)" (text inputs). Its shape was read from the designer's code view and matches public exports; `flowkit import` maps it.

### Changed
- `flowkit import` drops the designer's `operationMetadataId` before mapping and always falls back to `connector()` when a specific helper does not fit, so far more real exports map to helpers.

## [2.6.0]

### Added
- `flowkit` command line: `check`, `build`, `new` and `diff`; `python -m flowkit` works too.
- `flowkit diff`: compares a built flow with an exported flow.json or solution zip to detect drift.
- `flowkit import`: turns an exported flow.json or solution zip into a `flows/<name>/flow.py` using flowkit's helpers where they rebuild the action exactly, and raw dicts with an `# unmapped:` comment elsewhere; `--strict` fails if anything is unmapped.
- `response()` takes `after`.
- `scripts/check_file_size.py` (run in CI) and a test that every name in `flowkit.__all__` resolves.

- `check()`: literal secrets in Http headers, queries and URIs are reported; `check(definition, schema=...)` and `flowkit check --schema` validate Dataverse tables, columns and choice values against a snapshot you supply (opt-in).
- Examples: `error-handling`, `parallel-branches`, `secure-http`; a test builds every example.
- Snapshot tests of the zip entries and flow.json of both fixtures (`UPDATE_SNAPSHOTS=1` rewrites them).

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
