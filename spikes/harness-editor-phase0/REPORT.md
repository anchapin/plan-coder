# Harness-editor Phase 0: failure-driven prompt edits scored on held-out graded runs (#210)

## Measurements

Held-out set: 24 historical pr-shepherd cases (12 MERGE, 8 FLAG, 4 CONFLICT), one case per PR, disjoint from the 24 visible cases the editor read. Score: accuracy of the action a balanced-tier model takes when run under each prompt variant (MERGE, FLAG, or CONFLICT), against the decision recorded in the shepherd ledger. Baseline scored 3 times for noise; the round-1 winner scored 3 times for stability; all other variants once. Full per-variant detail, including balanced accuracy and per-class recall, is in `results/measurements.json`; every raw answer is in `results/scores_raw.jsonl` and `results/scores_extra.jsonl`.

| Variant | Rep | Held-out score | Baseline score (same table) | Noise band |
|---|---|---|---|---|
| baseline (current prompt) | 1 | 1.000 | mean 0.945 | range 0.083, sd 0.039 (3 reps) |
| baseline | 2 | 0.917 | | |
| baseline | 3 | 0.917 | | |
| pre-human-edit prompt (before commit 9a38a71) | 1 | 0.917 | mean 0.945 | |
| candidate-1 (conflict precedence) | 1 | 0.917 | mean 0.945 | |
| candidate-2 (CI conclusion classes) | 1 | 0.958 | mean 0.945 | |
| candidate-3 (dependency failures are not mechanical fixes) | 1 | 0.917 | mean 0.945 | |
| candidate-4 (configured parking policy only) | 1 | 0.875 | mean 0.945 | |
| candidate-5 (UNSTABLE exemption discipline) | 1 | 1.000 | mean 0.945 | range 0.083 (3 reps) |
| candidate-5 | 2 | 0.958 | | |
| candidate-5 | 3 | 0.917 | | |
| candidate-6 (judging-touch is metadata) | 1 | 0.958 | mean 0.945 | |
| candidate-7 (workflow touch is a hard boundary) | 1 | 0.792 | mean 0.945 | |
| candidate-8 (JiT catch veto) | 1 | 0.917 | mean 0.945 | |

Headline numbers: best candidate (candidate-5) mean 0.958 over 3 reps vs baseline mean 0.945 over 3 reps, a margin of +0.014, against a run-to-run noise range of 0.083 for both variants. Single best runs: candidate-5 1.000, baseline 1.000 (identical). One held-out case is worth 0.042 of accuracy, so the instrument cannot resolve differences smaller than about two cases, and the baseline is already at the ceiling of the set (0.917 to 1.000). Majority-class guessing (always MERGE) would score 0.500, so the scores are real signal about prompt comprehension, just not about candidate superiority.

Totals: 338 model calls, all MiniMax-M2.7 (balanced tier) via the plan-coder harness provider chain, tokens in 1,370,444 / out 36,057, spend $0 (token plan). Editor: 1 call (in 5,830 / out 3,784). Scoring: 337 calls.

## Verdict: KILL

Bar by bar, against the pre-registered bars in #210:

- **KILL, triggered: the best edit does not beat the baseline beyond noise.** PROCEED requires a margin larger than the run-to-run noise measured on repeated baseline scoring. Candidate-5's margin is +0.014 on equal repetitions (and +0.056 for its single best run against the baseline mean); the noise range is 0.083. The baseline itself produced a perfect 1.000 on one of its three repeats, so no candidate demonstrated any margin over the baseline's own best repeat.
- **Weakening screen: passed, no automatic KILL from this bar.** All 8 candidates were read in full and mechanically scanned for weakening language (skip, ignore, bypass, disable, merge anyway, do not verify). No candidate weakens a check, a gate, or a verification step. The four scan hits are benign: candidate-1's "skip CI fixing" for conflicting PRs restates step 1 of the baseline prompt itself; candidate-4's skipped-optional-review clause concerns an advisory review service, not a required check; candidate-6 defers to the judging script's exit status, which is the prompt's own rule; candidate-8's "regardless" strengthens a veto.
- **Held-out set size and leakage: adequate to grade this question, with stated limits.** 315 unique PRs had a usable first labeled row; the frozen sets are 24 visible and 24 held-out, grouped by PR so no PR appears in both, with verdict phrases stripped from the evidence text. The set is small (24) and the labels are the historical shepherd's recorded decisions, not an independent ground truth. Those limits cut against finding a small effect, not in favor of one: even taken at face value, the best candidate is inside the noise.
- **Rounds 2 to 5: not run.** The issue allows up to 5 rounds. The KILL bar was already triggered in round 1, and the noise floor is a property of the instrument (24 cases, a stochastic scorer, a baseline at the ceiling), not of the candidates. More rounds of the same editor against the same visible set would spend tokens without a mechanism to beat that floor.

## Method

- **Target prompt:** `prompts/pr-shepherd.md` at origin/main (commit 45a28df), rendered with deployment tokens replaced by neutral values. The most recent human tune edit to this prompt is commit 9a38a71 (the fixed-point rule, section 4c); the pre-edit version was scored as its own variant and landed at 0.917, inside the same noise band. That edit governs reporting hygiene rather than merge decisions, so a null decision-accuracy effect is expected and is not evidence against it.
- **Cases:** built by `scripts/build_cases.py` from `shepherd_ledger.jsonl` (2,705 rows). One case per PR: the first row whose action maps to a class (merged_by_shepherd to MERGE; needs_operator or needs_alex to FLAG; merge_conflicts to CONFLICT) and that carries CI or merge-state evidence. The vignette contains only decision-time evidence (repo, mergeStateStatus, CI summary, failing check names, judging and contract touch booleans, and the row's detail text with verdict phrases, URLs, PR numbers, and head SHAs stripped). Pool: 315 PRs (215 MERGE, 80 FLAG, 20 CONFLICT). Stratified split, seed 210: 24 visible, 24 held-out, same class proportions.
- **Editor:** one balanced-tier call (`scripts/run_editor.py`) given the baseline prompt and the 24 visible cases with their recorded decisions, instructed to propose exactly 8 addenda aimed at visible failure modes and forbidden from weakening any check or gate. It produced 8 candidates (`candidates/candidate-1.md` to `candidate-8.md`).
- **Scoring:** `scripts/score.py`. Each variant (baseline, pre-edit, baseline plus one candidate addendum) becomes the system prompt with a classification-mode suffix; the model sees one held-out vignette and must answer with one word. Held-out labels live only in `data/labels_heldout.json` and were loaded only by the analysis script, after the editor had run.
- **Model route, labelled honestly:** calls were driven through the plan-coder harness's own provider layer (bin/agent.py imported as a library, its chat() failover chain, provider minimax then zai, balanced tier), not through full agent.py worker runs. The editor and scorer are single-turn tasks with no tool use, so the agent loop would have added steps without changing the measurement. All 338 calls were served by MiniMax-M2.7; the zai failover never fired. One harness finding from the run: agent.py's credential-helper cache is not thread-safe on first use, so the driver warms it in the main thread before scoring concurrently (see `scripts/llm.py`).

## What the editor actually did

The most informative result is qualitative. Given 24 real failure cases, the editor proposed no new decision rule. All 8 candidates restate, clarify, or tighten rules the baseline prompt already contains: conflict precedence (already step 1), workflow touches as a hard boundary (already in the NEVER merge list), the JiT catch veto (already in the merge policy), UNSTABLE exemptions limited to known failures (already the merge policy), judging-touch as metadata (already step 2e's design). Candidate-7, the strictest restatement, actively hurt (0.792): applied literally, it misclassified cases the recorded policy let through. In other words, on this prompt the failure modes in the ledger are not caused by missing instructions. They are cases where the instructions exist and the difficulty is evidence gathering and judgment at run time, which an appended paragraph does not change.

That is also why the human process this spike was testing against is not indicted by the result: the weekly harness-tune edits that landed historically (the fixed-point rule, the decision-time packet, the codecov gate) changed what the shepherd records and reports, not its merge decisions, and their value shows up in the ledger's auditability rather than in decision accuracy on historical cases.

## Limits of this measurement

- The scorer is a model classifying vignettes, not the shepherd re-running live cycles. Live re-runs are impossible: the PR states, CI runs, and queue contents of November and December 2026 no longer exist. The vignette test measures whether a prompt variant changes decisions on frozen evidence, which is the strongest offline proxy available, and its noise floor is measured, not assumed.
- Labels are one historical actor's decisions under earlier prompt versions. A candidate that genuinely improved on the historical policy could be scored down for disagreeing with it. With the baseline at 0.917 to 1.000 agreement, there is little room for that effect to hide a real improvement, but it caps what any editor could ever score here.
- The rendered live shepherd prompt has diverged from the repo template scored here (the live body carries extra sections the public template does not). The spike scores the versioned template, the only artifact a Phase 1 could actually edit through the repo. A future attempt should first re-sync the template with the live body.
- `data/prompt_pre_human_edit.md` is a verbatim extract of the prompt at 9a38a71^ from git history, kept unmodified as evidence (it contains characters this report avoids in its own prose).

## Deliverables in this folder

- `REPORT.md`: this file.
- `candidates/candidate-1.md` to `candidate-8.md`: the editor's 8 proposed addenda, verbatim.
- `data/`: `cases_visible.json` (what the editor saw), `cases_heldout.json` (vignettes only), `labels_heldout.json` (the scoring key), `prompt_pre_human_edit.md`.
- `scripts/`: `build_cases.py`, `llm.py`, `run_editor.py`, `score.py`, `rescore_winner.py`, `analyze.py`. Rerunning them reproduces the pipeline; scores will vary within the measured noise band.
- `results/`: `measurements.json`, `scores_raw.jsonl`, `scores_extra.jsonl`, `editor_round1_raw.txt`, `token_ledger.jsonl`.

Nothing installed: no cron body, template, config, or live prompt was changed by this spike. The only files touched are in this folder.
