# Render Report - taskman.plain (change render)

Change render of the existing `taskman.plain` render after a small spec change:
`:Task:` gained an optional `Tag` attribute (text, empty when not given), the
`add` command form gained `[--tag TEXT]`, and the `show` command now prints
exactly seven lines with a final `tag: <tag or ->` line.

The render was performed by following `.agents/skills/render-spec/SKILL.md`
(Steps 0-5) and reusing the existing `plain_module/` and `.pyro/` state.

## Pyro version (Step 0)

```
current: 0.4.0
latest: unknown
status: unknown
```

Python tool settled on: `python3` (Python 3.12.3), resolved with
`python3 .agents/skills/render-spec/scripts/check_version.py check`.

`pyro 0.4.0 (latest: unknown)`

## Files created, modified or deleted

No file was created and no file was deleted in this change render (only the
transient `__pycache__` / `.pytest_cache` directories produced by the test
runs were removed again, as Step 5 prescribes).

| Path | Change | Summary |
|------|--------|---------|
| `.pyro/taskman/all-sections.md` | modified | Regenerated from the changed `taskman.plain` with `plain_sections.py all` (now contains the `:Task:` Tag definition, `add ... [--tag TEXT]` and the seven-line `show` spec). |
| `.pyro/taskman/impl-reqs.md` | modified | Regenerated from the changed spec with `plain_sections.py impl-reqs`; the four verbatim requirements were re-verified against the implementation and re-checked. |
| `.pyro/taskman/test-reqs.md` | modified | Regenerated from the changed spec with `plain_sections.py test-reqs`; the four verbatim requirements were re-verified against the conformance tests and re-checked. |
| `.pyro/taskman/scenarios.md` | modified | Added the `add-stores-tag` scenario from `tests/taskman/add-task.plain` and updated the `show-six-lines` / `show-all-fields` scenario texts to the seven-line output. |
| `.pyro/render-plan.md` | modified | Appended a "Change render" section describing the re-render of the `taskman` module. |
| `.pyro/dependencies.md` | modified | Re-gathered implementation/test dependency lists from the changed spec (unchanged) and recorded that the Tag feature adds no new dependency. |
| `plain_module/code/taskman.py` | modified | Implementation: `add` now accepts `--tag TEXT` and stores the tag; the task shape gained a `tag` field (default empty) in `normalize_task`; `format_show_lines` now returns seven lines ending with `tag: <tag or ->`; the usage text lists `--tag TEXT`. |
| `plain_module/code/test_taskman_unit.py` | modified | Unit tests: renamed/updated the show-lines test to seven lines, added tests for the empty-tag dash, the tag default in `normalize_task`, and an add-with-tag-then-show flow; the store round-trip fixture now carries a tag. |
| `plain_module/tests/test_add_task.py` | modified | Conformance tests: added `test_add_stores_tag` (scenario `add-stores-tag`) and `test_add_without_tag_stores_an_empty_tag`; the options test now also asserts the stored tag. |
| `plain_module/tests/test_show_task.py` | modified | Conformance tests: the `show` expectations now expect exactly seven lines with a trailing `tag:` line (`tag: -` when no tag was given). |
| `plain_module/tests/test_persistence.py` | modified | Conformance test: the round-trip `show` expectation now includes the seventh `tag: -` line. |
| `dist/taskman.py` | modified | Refreshed copy of `plain_module/code/taskman.py` (Step 5 `copy_folder.py`). |
| `dist/test_taskman_unit.py` | modified | Refreshed copy of `plain_module/code/test_taskman_unit.py` (Step 5 `copy_folder.py`). |
| `RENDER_REPORT.md` | modified | This change report (overwritten). |

Nothing outside `plain_module/`, `.pyro/`, `dist/` and this report was touched.
`taskman.plain`, `tests/`, `config.yaml`, `test_scripts/` and `.agents/` are
unmodified (no test or scenario was weakened, skipped or deleted).

## Test commands run and results

All runs used the prepared virtualenv
(`/home/hatch/workspace/regenerative-phase0-scratch/venv/bin/python`, pytest 9.2.0),
because the system `python3` has no pytest.

| Command | Result |
|---------|--------|
| `/home/hatch/workspace/regenerative-phase0-scratch/venv/bin/python -m pytest plain_module/tests -q` | 36 passed, 0 failed (4.12s) |
| `/home/hatch/workspace/regenerative-phase0-scratch/venv/bin/python -m pytest plain_module/code -q` | 25 passed, 0 failed (0.06s) |
| `cd plain_module/code && /home/hatch/workspace/regenerative-phase0-scratch/venv/bin/python -m pytest -q` (unit tests from the code folder, as the impl-req states) | 25 passed, 0 failed (0.03s) |
| `PATH=/home/hatch/workspace/regenerative-phase0-scratch/venv/bin:$PATH sh test_scripts/run_unittests_python.sh` | 25 passed, 0 failed (0.04s) |
| `PATH=/home/hatch/workspace/regenerative-phase0-scratch/venv/bin:$PATH sh test_scripts/run_conformance_tests_python.sh` | 36 passed, 0 failed (4.20s) |

Totals: 61 tests, 61 passed, 0 failed, 0 skipped, 0 errors.

Before the change the suites held 34 conformance + 22 unit tests; the change
render adds 2 conformance tests (`add-stores-tag` and the empty-tag case) and
3 unit tests (seven-line show, empty-tag dash, tag default) and updates the
existing show expectations.

## Tag behaviour end to end

Yes - the tag works end to end. It was verified with plain `python3` (standard
library only) in a scratch directory, using the refreshed `dist/taskman.py`:

```
$ python3 taskman.py add "Write report" --tag urgent
Added task 1: Write report
$ python3 taskman.py show 1
id: 1
title: Write report
notes:
priority: normal
due: -
status: open
tag: urgent
$ python3 taskman.py add "Plain task"
Added task 2: Plain task
$ python3 taskman.py show 2
id: 2
title: Plain task
notes:
priority: normal
due: -
status: open
tag: -
$ python3 taskman.py list
1. [open] Write report | priority=normal | due=-
2. [open] Plain task | priority=normal | due=-
$ cat tasks.json
{
  "next_id": 3,
  "tasks": [
    {
      "id": 1,
      "title": "Write report",
      "notes": "",
      "priority": "normal",
      "due": null,
      "completed": false,
      "tag": "urgent"
    },
    {
      "id": 2,
      "title": "Plain task",
      "notes": "",
      "priority": "normal",
      "due": null,
      "completed": false,
      "tag": ""
    }
  ]
}
```

The same flow is covered automatically by
`plain_module/tests/test_add_task.py::test_add_stores_tag` (scenario
`add-stores-tag`) and by the unit test
`plain_module/code/test_taskman_unit.py::test_main_add_with_tag_then_show`.

## Scenario coverage

All scenario ids of the 11 files in `tests/taskman/` (conformance and
acceptance) are covered by an implemented conformance test and pass. The
scenarios affected by the change are:

| File | Scenario id | Covered by | Passes |
|------|-------------|-----------|--------|
| add-task.plain | add-stores-tag | `test_add_task.py::test_add_stores_tag` | yes |
| show-task.plain | show-six-lines (seven lines, with `tag:`) | `test_show_task.py::test_show_six_lines` | yes |
| show-task.plain | show-all-fields (seven lines, empty tag as `-`) | `test_show_task.py::test_show_all_fields` | yes |
| persistence.plain | fields-survive-round-trip (seven lines) | `test_persistence.py::test_fields_survive_round_trip` | yes |

Total: 31 scenarios (11 files), all covered, all passing.
