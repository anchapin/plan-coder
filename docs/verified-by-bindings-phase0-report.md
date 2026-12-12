# Phase 0 report — `verified_by` bindings for Never-regress contract lines (issue #217)

**Status: Phase 0 only.** This report is the deliverable. No `CONTRACT.md` in any
repo was edited, no live harness file (including `bin/contract_check.py`) was
edited, and no supervisor / shepherd / dispatch / merge path was touched. The
contract-file edits wait for Alex's separate go — that gate is named in the
issue and is a hard stop, so this phase stops here.

**Inputs (read-only, supplied by the supervisor)**

| Input | Path | Base |
|---|---|---|
| fluxion contract (verbatim copy) | `docs/spikes/verified-by-217/inputs/fluxion-CONTRACT.md` | fluxion `origin/develop` `860289036011c04f1712e496ba0c1adad1d52856` |
| fluxion file listing | `docs/spikes/verified-by-217/inputs/fluxion-files.txt` | `git ls-tree -r --name-only origin/develop` at the same base |
| matchline contract (verbatim copy) | `docs/spikes/verified-by-217/inputs/matchline-CONTRACT.md` | matchline `origin/develop` `6a76993f39c533c8c92fc7fcbeba4e5d1f138f21` |
| matchline file listing | `docs/spikes/verified-by-217/inputs/matchline-files.txt` | `git ls-tree -r --name-only origin/develop` at the same base |

The listings are the **only** evidence used to decide whether a bound path
exists on that base. A binding with no listing evidence would be a fabrication
and is never written; where no test/case in the listing plausibly proves a
line, the honest binding `verified by: none, manual check only` is used instead.

---

## 1. Scope and method

1. Both supplied `CONTRACT.md` copies were read in full.
2. Every bullet under `## Never regress` was enumerated — fluxion: **7** lines,
   matchline: **6** lines. No other section of either contract is in scope for
   Phase 0: `Definition of done`, `Verify with`, `Feature map`, `Hard stops` and
   `Scope conventions` are untouched.
3. For each Never-regress line, candidate proofs were searched **in the
   corresponding `*-files.txt` listing only**. A candidate that is not in the
   listing was discarded, even if it "looks like" the right file.
4. Where the proof of a line is a *validate case* rather than a test file
   (fluxion only), the case id was used **only** when the id is evidenced in
   the listing (e.g. `src/validation/ashrae140/case_600.rs`,
   `tests/all_tests/ashrae_140_case_900.rs`) or in the contract text itself
   (the contract's `Verify with` block names `fluxion validate --case 600`).
5. Where nothing in the listing plausibly proves the line, the binding is
   `verified by: none, manual check only`, and the report says why.

Line ids (`fluxion/NR-01` …) are assigned here and are stable for the life of
the contract file; they are the join key a later drift check would use.

---

## 2. Binding format

**One binding per line, pipe-separated, in a plain-text bindings file:**

```
repo | contract-line-id | binding
```

* `repo` — `fluxion` or `matchline`.
* `contract-line-id` — the id of one Never-regress line from §3/§4, e.g.
  `fluxion/NR-01`. The repo prefix is part of the id, so a line id is unique
  across the two repos.
* `binding` — one of:
  * `path:<repo-relative-path>` — a path-shaped proof: a test file, an
    enforcement script, or a generated artefact that the contract line names.
    The path must exist in that repo's file listing. **Path-shaped on
    purpose**: the check is an existence check, so the binding has to be
    something a file listing can answer.
  * `case:<case-id>` — a fluxion `fluxion validate --case <id>` case. The id
    must be evidenced in the listing (some listed path names that case) or in
    the contract text.
  * `manual` — the honest `none, manual check only` binding. Recorded in the
    bindings file so the count of manual-only lines is machine-visible, but
    **not** subject to the existence check (there is nothing to exist).

Blank lines and lines starting with `#` are ignored. The canonical bindings
file content is embedded verbatim in this report between the
`BEGIN BINDINGS` / `END BINDINGS` markers (§6), so the check can be run
straight from the report — the report is the single source of truth, and there
is no second bindings file to drift out of sync.

**Existence check — scope limits (important).** The check verifies *existence
only*: that every bound path is present in the repo's file listing at the
stated base. It does **not** read the contents of a bound test, does not run
it, and does not detect that a bound test has been emptied, weakened, or
skipped. Content-level tamper detection is the existing test-tamper flag's job
(`bin/test_tamper.py`), deliberately not duplicated here. A bound test that
still exists but proves nothing passes this check — that limitation is stated
here so nobody reads a green check as more than "the proof is still wired up".

---

## 3. fluxion — Never-regress lines and proposed bindings

Base: `origin/develop` `860289036011c04f1712e496ba0c1adad1d52856`.
Every path below is present in `docs/spikes/verified-by-217/inputs/fluxion-files.txt`.

| Line id | Contract line (opening words) | Proposed `verified_by` |
|---|---|---|
| `fluxion/NR-01` | "Energy balance must hold: conduction + convection + radiation + solar + HVAC sum to zero for any zone." | `path:tests/all_tests/energy_balance_residual_monitoring.rs`<br>`path:tests/all_tests/zone_balance_analytical.rs`<br>`path:tests/all_tests/cli_multi_zone_energy_conservation.rs` |
| `fluxion/NR-02` | "Never hardcode or tune outputs/constants to pass ASHRAE 140; fix the root cause." | `path:tests/all_tests/ashrae_140_blind_validation.rs`<br>`path:scripts/ci/test_check_ashrae_140_fabric_regression.py`<br>`path:scripts/audit_false_confidence.py` |
| `fluxion/NR-03` | "Never raise the strict-energy-gate baseline to hide Case 600/900 regressions." | `path:scripts/check_strict_energy_gate_regression.py`<br>`path:scripts/ci/test_check_strict_energy_gate_regression.py`<br>`path:tests/reference_data/zone_balance/strict_energy_gate_baseline.json`<br>`case:600`<br>`case:900` |
| `fluxion/NR-04` | "Simulation output values changing is not, by itself, a regression: re-pin guards/baselines to current values and proceed." | **verified by: none, manual check only** |
| `fluxion/NR-05` | "`SCORECARD.md` is generated — never hand-edit it; regenerate with `python3 scripts/generate_scorecard.py`." | `path:scripts/generate_scorecard.py`<br>`path:scripts/ci/test_generate_scorecard.py`<br>`path:tests/python/test_generate_scorecard.py`<br>`path:scripts/check_scorecard_data_sources_consistent.py`<br>`path:scripts/ci/test_check_scorecard_data_sources_consistent.py`<br>`path:.github/workflows/scorecard-drift.yml` |
| `fluxion/NR-06` | "Adding/removing tests obliges: regenerate `tests/test_inventory.json`, refresh AGENTS.md count citations, bump grown ratchets in `scripts/check_test_inventory_drift.py` with a dated comment." | `path:scripts/check_test_inventory_drift.py`<br>`path:scripts/ci/test_check_test_inventory_drift.py`<br>`path:scripts/ci/test_test_inventory_prose_citations.py`<br>`path:scripts/ci/test_inventory_scan_determinism.py`<br>`path:scripts/generate_test_inventory.py`<br>`path:tests/test_inventory.json` |
| `fluxion/NR-07` | "`fluxion-core` is a dependency-light leaf: it must not import root `sim`, `physics`, `ai`, or `validation` modules; keep `src/sim/assembly.rs` and `src/sim/multi_node_thermal.rs` as re-export shims." | `path:scripts/check_fluxion_core_dep_budget.py`<br>`path:scripts/ci/test_check_fluxion_core_dep_budget.py`<br>`path:tests/all_tests/architecture_drift_check.rs`<br>`path:src/sim/assembly.rs`<br>`path:src/sim/multi_node_thermal.rs` |

**Notes on individual fluxion lines**

* `NR-01` — the sum-to-zero invariant is a zone-level solver property. The
  residual-monitoring test and the zone-balance analytical test are the
  direct proofs; the multi-zone CLI test covers it across zones.
* `NR-02` — the closest mechanical proof of "not tuned to pass" is the blind
  validation run plus the ASHRAE-140 fabric-regression check (and its test)
  and the false-confidence audit. Note the honest limit: the contract's own
  feature map says cases 600–970 currently FAIL, so no *passing* case proves
  this line — the line is proved by the checks that would **catch** a tuned
  constant, not by a green case.
* `NR-03` — the strict-energy-gate regression checker plus the baseline file
  it guards are the proof; cases 600 and 900 are the two cases the contract
  names, and both ids are evidenced in the listing
  (`src/validation/ashrae140/case_600.rs`,
  `tests/all_tests/ashrae_140_case_900.rs`) and in the contract's
  `fluxion validate --case 600 --ci` line.
* `NR-04` — **manual only.** This line is an *interpretation directive*
  ("a changed number is not by itself a regression; re-pin the guard"), not a
  state that a file can be in. The nearest artefact,
  `scripts/check_output_diff_gate.py`, *detects* output diffs; it does not
  decide whether a diff is acceptable, and it is not cited by this contract
  line. Binding it would claim a proof that does not exist, so the honest
  binding is `manual`.
* `NR-05` — the generator, the two generator tests, the data-source
  consistency check (plus its test), and the `scorecard-drift` workflow: the
  combination is what makes "generated, never hand-edited" mechanically
  checkable.
* `NR-06` — the drift checker, the prose-citation test, the inventory-scan
  determinism test, the generator and the inventory artefact itself.
* `NR-07` — the dependency-budget checker (plus its test) and the
  architecture-drift test cover "dependency-light leaf"; the two shim paths
  are bound because the contract names them explicitly.

## 4. matchline — Never-regress lines and proposed bindings

Base: `origin/develop` `6a76993f39c533c8c92fc7fcbeba4e5d1f138f21`.
Every path below is present in `docs/spikes/verified-by-217/inputs/matchline-files.txt`.

| Line id | Contract line (opening words) | Proposed `verified_by` |
|---|---|---|
| `matchline/NR-01` | "Simplification is ON by default: roof simplification runs unless `--no-roof-simplify` or config `roof_simplify: false` turns it off." | `path:tests/test_roof_simplify.py`<br>`path:tests/test_pipeline_roof_simplify.py`<br>`path:geometry/roof_simplify.py` |
| `matchline/NR-02` | "Simplification holds envelope area: tolerance default 2%, configurable 1–5%, of the original area; an op that would break the budget does not apply." | `path:tests/test_geometry_simplify.py`<br>`path:tests/test_benchmark_simplify_tolerance.py`<br>`path:tests/test_simplifier_oracle.py` |
| `matchline/NR-03` | "`EXPECTED_TEST_COUNT` in `.github/workflows/ci.yml` must equal the suite you leave behind" | `path:tests/test_test_count_citations.py`<br>`path:.github/workflows/ci.yml` |
| `matchline/NR-04` | "Every extracted fact carries sheet, revision, method, confidence; low-confidence results go to the review queue — nothing is silently accepted." | `path:tests/test_provenance_pipeline.py`<br>`path:tests/test_pipeline_provenance.py`<br>`path:tests/test_review_queue_routing.py`<br>`path:tests/test_review_queue_confirm_reject.py`<br>`path:tests/integration/test_review_queue_blocks_export.py` |
| `matchline/NR-05` | "`validate/` errors block export." | `path:tests/test_validate_blocks_export.py`<br>`path:tests/test_validate.py` |
| `matchline/NR-06` | "No datasets, credentials, or machine paths in code; no `sys.path` hacks; never hardcode absolute venv paths." | `path:tests/test_security.py`<br>`path:tests/test_safe_xml.py`<br>`path:tests/test_safe_xml_enforcement.py`<br>`path:tests/test_validate_gbxml_xxe.py`<br>`path:tests/test_validate_svg_xxe.py` |

**Notes on individual matchline lines**

* `NR-01` — the default-on behaviour is what the roof-simplify test and the
  pipeline-level roof-simplify test assert; the module path is bound because
  the contract names `run_pipeline.py _roof_simplify_enabled` and the module
  holds the switch.
* `NR-02` — the 2 % budget and the 1–5 % configurable range are covered by the
  geometry-simplify test, the tolerance benchmark test, and the simplifier
  oracle test (a corpus-based oracle, i.e. an independent expected-output
  source).
* `NR-03` — the test-count citation test is the direct proof; the CI workflow
  is bound because it holds the `EXPECTED_TEST_COUNT` the contract names.
* `NR-04` — provenance completeness is covered by the two provenance tests;
  "nothing is silently accepted" is covered by the review-queue routing and
  confirm/reject tests plus the integration test that a queued review blocks
  export.
* `NR-05` — the blocking behaviour is proved by the two validate tests.
* `NR-06` — the never-list is covered by the security test; the "parse XML
  with entity expansion disabled" half is covered by the safe-XML tests and
  the two XXE validate tests.

---

## 5. How the check would ride the existing drift tooling (design only — no edit)

**Design only. `bin/contract_check.py` is not modified in this phase.**

Today `bin/contract_check.py` parses a repo's `CONTRACT.md`, extracts
*citations* (kinds: `file` / `symbol` / `section` / `external`) and resolves
each against a checkout: exit 0 when every checkable citation is live, exit 1
when at least one is dead, exit 2 on usage error. It knows nothing about
proofs — a citation says a file exists, not that anything checks it.

A later, separately-approved phase would add a **fifth citation kind**,
`verified_by`, alongside `file` / `symbol` / `section` / `external`:

1. **Syntax.** The binding is appended to the Never-regress line as a
   path-shaped list, e.g.
   `- Energy balance must hold: … (RULES.md §Must-Always 1) — verified_by: tests/all_tests/energy_balance_residual_monitoring.rs, tests/all_tests/zone_balance_analytical.rs`
   The existing extractor already walks backticked tokens, so a `verified_by:`
   segment would be picked up by the same regex pass, with one guard: tokens
   appearing after `verified_by:` must be skipped when collecting `file`
   citations, so a binding is not double-counted as a citation.
2. **Extraction.** `extract_citations()` gains a branch: after a `verified_by:`
   marker on a Never-regress bullet, the remaining comma-separated path
   tokens become `{"kind": "verified_by", "target": path}` entries. `manual`
   is recorded as `{"kind": "verified_by_manual"}` and is never resolved
   (like `external`).
3. **Resolution.** `check()` gains one branch: a `verified_by` path is
   resolved against the repo checkout exactly like a `file` citation
   (`_resolve`), so a renamed or deleted bound test turns the line **dead**
   and the script exits 1 with the offending path named. A `case:` binding
   needs a second resolver — a lookup of the case id in the repo's
   validate-case registry (fluxion: `src/validation/ashrae140/case_*.rs` and
   friends) — and is the natural follow-up, not part of the first cut.
4. **Reporting.** The summary line would grow a `verified_by` counter, and
   dead `verified_by` entries would print with the existing `DEAD:` prefix so
   the output format is preserved. `--json` output gains the same field, so
   downstream tooling (dashboard / receipts) can read it without a new
   parser.
5. **Why it rides the existing tool.** The drift check already runs against a
   checkout and already owns the "live / dead / external" vocabulary and the
   exit-code contract. A separate tool would duplicate the checkout-resolution
   logic and the exit-code contract; a new *kind* inside the existing tool
   costs one extractor branch and one resolver branch.
6. **What this phase deliberately does not do.** It does not edit
   `bin/contract_check.py`, does not add `verified_by:` syntax to either
   `CONTRACT.md`, and does not change any CI gate. It only *demonstrates* that
   the existence half of the idea is mechanically checkable, via
   `docs/spikes/verified-by-217/check_verified_by.py`.

---

## 6. Canonical bindings file (embedded)

The block below is the bindings file. `check_verified_by.py` reads a plain
bindings file directly, and reads this report directly too (it extracts the
text between the `BEGIN BINDINGS` / `END BINDINGS` markers), so the report is
the only place the bindings live.

<!-- BEGIN BINDINGS -->
# repo | contract-line-id | binding
fluxion | fluxion/NR-01 | path:tests/all_tests/energy_balance_residual_monitoring.rs
fluxion | fluxion/NR-01 | path:tests/all_tests/zone_balance_analytical.rs
fluxion | fluxion/NR-01 | path:tests/all_tests/cli_multi_zone_energy_conservation.rs
fluxion | fluxion/NR-02 | path:tests/all_tests/ashrae_140_blind_validation.rs
fluxion | fluxion/NR-02 | path:scripts/ci/test_check_ashrae_140_fabric_regression.py
fluxion | fluxion/NR-02 | path:scripts/audit_false_confidence.py
fluxion | fluxion/NR-03 | path:scripts/check_strict_energy_gate_regression.py
fluxion | fluxion/NR-03 | path:scripts/ci/test_check_strict_energy_gate_regression.py
fluxion | fluxion/NR-03 | path:tests/reference_data/zone_balance/strict_energy_gate_baseline.json
fluxion | fluxion/NR-03 | case:600
fluxion | fluxion/NR-03 | case:900
fluxion | fluxion/NR-04 | manual
fluxion | fluxion/NR-05 | path:scripts/generate_scorecard.py
fluxion | fluxion/NR-05 | path:scripts/ci/test_generate_scorecard.py
fluxion | fluxion/NR-05 | path:tests/python/test_generate_scorecard.py
fluxion | fluxion/NR-05 | path:scripts/check_scorecard_data_sources_consistent.py
fluxion | fluxion/NR-05 | path:scripts/ci/test_check_scorecard_data_sources_consistent.py
fluxion | fluxion/NR-05 | path:.github/workflows/scorecard-drift.yml
fluxion | fluxion/NR-06 | path:scripts/check_test_inventory_drift.py
fluxion | fluxion/NR-06 | path:scripts/ci/test_check_test_inventory_drift.py
fluxion | fluxion/NR-06 | path:scripts/ci/test_test_inventory_prose_citations.py
fluxion | fluxion/NR-06 | path:scripts/ci/test_inventory_scan_determinism.py
fluxion | fluxion/NR-06 | path:scripts/generate_test_inventory.py
fluxion | fluxion/NR-06 | path:tests/test_inventory.json
fluxion | fluxion/NR-07 | path:scripts/check_fluxion_core_dep_budget.py
fluxion | fluxion/NR-07 | path:scripts/ci/test_check_fluxion_core_dep_budget.py
fluxion | fluxion/NR-07 | path:tests/all_tests/architecture_drift_check.rs
fluxion | fluxion/NR-07 | path:src/sim/assembly.rs
fluxion | fluxion/NR-07 | path:src/sim/multi_node_thermal.rs
matchline | matchline/NR-01 | path:tests/test_roof_simplify.py
matchline | matchline/NR-01 | path:tests/test_pipeline_roof_simplify.py
matchline | matchline/NR-01 | path:geometry/roof_simplify.py
matchline | matchline/NR-02 | path:tests/test_geometry_simplify.py
matchline | matchline/NR-02 | path:tests/test_benchmark_simplify_tolerance.py
matchline | matchline/NR-02 | path:tests/test_simplifier_oracle.py
matchline | matchline/NR-03 | path:tests/test_test_count_citations.py
matchline | matchline/NR-03 | path:.github/workflows/ci.yml
matchline | matchline/NR-04 | path:tests/test_provenance_pipeline.py
matchline | matchline/NR-04 | path:tests/test_pipeline_provenance.py
matchline | matchline/NR-04 | path:tests/test_review_queue_routing.py
matchline | matchline/NR-04 | path:tests/test_review_queue_confirm_reject.py
matchline | matchline/NR-04 | path:tests/integration/test_review_queue_blocks_export.py
matchline | matchline/NR-05 | path:tests/test_validate_blocks_export.py
matchline | matchline/NR-05 | path:tests/test_validate.py
matchline | matchline/NR-06 | path:tests/test_security.py
matchline | matchline/NR-06 | path:tests/test_safe_xml.py
matchline | matchline/NR-06 | path:tests/test_safe_xml_enforcement.py
matchline | matchline/NR-06 | path:tests/test_validate_gbxml_xxe.py
matchline | matchline/NR-06 | path:tests/test_validate_svg_xxe.py
<!-- END BINDINGS -->

---

## 7. Demonstrations

Both demonstrations use the same prototype and the same supplied listings.
The green run reads the bindings straight out of this report (no scratch
file needed). The red run uses a scratch copy of the report in `/tmp` with
one bound path renamed; the scratch copy is deleted afterwards and never
appears in the diff.

### (a) Green — every bound path exists in the supplied listings

```
$ python3 docs/spikes/verified-by-217/check_verified_by.py \
    --bindings docs/verified-by-bindings-phase0-report.md \
    --listing fluxion=docs/spikes/verified-by-217/inputs/fluxion-files.txt \
    --listing matchline=docs/spikes/verified-by-217/inputs/matchline-files.txt
check_verified_by: 49 bindings, 48 resolved, 0 missing, 1 manual-only
  MANUAL: fluxion/NR-04 — no test/case evidence; manual check only
$ echo $?
0
```

The single `manual-only` line is `fluxion/NR-04`, the honest
`verified by: none, manual check only` binding explained in §3. It is
reported, not silently dropped.

### (b) Red — one bound path renamed in a scratch copy

The scratch copy renames exactly one bound path
(`tests/all_tests/energy_balance_residual_monitoring.rs` →
`tests/all_tests/energy_balance_residual_monitoringX.rs`); everything else is
byte-identical to the report.

```
$ sed 's#tests/all_tests/energy_balance_residual_monitoring.rs#tests/all_tests/energy_balance_residual_monitoringX.rs#' \
    docs/verified-by-bindings-phase0-report.md > /tmp/verified-by-217-red-report.md
$ python3 docs/spikes/verified-by-217/check_verified_by.py \
    --bindings /tmp/verified-by-217-red-report.md \
    --listing fluxion=docs/spikes/verified-by-217/inputs/fluxion-files.txt \
    --listing matchline=docs/spikes/verified-by-217/inputs/matchline-files.txt
check_verified_by: 49 bindings, 47 resolved, 1 missing, 1 manual-only
  MANUAL: fluxion/NR-04 — no test/case evidence; manual check only
  MISSING: fluxion/NR-01 — path:tests/all_tests/energy_balance_residual_monitoringX.rs — path not found in listing
$ echo $?
1
$ rm -f /tmp/verified-by-217-red-report.md
```

The red run names the offending binding — repo, line id and the missing path
— and exits non-zero.

---

## 8. Verification

### Prototype unit tests

```
$ python3 -m pytest docs/spikes/verified-by-217/test_check_verified_by.py -q
....................                                                     [100%]
20 passed in 0.67s
```

(`ruff` is not installed in this environment — `ruff check --output-format=json`
returns `ruff: not found` — so the lint evidence for this phase is the pytest
run plus `python3 -m py_compile` on the two new Python files.)

### Green demonstration

See §7(a) — `check_verified_by: 49 bindings, 48 resolved, 0 missing, 1 manual-only`,
exit 0.

### Red demonstration

See §7(b) — `check_verified_by: 49 bindings, 47 resolved, 1 missing, 1 manual-only`,
exit 1, missing binding named.

### Full repo suite

```
$ python3 -m pytest tests/ -q
...
FAILED tests/test_playbook.py::TestMatch::test_failure_class_and_path_match
FAILED tests/test_playbook.py::TestMatch::test_keyword_match - AssertionError...
2 failed, 874 passed, 2 skipped, 130 subtests passed in 82.56s (0:01:22)
```

**The two failures are pre-existing, not caused by this phase.** They are in
`tests/test_playbook.py` (a store/index behaviour in the playbook helper),
which this phase does not touch — this phase adds only two new files under
`docs/` and changes no tracked file at all. Proven with the stale-test
protocol: `git stash -u` (which removes every file this phase added), re-run
the failing test, then `git stash pop`:

```
$ git stash -u -m "vby217-verify"
Saved working directory and index state On worker/217-verified-by-bindings: vby217-verify
$ python3 -m pytest tests/test_playbook.py -q
FAILED tests/test_playbook.py::TestMatch::test_failure_class_and_path_match
FAILED tests/test_playbook.py::TestMatch::test_keyword_match - AssertionError...
2 failed, 10 passed in 0.23s
$ git stash pop
Dropped refs/stash@{0} (5045e7278ab00112058e7b3e2265b5a386a2d413)
```

Same two failures with **zero** of this phase's files present ⇒ they predate
the change. The rest of the suite is green (874 passed).

### Change footprint

```
$ git status --short
?? docs/spikes/verified-by-217/
?? docs/verified-by-bindings-phase0-report.md
```

Untracked-and-new only. No tracked file is modified, so:

* **no `CONTRACT.md` was edited** — neither the fluxion nor the matchline one;
* **`bin/contract_check.py` was not edited** (and no other live harness file
  was — `bin/`, `adapters/`, `prompts/`, `schemas/`, `tests/` are untouched);
* **no behaviour change to the supervisor / shepherd / dispatch / merge
  paths** — nothing under those paths was modified;
* `config/deployment.local.json` untouched; `.git` untouched; no commit, push
  or merge performed.

Files added by this phase:

| File | Role |
|---|---|
| `docs/verified-by-bindings-phase0-report.md` | this report (main deliverable) |
| `docs/spikes/verified-by-217/check_verified_by.py` | standalone, stdlib-only prototype existence check |
| `docs/spikes/verified-by-217/test_check_verified_by.py` | the prototype's tests |
| `docs/spikes/verified-by-217/inputs/` | supplied by the supervisor, read-only, unmodified |

### Open question for Alex (not blocking)

One Never-regress line — `fluxion/NR-04`, "Simulation output values changing
is not, by itself, a regression" — has **no** candidate binding anywhere in
the supplied fluxion listing, and is recorded as
`verified by: none, manual check only`. It is an interpretation directive
rather than a state a file can be in, so the honest answer is the manual
binding. If Alex wants it mechanically enforced, the natural home would be a
baseline re-pin workflow (compare `scripts/check_output_diff_gate.py` and
`data/reference/ashrae140/output_diff_baseline.csv`) — but that is a *design*
proposal for a later phase, not something this phase may implement.

---

## 9. What Phase 0 did NOT do (the gate)

* No `CONTRACT.md` edit in either repo — the `verified_by:` syntax proposed in
  §5 is **design only**. The contract-file edit waits for Alex's separate go
  named in issue #217; that gate is a hard stop and this phase stops here.
* No edit to `bin/contract_check.py` or to any other live harness file.
* No change to the supervisor, shepherd, dispatch or merge paths.
* No commit, push, or merge.
* No content-level test-tamper detection (explicitly out of scope — see §2).
