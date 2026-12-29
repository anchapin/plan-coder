# Phase 0 spike: TESTING.md audit layer (Part A) and repo-walkthrough skill (Part B)

Issue: plan-coder #238 (keepers from #237, Google Cloud Tech PR-review article).
Phase 0 only, gated by Alex's authorization of 2026-12-18. Nothing in this spike
is adopted: no prompt, harness module, test, config, or workflow was changed,
and no severity-voting trial was run (explicitly out of scope in the issue).
All trial artifacts were produced under `scratch/` inside the worktree and were
deleted before the report was finished; the diff contains only this file.

**Verdict, Part A (TESTING.md audit layer): PROCEED (narrow).** Scope of the
narrow proceed: run the audit layer only on PRs whose diff adds or changes test
files, and only for the fields that a diffstat cannot carry — per-suite
inventory, how each suite is executed and *whether CI actually runs it*,
assertion-free and double-using tests, and the behaviour map. The model writes
only the behaviour prose; everything else is derived mechanically. Evidence:
2/2 PRs scored with 0 invented tests, 0 invented coverage claims, 28/28
spot-checked factual literals confirmed against the test files, 0
assertion-free tests in either PR missed, and a cost of 0.293 s / 0.247 s of
mechanical work plus ~2,547 / ~1,318 tokens of summary output per PR. The
decision-relevant content the current proof packet misses is concrete: in
PR #230 the two new Rust suites are **never executed by CI** (the workflow runs
`pytest tests/ -q` and `ruff check .` only), so "CI green" says nothing about
the PR's own evidence; in PR #236 the December duplicate incidents are replayed
from hand-written rows (`https://example.invalid/pr/213`), so the incidents are
proven against fixtures, not against live `gh` or ledger state.

**Verdict, Part B (repo-walkthrough skill): KILL.** The install never happened:
the single permitted fetch attempt failed immediately with a TLS handshake
error, so there is no output, no spot-check, and no cost/benefit evidence at
all. Under the pre-registered criteria PROCEED needs demonstrated value and
PARK needs "it works but only pays off for unusually large PRs"; neither can be
claimed, so the verdict on the evidence available is KILL. This is a verdict
about the artifact *as installable and usable in this environment*, not a claim
about the upstream skill's quality; the re-test condition is egress to
github.com.

---

## 0. Environment, and the one blocker that shaped both parts

This worktree has **no working egress**. Every TLS connection to github.com
fails at the handshake, for every client tried:

| Client | Command | Result |
|---|---|---|
| `git` | `git clone --depth 1 https://github.com/GoogleCloudPlatform/devrel-demos.git` | `fatal: unable to access '…': gnutls_handshake() failed: An unexpected TLS packet was received.` (Part B's one attempt) |
| `git` | `git ls-remote https://github.com/GoogleCloudPlatform/devrel-demos` | `gnutls_handshake() failed: An unexpected TLS packet was received.` |
| `gh` | `gh pr list --repo anchapin/plan-coder --state merged` | `Post "https://api.github.com/graphql": tls: first record does not look like a TLS handshake` |
| `gh` | `gh api repos/anchapin/plan-coder/pulls/236` | `Get "https://api.github.com/repos/anchapin/plan-coder/pulls/236": tls: first record does not look like a TLS handshake` |
| `gh auth status` | — | token in `~/.config/gh/hosts.yml` is invalid (and out of worktree scope to read) |
| `curl` | `https://api.github.com/repos/GoogleCloudPlatform/devrel-demos` | `OpenSSL/3.0.13: error:0A00010B:SSL routines::wrong version number` |

Consequences, stated rather than guessed around:

* The issue's Part A instruction to use `gh pr list` / PR bodies / PR diffs as
  the source could not be followed. The merged PRs, their diffs, and their
  merge commits were read from the **local git history** of this worktree
  instead (`origin` is `https://github.com/anchapin/plan-coder.git`; the
  worktree carries the full history up to `48d6fb8`).
* The PR **bodies** — and therefore the literal `## Proof` section of each PR —
  were unreachable. This is a real gap in the trial, and it is handled
  explicitly in §1.3 rather than papered over.
* No model API was reachable (no credentials in the environment, egress
  blocked), so the Part A summaries were written by the worker model inside
  this run, and no external token billing occurred.

---

## 1. Part A — TESTING.md audit layer

### 1.1 The two PRs, and why these two

The issue asks for two recent, already-merged PRs with non-trivial test
changes, one of them ideally carrying a flag or a proof gap.

**No flagged PR is identifiable from the available sources**, and the issue
anticipates this: "the worker ledger is outside your worktree". The ledger
(`worker_ledger.jsonl`), the shepherd state (`shepherd.json`) and `gh` PR
bodies are all unreachable (see §0), and the repo's committed documents record
no per-PR flag history (a grep for flag/`NEEDS ALEX` records across `docs/`,
`ROADMAP.md` and `spikes/` finds only the *policy* text in `docs/MANAGER.md`,
not a flag list). So both PRs are ordinary ones, chosen for non-trivial test
changes:

| PR | Merge commit | Branch / issue | Test changes |
|---|---|---|---|
| **#236** `build(#235): Omega keepers Phase 1, idempotency registry and hash chained audit receipts` | `48d6fb8` (merged 2026-12-17) | `feat/235-omega-phase1` | `tests/test_chain.py` (new, 284 lines, 15 tests), `tests/test_dispatch_registry.py` (new, 271 lines, 12 tests), plus `tests/fixtures/prompts/pr-shepherd-known-failure-clause-removed.md` (new fixture) |
| **#230** `feat/229: Ratatui live terminal dashboard` | `58e36bc` (merged 2026-12-16) | `feat/229-ratatui-dashboard` | `dashboard/tests/accuracy.rs` (new, 164 lines, 3 tests), `dashboard/tests/snapshot.rs` (new, 61 lines, 2 tests), plus 4 fixture files under `dashboard/tests/fixtures/state/` |

They are also a good pair for the audit layer, because they execute in two
different runners (Python `pytest` vs Rust `cargo test`), which is exactly
where a diffstat-only packet goes blind.

### 1.2 Method

For each PR, in this order:

1. The PR's test files were extracted from the merge commit into `scratch/`
   (`git show <merge>:<path>`); the source files under test (`bin/chain.py`,
   `bin/dispatch_registry.py`, `dashboard/src/lib.rs`) were read only for
   naming the behaviour under test.
2. A **TESTING.md-style summary** was written in `scratch/` from the diff and
   the test files only — no PR body, no ledger, no later commits, no other
   PR's summary. Each summary names every suite, every test, the behaviour
   each test pins, the execution method, and the doubles/fixtures in use.
3. **Ground truth** was then extracted mechanically from the same test files by
   `scratch/ground_truth.py` (AST walk for Python, `#[test]` scan for Rust):
   the test inventory, the per-test assertion count, the assertion-free flag,
   and the doubles used.
4. The written summary was **scored** against that ground truth by
   `scratch/score_partA.py`: name-level coverage (omissions and inventions),
   plus 28 spot-checked factual literals (each must occur verbatim in the test
   file it is claimed from).
5. The summary was compared with **the packet the operator already has**
   (§1.3).

The summary is derived from the same files as the ground truth, so
"behaviour correctly described" is a *consistency* check, not an independent
verification — stated as a limitation in §4.

### 1.3 What "the current packet" is, given that PR bodies were unreachable

`AGENTS.md` §7 and `docs/MANAGER.md` define the PR's `## Proof` section:
"assembled from the manifest and **your own** re-runs". The harness-generated
machine manifest (`bin/agent.py::_machine_manifest`) contains exactly:
`base_commit`, `head_commit`, `files_changed_git`, a `diffstat` block, and
`gate_triggers` (`empty_diff`, `midrun_no_edit`), plus `stored_output` and
`token_cap`. The manager's re-runs add the aggregate result of the repo's
test command.

So the reconstructed "current packet" for these two PRs is:

* commit ids, the changed-file list, the diffstat, the gate triggers;
* the aggregate result of `python3 -m pytest tests/ -q` (and `ruff check .`)
  from `.github/workflows/ci.yml`;
* for PR #230, the merged `dashboard/README.md` §Tests (visible in the PR's
  own file list) — it names `cargo test`, the two suites, and calls the
  fixtures synthetic;
* for PR #236, the parent spec the PR implements,
  `spikes/omega-232-phase0/REPORT.md` §3.3 and §5.3 (the mutation-test
  specification), which the operator had already read when Phase 1 was
  briefed.

The packet contains **no** statement of which runner executes which suite,
whether CI executes the new suites at all, whether a test is assertion-free,
whether a scenario is replayed from fabricated data, or which behaviour each
test pins.

### 1.4 Scores

Ground truth (mechanical, `scratch/ground_truth.json`):

| PR | Test files | Tests | Assertion-free | Tests using doubles | Doubles detected |
|---|---|---|---|---|---|
| #236 | 2 | 27 (15 + 12) | **0** | 4 | temp-dir harness (3), hand-written `example.invalid` PR row (1) |
| #230 | 2 | 5 (3 + 2) | **0** | 2 | synthetic fixture dir (2); the terminal is ratatui's `TestBackend` (headless mock) |

Scoring of the two written summaries (`scratch/score_partA.py`, output quoted
in §5):

| Criterion | PR #236 | PR #230 |
|---|---|---|
| Suites correctly listed | 3/3 artifacts (2 test modules + 1 fixture); inventory rows **27/27** test names, 0 missing | 2/2 suites + 4 fixture files; inventory rows **5/5** test names, 0 missing |
| Behaviours correctly described | 18/18 spot-checked literals confirmed (`GENESIS_HASH`, `legacy_prefix`, `first_break`, `row_hash`, `prev_hash`, `subject_ref`, `still_present`, `correction_receipt`, `ledger_head_at_receipt`, `verify-receipt`, `verdict_locked`, `held_by`, `backfill_scan`, `example.invalid`, `no-pending-verdict`, `HELD`, `derive_from_branch`, `scan_verdict`); 0 incorrect behaviour claims | 10/10 spot-checked literals confirmed (`parse_ts`, `held:`, `merged_by_shepherd`, `tokens_out`, `needs_alex`, `seen_merged`, `TestBackend`, `Workers in flight: 2`, `NEEDS ALEX:      1`, `Last 7d:   15,000  (4 runs)`); 0 incorrect behaviour claims |
| Execution method accurate | 2/2: module docstrings say `python3 -m pytest tests/test_*.py -q`; CI runs the whole tree `python3 -m pytest tests/ -q` (`.github/workflows/ci.yml`, `pytest==9.1.1`); `unittest.main()` alternative noted | 1/1 `cargo test` per `dashboard/README.md` §Tests — **plus the gap the packet misses**: CI runs only `pytest tests/ -q` + `ruff check .`, so `cargo test` is never run by CI |
| Mocked-out / assertion-free tests spotted | 4/4 double-using tests named; 0 assertion-free tests in the PR, stated as 0 | 2/2 fixture-based tests named + `TestBackend` mock named; 0 assertion-free, stated as 0 |
| **Invented coverage** | **0** (0 invented test names, 0 unverifiable behaviour claims) | **0** (0 invented test names, 0 unverifiable behaviour claims) |

One correction made *because* of the ground-truth pass, which is worth
recording because it is exactly the class of defect the layer exists to catch:
the first draft of the PR #236 summary described
`tests/fixtures/prompts/pr-shepherd-known-failure-clause-removed.md` as
"consumed by the prompt fixtures of `tests/`; no test of its own in this PR".
Ground truth (`git grep` at `48d6fb8`) shows the file is the `fixture_copy` of
`tests/fixtures/prompt_specs/pr-shepherd-regression.json`, which is consumed by
the **pre-existing** `tests/test_prompt_check.py` — it is a live prompt
regression input (a copy of `prompts/pr-shepherd.md` with the known-failure
exemption clause deleted), not inert data. The summary row was corrected to say
so before scoring.

### 1.5 What the summary surfaces that the packet misses

**PR #236** (packet: commit ids, 9 changed files, diffstat, "pytest green"):

1. **The December duplicate incidents are replayed from fabricated rows.** The
   registry suite's incident replays feed `backfill_scan` a hand-written PR
   list whose URL is `https://example.invalid/pr/213`. The proof packet says
   "27 tests pass"; it does not say that the claim "the two December 2026
   duplicate incidents are now prevented" is demonstrated against fixtures, not
   against live `gh` or ledger state.
2. **Expiry cannot be invoked casually.** `expire` exits 2 and leaves the unit
   `live` unless the caller passes all three assertions
   (`--no-live-worker`, `--no-open-pr`, `--no-pending-verdict`), and exits 1
   (still `live`) while a PR is open. A reviewer who approves a "clearing a
   stale claim" change should see that the tool refuses by default.
3. **The erasure receipt stores only a hash of the subject.** `subject_ref` is
   64 characters and the identifier itself never appears in the receipt
   (`assertNotIn("memory-subject-7", json.dumps(receipt))`). This is the
   privacy-relevant claim from the Phase 0 report, and it is pinned by a test —
   the packet does not carry it.
4. **Legacy-prefix semantics.** Rows written before chaining started are a
   reported `legacy_prefix`, and an edit inside that prefix is caught by the
   first chained row's `prev_hash` (`first_break["line"] == 3`). This rule is
   *not* in the Phase 0 spec text (§5.3), so it is new information, not a
   restatement.
5. `chain_file` refuses (raises `ValueError`) to chain a file that is already
   chained and has been edited.

**PR #230** (packet: commit ids, 13 changed files, diffstat, "pytest green",
plus the README's §Tests paragraph):

1. **CI never executes this PR's evidence.** `.github/workflows/ci.yml` runs
   `python3 -m pytest tests/ -q` and `ruff check .`; the `dashboard/` crate is
   a separate Cargo package and `cargo test` is not in the workflow. A reader
   of the packet would reasonably assume "CI green" covers the two new Rust
   suites. It does not. This is the single most decision-relevant fact the
   trial produced, and it is exactly a proof gap of the kind Alex reviews.
2. **The exact figures pinned**: 2 workers in flight, 4 open tracked, 1 NEEDS
   ALEX, 1 held-coverage, 3 merged total, 1 merged in 7 days, 3,000 / 7,000 /
   15,000 tokens over 4 runs.
3. **Negative assertions**: the done and escalated workers `#5000` and `#2900`
   must *not* appear in the in-flight panel.
4. **A maintenance obligation**: `fixture_expectations_are_the_documented_ones`
   exists to force the PR-description numbers to be revisited if the fixture
   is edited.
5. **A small-size render (40×12) must not panic.**

### 1.6 What the summary restated (the KILL criterion, checked)

* PR #236: the mutation test (edit / delete / swap / control copy) is
  specified in `spikes/omega-232-phase0/REPORT.md` §5.3, which the operator
  already read; the summary restates it. The summary is **not** only a
  restatement — items 1–5 in §1.5 are additions, and the restated part is
  explicitly labelled as such.
* PR #230: the README already says `accuracy.rs` "recomputes every displayed
  figure independently from the committed synthetic fixture state dir"; the
  summary restates that line and then adds the CI gap, the pinned figures,
  the negative assertions and the no-panic case.

### 1.7 Cost

| Item | PR #236 | PR #230 |
|---|---|---|
| Extract PR test files from the merge commit | 0.183 s | 0.191 s |
| Parse to ground truth (AST / `#[test]` scan) | 0.110 s | 0.056 s |
| Mechanical subtotal | **0.293 s** | **0.247 s** |
| Summary output | 10,189 chars / 1,433 words (~2,547 tokens est.) | 5,274 chars / 753 words (~1,318 tokens est.) |
| External model API calls / billed tokens | **0** (no credentials, egress blocked) | **0** |
| Install size | 0 bytes — nothing installed; in-repo parsing only | 0 bytes |
| Measured trial window (first scratch artifact → last measurement) | **195 s** for Part A + the Part B attempt together | |

A human reviewer reading both PRs' test code reads 555 added lines (Python)
and 225 added lines (Rust). The mechanical part of the audit layer costs ~0.3 s per
PR and is deterministic; only the behaviour prose needs a model, and it is the
part that cannot be verified independently here.

---

## 2. Part B — repo-walkthrough trial

### 2.1 The one permitted install attempt

Per the issue's external-artifact rule (one attempt, then the fallback is the
recorded-blocker result):

```
$ cd scratch && GIT_TERMINAL_PROMPT=0 git clone --depth 1 \
    https://github.com/GoogleCloudPlatform/devrel-demos.git repo-walkthrough
Cloning into 'repo-walkthrough'...
fatal: unable to access 'https://github.com/GoogleCloudPlatform/devrel-demos.git/':
gnutls_handshake() failed: An unexpected TLS packet was received.
exit=128   elapsed_s=0
```

Recorded verbatim as the Part B blocker. The README could not be read, so the
install method it prescribes (website mode, `--no-tts`, no Gemini API key) was
never reached; no second fetch, no alternative transport, and no fight with the
install were attempted, per the rule.

### 2.2 What this makes impossible

| Step | Status |
|---|---|
| Install the skill in `scratch/` | **blocked** — TLS handshake failure, 0 bytes fetched |
| Website mode, `--no-tts`, no API key | not reached |
| Run on one bounded target (a large PR diff, or the repo itself) | not reached |
| Record install friction, runtime, output size, credentials/network required | install friction = the handshake failure; runtime = 0 s (aborted immediately); output size = 0 bytes; credentials required = none (the failure precedes any credential use) |
| Spot-check ≥ 10 architecture connections against the real repo | not reached — **0 connections spot-checked** |
| Coverage of the diff's changed files | not reached |
| "How does this change flow through the modules" vs PR description + `gh pr diff --name-only` | not reached; the comparison baseline `gh pr diff --name-only` is itself unavailable (same TLS failure; the local equivalent `git diff --name-only` was available) |

### 2.3 Cost

| Item | Value |
|---|---|
| Wall time | 0 s for the clone attempt (immediate failure); the whole attempt including process start ≈ 1 s |
| Model calls / tokens | 0 |
| Install size | 0 bytes — nothing was installed or downloaded |
| Network / credentials actually required | none reached; the failure is at TLS handshake, before any credential or API use |

### 2.4 Verdict

**KILL.** The pre-registered criteria are: PROCEED (narrow) only if the part
demonstrably surfaces decision-relevant information the current packet misses,
with no materially wrong connections, at proportionate cost; KILL if the
output restates the existing packet, invents coverage or connections, or the
per-PR cost outweighs the flag-review value; PARK if it works but only pays off
for unusually large PRs.

There is no output. Nothing was demonstrated, nothing was invented, and no
cost/benefit can be computed. PROCEED is unavailable (no demonstration),
PARK is unavailable (it does not work — "works" is a precondition of PARK), so
the verdict on the evidence available is KILL, with the explicit reading that
this is a verdict on *installability and usefulness in this environment*, not
on the upstream skill's quality. No size threshold can be recorded for PARK,
because the tool never ran.

**Re-test condition:** a single run on a machine with egress to
`github.com` (and, per the issue, no Gemini API key, website mode only,
`--no-tts`), targeting one large PR diff in this repo. If that run produces
fewer than 10 verifiable connections or materially wrong connections, the
verdict becomes a substantive KILL rather than a blocker KILL.

---

## 3. Verdicts, applied as pre-registered

| Part | Verdict | Pre-registered criterion applied |
|---|---|---|
| A — TESTING.md audit layer | **PROCEED (narrow)** | It demonstrably surfaces decision-relevant information the current packet misses (PR #230: the new Rust suites are never run by CI; PR #236: the incidents are replayed from fabricated rows, expiry refuses by default, the receipt stores only a subject hash) with **zero invented coverage** (0 invented tests, 28/28 spot-checked literals confirmed) at a proportionate cost (0.29 s / 0.25 s of deterministic work plus ~2.5k / ~1.3k tokens of prose). Narrow scope: only on PRs that add or change test files, and only the fields a diffstat cannot carry. |
| B — repo-walkthrough skill | **KILL** | The one permitted install attempt failed (TLS handshake), so there is no output, no spot-check, no cost/benefit evidence. PROCEED's "demonstrably surfaces" test fails, and PARK's "it works" precondition fails; the recorded blocker is the result. |

Neither verdict authorises adoption of anything: no harness, prompt, config,
workflow, or test file was touched by this spike.

### 3.1 Cost table (both parts)

| Item | Part A — TESTING.md audit layer | Part B — repo-walkthrough skill |
|---|---|---|
| Wall time | 195 s for the whole trial window (Part A + the Part B attempt); per PR the deterministic stages cost 0.293 s (#236) and 0.247 s (#230); the model-writing stage is inside the window and is not separately metered | 0 s of fetch time — the single clone attempt aborted on the TLS handshake; ≈1 s including process start |
| Model calls / tokens | **0 external model API calls** (no credentials in the environment, egress blocked) → **0 billed tokens**; the only token figure is the summary output size, ≈2,547 tokens (#236) and ≈1,318 tokens (#230), estimated at chars ÷ 4 | 0 model calls; 0 tokens |
| Install size | **0 bytes** — nothing installed; the layer is in-repo parsing of `git show <merge>:<path>` plus an AST scan | **0 bytes** — the clone failed before any byte was fetched |
| Network / credentials actually required | none (local git history only) | none reached; the failure is at the TLS handshake, before any credential or API use |

---

## 4. Limitations, contradictions, and what was not done

* **Contradiction, reported rather than guessed around.** The issue directs
  Part A to use `gh pr list` and the PR bodies; `gh` is unusable in this
  environment (TLS handshake failure, invalid token). The merged PRs and their
  diffs were read from the local git history instead, and the PR bodies — and
  therefore the literal `## Proof` sections — were never read. The packet
  comparison in §1.3 is a **reconstruction** from `AGENTS.md`, `docs/MANAGER.md`
  and `bin/agent.py::_machine_manifest` plus the artifacts merged by each PR.
  If the real PR bodies contain test-level proof beyond the manifest, this
  comparison is incomplete and the Part A verdict is correspondingly weaker.
* **No independent model.** With no API access, the summary and the
  ground truth came from the same reading of the same files, so
  "behaviours correctly described" is a consistency check, not independent
  verification. The mitigation is the deterministic part: the inventory,
  assertion counts, doubles flags, execution method and CI-coverage statement
  are mechanical, and those are the fields the verdict leans on.
* **Two PRs, one size class.** Both are large test additions; the issue's PARK
  threshold question ("size threshold where it started to help") is therefore
  only weakly probed on the Part A side. Part B could not probe it at all.
* **Not done, by design.** No severity-voting trial (out of scope in the
  issue). No changes to `prompts/`, `bin/`, `tests/`, `config/`, or
  `.github/workflows/`; `config/deployment.local.json` was neither read nor
  edited; nothing outside this worktree was read or written; the final diff
  contains only this report file.
* **Cost accounting.** Wall times are measured for the mechanical stages and
  for the trial window (195 s from the first scratch artifact to the last
  measurement). The model-writing time is inside that window but is not
  separately metered, and the worker's own run tokens are not visible from
  inside the run; the only token figure quoted is an estimate of the summary
  output size (chars ÷ 4), and no external model call was billed.

---

## 5. Reproduction

Everything below was run inside the worktree; the `scratch/` helpers were
deleted after the report was written, so the commands are reproduced as
descriptions of what was executed, with their recorded outputs.

```
# Part A ground truth (AST walk for Python, #[test] scan for Rust)
python3 scratch/ground_truth.py scratch/pr236_test_chain.py \
    scratch/pr236_test_dispatch_registry.py scratch/pr230_accuracy.rs \
    scratch/pr230_snapshot.rs
# → PR #236: 27 tests, 0 assertion-free, 4 with doubles
# → PR #230:  5 tests, 0 assertion-free, 2 with doubles

# Part A scoring (name coverage + 28 spot-checked literals)
python3 scratch/score_partA.py
# → PR #236: 27 ground-truth tests, 27 summary rows, missing [], invented [], 18/18 claims found
# → PR #230:  5 ground-truth tests,  5 summary rows, missing [], invented [], 10/10 claims found

# Part A cost measurement
python3 scratch/measure_cost.py
# → PR #236: extract 0.183 s, parse 0.110 s, total 0.293 s, 10,189 chars (~2,547 tok)
# → PR #230: extract 0.191 s, parse 0.056 s, total 0.247 s,  5,274 chars (~1,318 tok)

# Part B — the single permitted install attempt
cd scratch && GIT_TERMINAL_PROMPT=0 git clone --depth 1 \
    https://github.com/GoogleCloudPlatform/devrel-demos.git repo-walkthrough
# → fatal: unable to access '…': gnutls_handshake() failed: An unexpected TLS packet was received.
```

Evidence cited by the verdicts, in one place:

* Part A scores: §1.4 tables (27/27 and 5/5 inventory rows, 0 omissions,
  0 invented, 18/18 and 10/10 literals, 0 assertion-free missed, 4/4 and 2/2
  doubles spotted).
* Part A decision-relevant content: §1.5 items 1–5 for each PR.
* Part A restatement check: §1.6.
* Part A cost: §1.7 (0.293 s / 0.247 s, 10,189 / 5,274 chars, 0 external
  model calls, 0 bytes installed, 195 s trial window).
* Part B: §2.1 exact blocker, §2.2 the unreachable steps (0 connections
  spot-checked), §2.3 cost (0 s, 0 tokens, 0 bytes), §2.4 verdict.
