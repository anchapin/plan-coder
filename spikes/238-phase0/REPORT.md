# #238 Phase 0 report: TESTING.md audit layer and repo-walkthrough trial

Spike for the keepers in #237 (Google Cloud Tech PR-review article, ykdojo,
Dec 17, 2026). Authorized by Alex 2026-12-18. Design and evidence only, plus
two bounded hands-on trials in scratch space. No changes to `prompts/`,
`bin/`, `tests/`, or the live harness. Severity voting was not trialled
(out of scope per #237). A merged report does not deploy or adopt anything.

## Verdicts

| Part | Verdict | One-line reason |
| --- | --- | --- |
| A. TESTING.md audit layer | **KILL** | On both sampled PRs the generated summary restated what the existing proof/receipt packet already told the operator; the only genuinely new item (a mock/assertion-free scan) is a mechanical count, not a document. Zero invented coverage was achievable only by stripping out the execution claim that is the format's point. |
| B. repo-walkthrough (website mode) | **KILL** | It runs cleanly here, but the graph is agent-authored, not generated: the tool's own analyzer dropped the PR's test files and mismeasured the new files, and a faithful graph cost the same reading as writing a good PR summary, while adding nothing the PR #236 body did not already state. Per-PR cost outweighs flag-review value, since Alex reviews flags, not diffs. |

Costs for the whole phase: about 55 minutes wall time in one main-agent
session (no token-plan worker spend; model tokens are this session's own and
are not separately metered). Scratch installs: devrel-demos sparse checkout
8.2 MB, one throwaway Python venv for pytest (about 10 s to create). No
Gemini API key was used (explicitly unset for every run; see Part B).

---

## Part A: TESTING.md audit layer

### Sample

Two recent merged plan-coder PRs with non-trivial test changes, chosen from
the merged list and the receipts under the token-plan state dir:

- **Ordinary: PR #236** (Omega keepers Phase 1, merged 2026-12-17). Two new
  test files, `tests/test_chain.py` (+284) and
  `tests/test_dispatch_registry.py` (+271). Its operator packet is the PR
  body, which carries a full Tests section and an Honest gaps section. No
  sealed receipt exists for #236.
- **Flagged / proof-gapped: PR #218** (shepherd CONTRACT.md hard stop,
  merged 2026-12-17). One new test file,
  `tests/test_shepherd_contract_policy.py` (+401). It is the PR that made
  CONTRACT.md edits an always-NEEDS-ALEX flag, and its sealed receipt
  (`receipts/plan-coder/218.json`) records gaps (no goldfish row joined, no
  JiTTest row) and a CI summary of "2 FAILURE, 1 SKIPPED: pytest + ruff"
  captured at discovery, against a PR body Proof section reporting manager
  re-runs of 36 targeted tests passed and a full suite of 898 passed /
  2 pre-existing failures with a clean-base comparison.

### Method

For each PR, a TESTING.md-style summary was generated in scratch space from
the PR diff and its test files only (no PR body, no CI output, nothing
executed). Each summary was then scored against ground truth extracted from
the diff itself (AST count of test functions and assert statements, mock
scan, class inventory).

### Scores

PR #236 summary:

- Suites listed: 2 of 2 correct, with correct sizes.
- Test inventory: 27 tests (15 chain + 12 registry), all correctly counted;
  behavior descriptions matched the test names and bodies for all 27.
- Execution method: stated as unittest-style classes run under pytest, with
  an explicit "no results claimed, nothing was executed" line. Accurate,
  because a diff-only generation has no execution evidence.
- Mocked / assertion-free scan: correct. AST scan of the added test code
  finds no `unittest.mock`, `patch`, or `monkeypatch` anywhere, and 0 of 27
  tests assertion-free (106 assert statements). Several tests drive real
  CLIs via subprocess against temp dirs and real temp ledger files.
- Invented coverage: none.

PR #218 summary:

- Suites listed: 1 of 1 correct. Test inventory: 24 tests in 5 classes
  (PromptTemplateTests 7, RenderedPromptTests 1, MechanicalCheckTests 9,
  LedgerRowTests 2, ShepherdCycleTests 5), all correctly counted and
  described.
- Execution method: same accurate no-results-claimed line.
- Mocked / assertion-free scan: correct. No mocks; 0 of 24 tests
  assertion-free (75 assert statements); the judging_files and
  shepherd_ledger CLIs are run for real via subprocess against temp files.
- Invented coverage: none, and the summary caught the one trap in this PR:
  ShepherdCycleTests does not execute the live shepherd. Its decision
  function is re-implemented inside the test file from the prompt text, and
  one test proves the decision collapses to "unstated" if the clause is
  removed from the template. A careless summary would have claimed
  "shepherd cycle tested end to end"; that claim would have been invented.

### Comparison against the existing packet

- PR #236: the PR body's Tests section already enumerated both files'
  coverage in prose (normal flow, both December incidents replayed,
  mutation test, receipts), the full-suite result (924 passed, 2 skipped,
  3 failed, all verified pre-existing on a pristine origin/main checkout),
  and ruff status, plus an Honest gaps section. The TESTING.md summary
  added only structure: a per-test inventory and the mock scan. Neither
  would have changed the merge decision Alex made on the body packet.
- PR #218: the PR body's Proof section already gave exact re-run commands
  and counts (36 targeted passed; full suite 898 passed, 2 failed,
  reproduced on clean base). The summary's one decision-relevant addition
  is the ShepherdCycleTests caveat above, which the Proof section did not
  state. It is a nuance about what "pinned by tests" means for a prompt
  change, not a correctness gap: the mechanical half of that PR (9
  MechanicalCheckTests + 2 LedgerRowTests) exercises the real CLIs. The
  receipt's gaps (goldfish / JiTTest absence) are review-process gaps a
  TESTING.md summary cannot speak to at all.
- The format's weak point is execution. The article's TESTING.md is
  valuable because it summarizes suites that were actually run. Generated
  from a diff alone, the honest version must say "nothing was executed";
  generated with run output, it is a reformatting of the CI rollup and
  receipt data the packet already carries. Either way it adds no new
  evidence channel.
- The mock / assertion-free scan is the one repeatable win, and it is not
  a document: it is a mechanical AST count over the diff (seconds to run,
  zero model judgment). If Alex wants it, it belongs in the shepherd's
  mechanical checks beside test_tamper, not in a generated summary.

### Part A verdict: KILL

Pre-registered bar: PROCEED only if the summary surfaces decision-relevant
information the current packet missed, with zero invented coverage. On the
ordinary PR it surfaced none. On the flagged PR it surfaced one nuance
that would not have changed the decision. Zero invented coverage was
achieved only by a deliberately disciplined generation that removed the
execution claim; the failure mode (claiming end-to-end cycle coverage, or
pass results never observed) is the natural output of the format, as the
#218 trap shows. A per-PR generated document whose best component is a
mechanical count does not clear the bar.

---

## Part B: repo-walkthrough trial

Artifact: `agents/repo-walkthrough` from GoogleCloudPlatform/devrel-demos,
installed by sparse checkout into scratch (`~/workspace/fixtrees/`) only.
Website mode only, `--no-tts`, no video mode. `GEMINI_API_KEY` was present
in this VM's shell environment; it was explicitly unset (`env -u`) for
every analyzer and build run, and the build log confirms the browser
SpeechSynthesis fallback was used. Network was used only for the GitHub
clone.

### What the tool actually is (from its SKILL.md)

The pipeline has three steps, and only two are the tool's:

1. `fetch_repo.py` analyzes a repo or a `--diff base..head` range into a
   JSON of candidate files (path, suggested layer, symbols, diff preview).
2. **The agent authors `data.js` by hand**: curate 10 to 18 files across
   5 layers, place every node on a coordinate grid, write every edge,
   narration, and synchronized cues. The schema reference is explicit that
   this is a curation and writing task.
3. `build_walkthrough.mjs` validates `data.js` (including cue timing
   against spoken offsets) and renders `index.html`.

So the architecture graph is model-authored prose in a schema, not a
generated analysis. Every connection in the output is exactly as reliable
as the reading the authoring agent did, and the validator checks geometry
and cue sync, not truth.

### Trial: PR #236 diff

Target: the same PR as Part A's ordinary sample, diff range
`69c47cc..06bac82` in the local plan-coder clone.

- Prerequisites check: passed (Python 3.12, Node v24.22.1, gh
  authenticated; Gemini key reported optional for website mode).
- Clone + sparse checkout: 8.7 s, 8.2 MB.
- `fetch_repo.py --diff`: 1 s, 17 KB JSON. **Analyzer defects, all
  material to a review tool:**
  - It reported 6 files. PR #236 changed 9. The two new test files
    (555 lines, the PR's entire verification story) and the regenerated
    prompt fixture were silently dropped from `allPaths`.
  - Both new modules were mismeasured as "16 lines" (actual: 588 and
    551 added lines) with empty symbol lists.
  - All 6 reported files were assigned to a single layer
    ("capabilities"); the analyzer provides no layering for a diff.
- Authoring `data.js`: 9 nodes, 11 edges, 3 steps, written from ground
  truth I verified directly in the diff (imports, subprocess calls,
  prompt step text). About 6 minutes including one validator failure and
  repair cycle (cue `at` values must match computed spoken offsets to
  within 0.08; the error messages give the expected values, so the repair
  is mechanical).
- Build: under 1 s. Output: `index.html` 64 KB + `data.js` 9.4 KB.
  No audio generated (browser speech fallback), no credentials required,
  no network required after the clone.

### Spot-check of connections (11 edges authored, all checked)

Ground truth from the PR #236 diff itself:

| # | Edge as drawn | Verdict |
| --- | --- | --- |
| 1 | supervisor prompt invokes dispatch_registry check / record / backfill-scan | Accurate (prompt steps 3, 5, 7) |
| 2 | supervisor prompt appends via chain.py append | Accurate (step 8) |
| 3 | supervisor prompt passes ledger heads to receipt.py record | Accurate (step 7-proof, `--ledger-head`) |
| 4 | shepherd prompt runs dispatch_registry merge-check | Accurate (step 2g + merge policy) |
| 5 | shepherd prompt appends via shepherd_ledger.py | Accurate (step 3b) |
| 6 | shepherd_ledger.py imports chain_next from chain.py | Accurate (code, best-effort try/except) |
| 7 | chain.py to receipt.py | **Not a code connection.** No import either way; chain.py reuses receipt.py's canonical form and receipt.py stores a caller-supplied hash. I labeled the edge "shares canonical form (no import)", but the graph still draws a flow arrow for a non-flow relationship. |
| 8 | dispatch_registry imports trace_summary.default_ledger_path | Accurate |
| 9 | dispatch_registry writes dispatch_ledger.jsonl | Accurate |
| 10 | dispatch_registry shells out to gh for backfill-scan | Accurate (subprocess) |
| 11 | chain.py to dispatch_ledger.jsonl | **Negative connection drawn as an edge.** The true fact is that chain.py does NOT chain this file (the PR's own honest gap). Rendering it as a graph edge invites exactly the wrong reading. |

Score: 9 of 11 edges are straightforwardly accurate, and both problem
edges are cases where the graph medium itself misleads: it has no way to
draw "related but does not call" or "pointedly does not touch" except as
a connection. An author who had not ground-truthed every edge against the
diff, which is the normal way this skill would be run, would most likely
have drawn edges 7 and 11 as ordinary flows, i.e. materially wrong
connections, which the pre-registered bar treats as a KILL condition.

Diff coverage: the walkthrough covers 6 of the PR's 9 changed files
(67%). Missing are both test files and the fixture, inherited from the
analyzer's file list. The PR description plus `gh pr diff --name-only`
covers 9 of 9 and, in its check-points-wired list, already states every
accurate edge in the graph in prose, plus two honest gaps the graph
cannot express.

### Does it answer "how does this change flow through the modules" better?

No, for this class of PR. Everything true in the walkthrough was already
in the PR #236 body, stated more precisely (including the negative facts).
The walkthrough's additions are presentational: layering, clickable
nodes, narration with browser speech. Its costs are a full agent reading
of the diff plus schema authoring and validator repair, i.e. at least the
cost of writing the PR summary it would replace, paid per PR, for a
consumer (Alex) whose review surface is flags, not diffs.

### Part B verdict: KILL

Not an install failure: the tool runs cleanly in this environment in
website mode with no credentials. The kill rests on the pre-registered
criteria: the output restates the existing diff summary, its analyzer
drops the test files and mismeasures new files, its graph medium turns
non-connections into drawn connections, and its per-PR authoring cost
outweighs the flag-review value. PARK was considered and rejected: the
trial target was already a large PR (1,727 lines changed in the PR's own
accounting, 9 files), and the walkthrough did not start to help there;
the bottleneck is authoring fidelity, which grows with PR size rather
than shrinking.

---

## Revisit triggers

- Part A: none for the document format. The mock / assertion-free count
  may be proposed separately as a mechanical shepherd check; that is a
  new proposal, not a revival of TESTING.md.
- Part B: revisit only if repo-walkthrough ships a mode where the graph
  is generated from static analysis (imports / calls) rather than
  agent-authored, or if a change arrives whose PR description is known
  to be unusable and a one-off walkthrough is commissioned by hand.

## Method and limits of this report

- Part A summaries and scores were produced from the PR diffs and the
  sealed receipt for #218; nothing was executed for the summaries
  themselves. Mock and assertion counts are AST counts over the added
  test code in each diff.
- Part B ground truth was read from the PR #236 diff at `06bac82` in the
  local clone. The walkthrough output (`index.html`, `data.js`) was built
  in scratch and is not committed; this report is the only deliverable.
- Clean-base note for this report PR's own CI: the two
  `tests/test_playbook.py` TestMatch failures
  (`test_failure_class_and_path_match`, `test_keyword_match`) were run on
  a pristine checkout of origin/main (`48d6fb8`) in this phase's worktree
  before the report was added, and both fail there identically. They are
  pre-existing on main, not effects of this report, which adds one
  markdown file and touches no code.
