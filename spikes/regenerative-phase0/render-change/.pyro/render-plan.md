# Render Plan

| Order | Module | Spec File | Imports | Requires | Functional Reqs | Status* |
|-------|--------|-----------|---------|----------|-----|--------|
| 1 | taskman | taskman.plain | - | - | 11 | done |

*Valid statuses: todo, in progress, retrying, done, failed

## Change render

The spec of `taskman.plain` changed (`:Task:` gained an optional `Tag`
attribute, `add` gained `[--tag TEXT]`, and `show` now prints seven lines with
a trailing `tag:` line). The module was re-rendered in place: the
spec-derived artifacts (`.pyro/taskman/*`), the implementation
(`plain_module/code/taskman.py`), the unit tests and the conformance tests
(`plain_module/tests/`) were updated, the tests were re-run and `dist/` was
refreshed.
