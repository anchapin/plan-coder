# Dependencies

Gathered with `<skill_folder>/scripts/plain_sections.py --include-filename impl-reqs` and
`--include-filename test-reqs` over `taskman.plain`.

## Implementation dependencies

- Python 3.12 (standard library only, no third-party packages) — available (`python3`).
- JSON persistence in the local file `tasks.json` — Python standard library `json`.
- Calendar date handling — Python standard library `datetime`.
- pytest (framework for :UnitTests:) — available in the prepared virtualenv
  `/home/hatch/workspace/regenerative-phase0-scratch/venv`.

## Test dependencies

- pytest (framework for :ConformanceTests:) — available in the prepared virtualenv
  `/home/hatch/workspace/regenerative-phase0-scratch/venv`.
- No network access required or used.

All dependencies are present; nothing had to be installed.
