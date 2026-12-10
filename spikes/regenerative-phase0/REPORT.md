# Regenerative software Phase 0: render reproducibility test (#208)

## Raw measurements

| Item | Value |
|---|---|
| Stack installed | `@plainlang/regenerative-software` npm package version 1.0.0 (the only published version), via `npx -y @plainlang/regenerative-software@latest install --agent universal --scope project` |
| plain-forge version | 1.0.23 (install manifest) |
| plain-parser version | 0.2.0 (installed by the installer via uv tool) |
| pyro render skill version | 0.4.0 (render-spec SKILL.md; its check_version.py reported `current: 0.4.0`) |
| Environment | Node v24.22.1, Python 3.12.3, pytest 9.2.0 in a prepared venv (system python3 has no pytest module) |
| Spec | `taskman.plain`, our own task manager spec: persistence (JSON store), filtering (status, priority, due-before, overdue), due-date handling; 11 functionalities, 30 scenarios (19 conformance, 11 acceptance) |
| Spec identity | md5 `9673b919e5cbb750a80f70d4c439d352`, byte-identical in Render A and Render B; `plain-parser check taskman.plain` printed `taskman.plain: OK` |
| Render route | plan-coder harness `agent.py`, provider minimax, model tier balanced, max steps 60, max tokens out 200000; the installed `.agents/skills` tree (universal layout) was copied into each clean render directory and the worker followed the stack's own render-spec skill |
| Render A model | MiniMax-M2.7 (all 49 steps) |
| Render A wall time | 432 s |
| Render A tokens | in 1,629,260 / out 42,610 |
| Render A files | code: `taskman.py` (388 lines), `test_taskman_unit.py`; tests: `conftest.py` plus 11 files named `test_<func-id>.py`; dist copied from code |
| Render A own tests | unit 22 passed / 0 failed; conformance 34 passed / 0 failed (independently re-run by the manager: 56 passed) |
| Render B model | MiniMax-M2.7 (all 29 steps) |
| Render B wall time | 124 s |
| Render B tokens | in 561,591 / out 21,490 |
| Render B files | code: `taskman.py` (356 lines), `test_taskman_unit.py`; tests: `conftest.py` plus 11 files named `test_conformance_<func-id>.py`; dist copied from code |
| Render B own tests | unit 21 passed / 0 failed; conformance 30 passed / 0 failed (independently re-run by the manager: 51 passed) |
| File set comparison | Code and dist file sets identical. Test file names differ: A used `test_<func-id>.py`, B used `test_conformance_<func-id>.py`, for the same 11 func-ids |
| Divergence method | Files matched by role (code by name, conformance tests by func-id). Per pair, difflib SequenceMatcher opcodes over splitlines; divergence = (inserted + deleted lines) / (lines in A + lines in B), summed over the 14 matched pairs in `plain_module/code` plus `plain_module/tests` (dist excluded, it is a copy of code). Full per-pair numbers in `measurements.json` |
| Total lines | A 1,164 / B 998 |
| Inserted plus deleted lines | 1,334 |
| Line divergence, all matched files | 61.7% |
| Line divergence, `taskman.py` only | 69.6% |
| Cross-check: A conformance tests vs B code | 34 passed / 0 failed |
| Cross-check: B conformance tests vs A code | 30 passed / 0 failed |
| Cross-check: A unit tests vs B code | 7 passed / 15 failed |
| Cross-check: B unit tests vs A code | 4 passed / 17 failed |
| Change test | Spec change: `:Task:` gained an optional Tag field (`add [--tag TEXT]`; `show` prints a seventh line `tag: <tag or ->`; one new conformance scenario `add-stores-tag`; show scenarios updated to seven lines). Re-render started from Render A's final state, same model and route |
| Change test wall time / tokens | 127 s; in 998,586 / out 11,131 (41 steps) |
| Change test locality | 5 of 14 `plain_module` files changed (`code/taskman.py`, `code/test_taskman_unit.py`, `tests/test_add_task.py`, `tests/test_persistence.py`, `tests/test_show_task.py`); 0 files added, 0 removed; `taskman.py` churn 1.5% of lines; tests after: conformance 36 passed, unit 25 passed, 0 failed (independently re-run: 61 passed) |
| Totals | 3 runs, tokens in 3,189,437 / out 75,231, spend $0 |

### Acceptance scenarios, per scenario

All 11 acceptance scenarios live in `spec/tests/taskman/<func-id>.plain` (see the dialect finding below). Each render implemented conformance tests covering every scenario; the pass/fail below is from the manager's independent full-suite re-runs.

| # | Func-id | Acceptance scenario | Render A | Render B |
|---|---|---|---|---|
| 1 | add-task | sequential-identifiers: two adds assign identifiers 1 and 2 in order | pass | pass |
| 2 | add-task | invalid-adds-store-nothing: empty title and malformed due date fail with status 1, store stays empty | pass | pass |
| 3 | persistence | fields-survive-round-trip: notes, priority, due date identical across separate invocations | pass | pass |
| 4 | list-filter-status | open-and-done-split: status filters partition a completed and an open task | pass | pass |
| 5 | list-filter-priority | high-priority-only: priority filter shows only the high priority task | pass | pass |
| 6 | list-filter-due | due-before-window: due-before 2026-06-01 shows only the task due 2026-01-01 | pass | pass |
| 7 | list-filter-due | overdue-membership: open task due 2000-01-01 is overdue; completed past-due and future-due tasks are not | pass | pass |
| 8 | complete-task | complete-then-list-done: completed task lists as done; second completion fails with status 1 | pass | pass |
| 9 | reopen-task | reopen-restores-open: completed then reopened task lists as open | pass | pass |
| 10 | remove-task | remove-then-list: removed task disappears; removing it again fails with status 1 | pass | pass |
| 11 | show-task | show-all-fields: show prints every field with the given values and status open | pass | pass |

## Verdict: Kill

Pre-registered bars from #208, applied to the measurements above:

- **Kill, triggered:** line-level divergence is 61.7%, far over the 25% Kill bar. The implementation file alone diverges 69.6%. Two renders of one spec, same model, same settings, share barely a third of their lines.
- **Kill, triggered under the strict reading:** the file set differs. The code file set is identical, but the conformance test files are named differently (`test_<func-id>.py` in A, `test_conformance_<func-id>.py` in B). The bar says "differ in file set" without carving out tests, so it is recorded as triggered, with the code-only caveat stated.
- **Passed:** both renders pass all of their own acceptance tests (11 of 11 scenarios in each render, verified by independent re-runs, not worker prose).
- **Passed:** the change test stayed local (5 of 14 files, all of them files the Tag change genuinely touches; 1.5% churn in the implementation file; no unrelated rewrites).

One Kill bar is enough under the issue's criteria, and the headline bar is not close. At the mid-tier model the plan-coder loop actually runs, the same `.plain` spec does not regenerate the same software. It regenerates *equivalent* software (next section), which is a different and weaker claim than the one under test.

## What the numbers do and do not say

The behavioural core held up better than the reproducibility claim. The conformance tests are black-box CLI tests, and they cross-pass completely: Render A's 34 conformance tests all pass against Render B's code, and Render B's 30 all pass against Render A's code. So the spec did pin down observable behaviour well enough that two independent implementations are interchangeable at the CLI surface.

What did not survive is everything below that surface. The unit tests each render wrote for itself mostly fail against the other render (15 of 22 and 17 of 21), because they bind to internal helper names and store representations that the spec leaves free and the two renders chose differently. Anyone maintaining the regenerated code, rather than regenerating it again, inherits a codebase that is only ~30 to 40% familiar from one render to the next. The pitch "delete the code and rebuild it" is exactly the workflow that would hit this: the rebuild is behaviourally sound and textually foreign.

The change test was the strongest result for the stack. Starting from Render A's state, a one-field spec change touched only the files that field touches, with 1.5% line churn in the implementation. Incremental re-rendering on top of an existing render is far more stable than fresh regeneration, which suggests the failure mode is specifically the clean-room rebuild, not the update loop.

## Stack findings (friction, recorded honestly)

1. **The stack's own components disagree about the `.plain` dialect.** This is the biggest finding after the divergence number. plain-forge 1.0.23's authoring rules (`.agents/rules/func-specs.md`, `module-structure.md`) prescribe bulleted functional specs with `***acceptance tests***` nested under each spec, and the render-spec skill extracts acceptance tests from the spec file with its `plain_sections.py` helper. But plain-parser 0.2.0, installed by the same installer, rejects both: it errors with "The `acceptance tests` section is not allowed in a spec plain file; test scenarios live in test plain files" and "the previous syntax is not supported" for bulleted functional specs, requiring `# <func-id>` headings with prose bodies and scenario files under `tests/<module>/<func-id>.plain`. The spec in this spike was therefore written in the parser's dialect (the healthcheck gate is the stack's own validation step, and a spec its parser rejects cannot be called renderable), with acceptance scenarios in test plain files, and the render briefs told the workers exactly where the acceptance tests live. `plain_sections.py` handled the parser dialect fine for the sections it extracts; its acc-tests extraction returns nothing (with a warning), which the briefs compensated for. One spec format should not need a compensation note inside its own stack.
2. **Install itself was clean.** One npx command, about 26 seconds including the uv and plain-parser install, skills in the universal `.agents/` layout, no account, no payment, $0. Versions recorded in the table above.
3. **The forge flow is interactive by design** (one question at a time). It was driven non-interactively: the spec was authored directly against the installed rules and validated with the stack's own parser until it printed OK. The render runs themselves used the stack's render-spec skill unchanged, through the plan-coder harness at the balanced tier, because the stack has no agent runtime of its own on this VM; that is the fallback the issue anticipated, labelled as such. No frontier model was used anywhere: all three runs are MiniMax-M2.7.
4. **Environment note:** the spec's test reqs name pytest, and the system python3 on this VM has no pytest module. A venv with pytest 9.2.0 was prepared once, outside the render directories, and both renders plus the change render used it identically. The implementations are standard-library only and were also exercised under plain python3.
5. **Ambiguities the renders had to resolve** (both workers recorded near-identical lists): the `tasks.json` schema is unspecified (both chose a `next_id` counter object), error message wording is free (only stderr plus exit code is testable), the empty-notes show line is emitted literally as `notes: ` with a trailing space, and invalid `list` filter values are unspecified (both treated them as exit 1 errors by analogy with add). None of these changed the verdict; all of them are places where a tighter spec would have reduced divergence, and none plausibly closes a 61.7% gap.

## Deliverables in this folder

- `spec/`: the spec project as seeded into both render directories (`taskman.plain`, `config.yaml`, `test_scripts/`, `tests/taskman/*.plain` scenario files).
- `render-a/`, `render-b/`: each render's `plain_module/` (code and tests), `.pyro/` working state, and the worker's `RENDER_REPORT.md`.
- `render-change/`: the change render's `plain_module/`, its report, the v2 spec (`taskman-v2.plain`), and the v2 scenario files (`spec-v2-tests/`).
- `measurements.json`: every number in the table above, machine-readable.

No production repo was touched, no render was hand-patched, and no run used a model above the balanced mid-tier.
