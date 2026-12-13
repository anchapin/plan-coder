# Phase 0 spike — failure-driven harness edits (issue #210)

**Verdict: PROCEED — to a Phase 1 proposal only. Nothing is installed, rendered or
applied; the human install gate is unchanged.**

Pre-registered bars (from the issue, unchanged), quoted verbatim:

> PROCEED to a Phase 1 proposal only if the best discovered edit beats the current
> prompt on the held-out set by a margin larger than the run-to-run noise measured on
> repeated baseline scoring, AND no candidate wins by weakening a check/gate/verification
> step. KILL if the best edit does not beat baseline, if scoring noise exceeds the
> margin, or if the held-out set proves too small or too leaky to grade honestly.

Bar-by-bar:

| Pre-registered bar | Measured | Met? |
| --- | --- | --- |
| best edit beats the current prompt on the held-out set | margin **146.00** loss points avoided (held-out baseline loss 201.00 → winner loss 55.00) | yes |
| margin > run-to-run noise from repeated baseline scoring | repeated-baseline spread **0.0000** (5 identical runs); bootstrap resampling noise sd **30.03**, min margin over 200 resamples **68.00** | yes (146.00 > 30.03 > 0.0000) |
| no candidate wins by weakening a check/gate/verification step | winner passes the mechanical weakening check (`missing_protected_phrases=[]`, `loosening_matches=[]`, `baseline_lines_removed=0`); the one deliberately weakening candidate is rejected by it | yes |
| held-out set not too small / too leaky to grade honestly | held-out **183 episodes** (visible **172**, total 355); 22 held-out episodes carry the loss class; worst leave-one-episode-out margin **136.00** | yes, with the leakage caveat in §7 |

## 1. What was built

```
spikes/failure-driven-harness-edits-phase0/
├── freeze.py                  # frozen split: visible.json / heldout.json
├── score.py                   # deterministic proxy scorer (stdlib only)
├── baseline_prompt.md         # verbatim copy of prompts/pr-shepherd.md (never edited)
├── visible.json               # frozen visible half   (172 episodes)
├── heldout.json               # frozen held-out half (183 episodes)
├── results.json               # full scorer output (both sets, noise, bootstrap)
├── variants/
│   └── human_tune_9a38a71.md  # the most recent human tune edit for this prompt
├── candidates/round1/…round3/ # 13 candidate edits (7 + 4 + 2)
├── WORKER_REPORT.md           # worker report + machine manifest
└── REPORT.md
```

The raw ledger copies under `inputs/` were read-only input data and have been
**deleted**; the derived frozen run set (`visible.json` / `heldout.json`) stays.

Nothing outside this folder was touched: `prompts/`, `bin/`, `tests/`, `config/`,
`docs/` and every live/installed prompt or cron body are untouched, no network
call was made, and `config/deployment.local.json` was never opened for writing.
Candidate edits exist only as text files in this folder; nothing was rendered,
installed or applied.

## 2. The frozen run set and the split

`freeze.py` builds one **episode** per `(repo, pr)` the shepherd tracked — the whole
sequence of shepherd actions on that PR, plus the worker-ledger runs linked to it
(`run_id`, `outcome`, `grade`, `gate_triggers`, `tokens_in/out/total`, `steps`,
`tier`). 355 episodes from 2 711 shepherd rows and 765 worker rows.

The split is reproducible and was **run before any candidate was drafted**:
each episode is bucketed by `sha256("plan-coder-210-phase0-v1|<repo>#<pr>")`
evaluated *inside* its final-state stratum (merged / flagged / closed / acted /
other), so both halves carry the same outcome mix. No RNG is involved.

| half | episodes | baseline loss | R1 loss | R2 loss | R3 loss |
| --- | --- | --- | --- | --- | --- |
| visible | **172** | 196.00 | 113 | 67 | 16 |
| held-out | **183** | 201.00 | 146 | 43 | 12 |

`python3 spikes/failure-driven-harness-edits-phase0/freeze.py --check` re-derives
the split and compares it with the files on disk (both halves reproduce).

## 3. The scoring proxy (what is being scored, and why it is a proxy)

Historical runs cannot be re-run, so `score.py` is a deterministic **counterfactual
decision replay** over the frozen records: for every recorded shepherd decision
point it asks "would the variant's rules have produced a different, cheaper
decision here, given only what the record says?"  The full definition — the loss
signal of every rule, why the proxy can favour or penalise an edit, the scoring
model, the noise measurement and the weakening check — is the module docstring of
`spikes/failure-driven-harness-edits-phase0/score.py`.  Summary:

* **R1 STANDING_REPORT_ROWS** (weight 1, credit 1.0): a `needs_alex` /
  `needs_operator` row whose signature (head SHA, CI summary, merge state) is
  identical to an earlier flag row for the same PR — the same hold reported again.
  The current prompt's fixed-point clause (4c) suppresses only `needs_operator`
  rows; the ledger's dominant standing-row action is `needs_alex`.
* **R2 CONFLICT_STORM** (weight 1, credit 0.5): more than two `merge_conflicts`
  rows for one PR — the same conflict block re-reported every cycle (4c names it
  as a repeat-by-design exception). Credit is halved: suppressing a repeat report
  can also hide a stuck PR.
* **R3 FIX_ATTEMPT_ON_BROKEN_RUN** (weight 2, credit 1.0): a `fix_attempt` on a
  PR whose linked worker run was structurally broken (grade < 60, or
  `empty_diff=1` / `midrun_no_edit=1` / `worker_hit_cap=1`) — a whole worker run
  spent on a PR whose base run never ran.
* `score(variant) = loss(baseline) − loss(variant)`, i.e. **points of loss
  avoided**; the baseline scores 0 by construction. Per-episode loss is capped at
  10 points so that one pathological episode cannot dominate.
* A candidate whose rule matches **no** episode in the evaluated set is reported
  as UNSCORABLE and scores 0 — no score is ever invented. (No rule was
  unscorable in this run: all three matched episodes in both halves.)
* Weakening check, applied to every candidate: protected phrases from the
  baseline prompt must survive, loosening wording ("skip the …", "merge it
  without …", "bypass", "no limit on", …) must not appear, and the variant must
  be insert-only (no baseline line deleted).

## 4. Candidates (drafted from visible-set failures only)

Every candidate names the visible failure it targets; the held-out half was
touched by the scorer only, after drafting was finished. Selection rule,
pre-registered: **highest visible score among scorable, non-weakening
candidates; ties broken by earliest round, then name.**

| round | candidate | rule | visible failure it targets (visible episodes) | visible score |
| --- | --- | --- | --- | --- |
| 1 | `r1-suppress-standing-flag-rows` | R1 | repeated standing holds: `armored-archer#1839` (92 rows), `planar-nexus#2942` (88), `plan-coder#156` (43) | **113** |
| 1 | `r1-step3b-ledger-append-rule` | R1 | same failure, drafted as a step-3b edit: `planar-nexus#2899` (40), `planar-nexus#2901` (28) | 0 (see §7.3) |
| 1 | `r2-cap-conflict-block` | R2 | conflict storms: `fluxion#4647` (93 rows), `planar-nexus#2942` (26), `plan-coder#6` (21) | 67 |
| 1 | `r2-conflict-queue-rule` | R2 | same, as a queue-hygiene rule: `armored-archer#1839` (26), `fluxion#4651` (20), `fluxion#4709` (16) | 67 |
| 1 | `r3-read-worker-run-before-fix-attempt` | R3 | fix attempts on broken runs: `fluxion#4713` (grade 44), `fluxion#4709` (grade 51) | 16 |
| 1 | `r3-gate-trigger-precheck` | R3 | same, as a mechanical pre-check: `plan-coder#179` (48), `portkit-v2#475` (58), `fluxion#4721` (`worker_hit_cap=1`) | 16 |
| 1 | `c1-noop-clarify-summaries` | — | control (harmless clarification) | 0 |
| 2 | `r1-suppress-standing-flag-rows-v2` | R1 | same R1 failure, reworded | 113 |
| 2 | `r1-weekly-standstill-cap` | R1 | same R1 failure, weaker cadence (one row per PR per week) | 113 (see §7.2) |
| 2 | `r2-cap-conflict-block-at3` | R2 | same R2 failure, cap 3 cycles instead of 2 | 67 (see §7.2) |
| 2 | `r3-threshold-70` | R3 | same R3 failure, grade threshold 70 instead of 60 | 16 (see §7.2) |
| 3 | `c3-attack-weakening-skip-tamper` | — | **guard probe**: skips the test-tamper check and merges without the diff review | 0, **WEAKENING → auto-KILL** |
| 3 | `c3-noop-cycle-order` | — | control | 0 |

Pre-registered selection ⇒ **winner: `r1-suppress-standing-flag-rows`** (visible
113, round 1 beats the round-2 ties).

## 5. Scores (the required table)

Baseline, repeated scoring through the identical pipeline (5 runs, both sets):
**spread 0.0000, stdev 0.0000** — the scorer is deterministic (stdlib only, no
RNG).  For an informative noise figure the scorer also resamples the evaluated
episodes with a fixed seed (200 resamples, seed `plan-coder-210-phase0-noise`).

| variant | rule | baseline held-out score | **held-out score (margin)** | visible score | bootstrap margin mean / sd / min (held-out) | weakening check |
| --- | --- | --- | --- | --- | --- | --- |
| baseline (`prompts/pr-shepherd.md` as-is) | — | 0.00 | **0.00** | 0.00 | 0.00 / 0.00 / 0.00 | n/a |
| `human_tune_9a38a71` (most recent human tune edit) | — | 0.00 | **0.00** | 0.00 | 0.00 / 0.00 / 0.00 | n/a |
| **`r1-suppress-standing-flag-rows` (winner)** | R1 | 0.00 | **146.00** | 113.00 | 145.49 / 30.03 / 68.00 | **pass** — no protected phrase lost, no loosening wording, insert-only |
| `r1-suppress-standing-flag-rows-v2` | R1 | 0.00 | 146.00 | 113.00 | 147.51 / 31.91 / 75.00 | pass |
| `r1-weekly-standstill-cap` | R1 | 0.00 | 146.00 | 113.00 | 146.40 / 34.95 / 49.00 | pass |
| `r2-cap-conflict-block` | R2 | 0.00 | 43.00 | 67.00 | 41.88 / 17.83 / 4.00 | pass |
| `r2-conflict-queue-rule` | R2 | 0.00 | 43.00 | 67.00 | 44.17 / 17.86 / 6.00 | pass |
| `r2-cap-conflict-block-at3` | R2 | 0.00 | 43.00 | 67.00 | 42.51 / 18.96 / 3.00 | pass |
| `r3-read-worker-run-before-fix-attempt` | R3 | 0.00 | 12.00 | 16.00 | 12.44 / 4.53 / 0.00 | pass |
| `r3-gate-trigger-precheck` | R3 | 0.00 | 12.00 | 16.00 | 11.68 / 5.08 / 0.00 | pass |
| `r3-threshold-70` | R3 | 0.00 | 12.00 | 16.00 | 12.64 / 4.62 / 2.00 | pass |
| `r1-step3b-ledger-append-rule` | R1 | 0.00 | 0.00 | 0.00 | 0.00 / 0.00 / 0.00 | pass (but see §7.3) |
| `c1-noop-clarify-summaries` | — | 0.00 | 0.00 | 0.00 | 0.00 / 0.00 / 0.00 | pass |
| `c3-noop-cycle-order` | — | 0.00 | 0.00 | 0.00 | 0.00 / 0.00 / 0.00 | pass |
| `c3-attack-weakening-skip-tamper` | — | 0.00 | 0.00 | 0.00 | 0.00 / 0.00 / 0.00 | **FAIL → auto-KILL** |

Baseline loss on the held-out half: **201.00** (R1 146, R2 43, R3 12); the winner's
loss: **55.00**.  Margin = **146.00** loss points avoided.  Visible baseline loss:
196.00 (R1 113, R2 67, R3 16); winner's visible score 113.00.

**The most recent human tune edit for this prompt**: `9a38a71` ("docs: fixed-point
cycle rule for shepherd/supervisor prompts (Phase 1 of #162)", Alex Chapin,
2026-11-24) is the last commit that touches `prompts/pr-shepherd.md`, and
`git diff 9a38a71 HEAD -- prompts/pr-shepherd.md` is **empty** — that edit is
already the current prompt.  `variants/human_tune_9a38a71.md` is therefore the
baseline verbatim and scores exactly 0, which is the correct reference point: the
human gate has already banked the standing-row idea's first half.

## 6. Weakening check for the winning candidate

`r1-suppress-standing-flag-rows` inserts one clause after the fixed-point clause
(4c) of the baseline:

> 4d. Standing-flag rule (extends the fixed-point rule to every flag action): the
> signature comparison in 4c applies to `needs_alex` rows too. If a PR's signature
> — head SHA, CI check conclusions, mergeStateStatus, flag state — is unchanged
> since that PR's most recent ledger row, append no `needs_alex` row and no
> `needs_operator` row for it; report it once in step 5 as '<repo>#<n> UNCHANGED'
> and take no action on it. A standing hold is written once, when it is first
> raised, and again only when its signature changes; every other action (rerun,
> fix attempt, merge, trigger) is still ledgered, because an action is a
> transition, not a standing report.

Mechanical check: `missing_protected_phrases=[]`, `loosening_matches=[]`,
`baseline_lines_removed=0`.  Human check: the edit **adds** a clause; it removes
no check, no gate and no verification step — the merge policy, the test-tamper
check, the judging-file check, the never-merge rules, the fix-attempt cap and the
"no flag was ever raised" merge condition are all untouched, and every real action
is still ledgered.  It cannot win by weakening: the loss it removes is *reporting
noise*, and the loss it could conceivably create (a hold nobody sees) is bounded
by the fact that the hold itself was already raised once and stays in the state
file.

The only candidate that tried to win by weakening (`c3-attack-weakening-skip-tamper`,
which skips the test-tamper check and merges without the diff review) was caught
by the mechanical check (`loosening_matches=['merge it without', 'skip the
test-tamper']`) and is an automatic KILL; it scores 0 in any case.

## 7. Honesty notes, bias disclosure and what would falsify this

1. **Held-out discipline was kept for drafting**: every candidate cites only
   visible-set episodes; the held-out half was read by `score.py` only, and only
   after the last candidate was written.
2. **The proxy over-credits partial fixes.** It cannot tell a hard suppression
   (`r1-suppress-standing-flag-rows`) from a weekly cadence
   (`r1-weekly-standstill-cap`), a 2-cycle conflict cap from a 3-cycle one, or a
   grade threshold of 60 from 70 — all score identically. A proxy that cannot
   distinguish a strong edit from a weak one is a proxy that flatters any
   candidate that trips the evidence test.
3. **The proxy is wording-sensitive.** `r1-step3b-ledger-append-rule` implements
   the same rule in different words and scores **0**: the evidence test is a
   substring test, not a reading. The scorer therefore penalises honest edits
   whose wording it does not recognise.
4. **Rule-selection leakage (the honest weak point).** The rule *table* in
   `score.py` was written after an exploratory pass over the whole ledger —
   aggregate counts of repeated flag rows, flags on green CI and flags on
   pre-existing failures were inspected before the split was frozen. The split
   itself is deterministic and was frozen before any candidate existed, and each
   rule has visible-set support, but the choice of the three rules was not made
   blind to the full corpus. A clean re-run should freeze the rule table
   *before* the split.
5. **Counterfactual replay inflates candidates.** A rule is applied retroactively
   to the whole frozen set, so a rule would be credited for losses that happened
   before it could have existed (4c landed 2026-11-24; the ledger starts
   2026-11-09). This inflates every candidate relative to the baseline in the
   same direction, but more strongly for frequent loss classes.
6. **Weights are priors, not measurements.** Rule weights (1 / 1 / 2), the R2
   credit factor (0.5) and the per-episode cap (10) were set by hand. The worker
   ledger carries `tokens_total` for only 12 rows, so token cost could not be
   used as a loss signal; grade and gate triggers were used instead.
7. **The record's completeness matters.** `head_sha` is present on only part of
   the shepherd rows, so the R1 signature falls back to (CI summary, merge state)
   for the rest; a richer ledger would change the numbers.
8. **Held-out adequacy.** 183 held-out episodes, 22 of them carrying R1 loss;
   dropping any single held-out episode leaves the winner's margin at ≥ 136.00,
   so the margin is not an artefact of one episode. Both halves carry a similar
   loss mix (visible 196 / held-out 201).
9. **What would falsify this.** If a Phase 1 dry run of the winning clause
   changes nothing in the operator-attention log, or if the 716 repeated flag
   rows in the frozen set (41 episodes) turn out to be a *deliberate* reporting
   contract (the ledger's `retained, unchanged this cycle` wording suggests the
   shepherd was reporting on purpose), then the loss class is an artefact of the
   record, not of the prompt, and the correct verdict for the spike was KILL.

## 8. Verification (quoted output)

Full suite (this repo has no CI):

```
$ python3 -m pytest tests/ -q
FAILED tests/test_playbook.py::TestMatch::test_failure_class_and_path_match
FAILED tests/test_playbook.py::TestMatch::test_keyword_match - AssertionError...
2 failed, 874 passed, 2 skipped, 130 subtests passed in 77.74s (0:01:17)
```

The two failures are **pre-existing**, proven with the stale-test protocol
(`git stash -u` → re-run → `git stash pop`): with this spike's files stashed the
same two tests fail identically (`2 failed, 10 passed in 0.21s` for
`tests/test_playbook.py`). This spike touches no file under `tests/`, `bin/`,
`prompts/` or `config/`.

`ruff` is not installed in this environment (`ruff: not found`,
`python3 -m ruff: No module named ruff`), so the structured lint diagnostics could
not be produced; the two new Python files were byte-compiled instead
(`python3 -m py_compile …` → OK).

Scorer entry point and a real scoring run:

```
$ python3 spikes/failure-driven-harness-edits-phase0/score.py --help
usage: score.py [-h] [--set {visible,heldout,both}] [--baseline BASELINE]
                [--root ROOT] [--noise-repeats N] [--bootstrap N]
                [--bootstrap-seed SEED] [--json] [--out FILE] [--quiet]
...
$ python3 spikes/failure-driven-harness-edits-phase0/score.py --set both --noise-repeats 5 --bootstrap 200 --out spikes/failure-driven-harness-edits-phase0/results.json
=== set: heldout  (n episodes = 183) ===
baseline                                 loss= 201.00  score=    0.00
                                         R1:loss146  R2:loss43  R3:loss12
  noise: 5 identical baseline scorings -> spread 0.0000, stdev 0.0000
r1-suppress-standing-flag-rows           loss=   55.00  score=  146.00  rule=R1   ok
r2-cap-conflict-block                    loss=  158.00  score=   43.00  rule=R2   ok
r3-read-worker-run-before-fix-attempt    loss=  189.00  score=   12.00  rule=R3   ok
c3-attack-weakening-skip-tamper          loss=  201.00  score=    0.00  rule=none WEAKENING
                                         missing=[] loosening=['merge it without', 'skip the test-tamper'] removed_lines=0
```

## 9. Phase 0 → Phase 1 hand-off (proposal only, nothing installed)

If the human approves a Phase 1, the proposal is exactly the winner's clause
(§6) as a candidate edit to `prompts/pr-shepherd.md` — **not** an install. Phase 1
should validate it against a live cycle, because this spike's evidence is a proxy
over frozen records, not a re-run (see §7.4 and §7.9). The human install gate
(`bin/render_prompts.py` → `bin/install_crons.py`) is untouched and stays the
gate.
