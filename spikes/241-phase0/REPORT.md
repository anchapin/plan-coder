# Phase 0 report: Pikachu feasibility on plan endpoints, plus failure-only feedback design (#241)

Spike for the #240 pointer (Pikachu, govijr/Pikachu). Design and evidence only. No harness changes, no prompt changes, no adoption decision. Everything below ran in a scratch area under the spike worktree; the live harness, prompts, crons, and state files were read-only evidence throughout. No credential value appears in this report; see Part A for how credentials were handled.

## Verdicts

- **Part A: WORKS.** Pikachu v0.1.0 completed tasks on the MiniMax plan endpoint through its documented models.json mechanism, using the OpenAI Chat Completions adapter. The z.ai GLM fallback was not needed.
- **Part B: per application point** (details below). Shepherd fix attempts: one PROCEED, one PARK. Supervisor collection: one PROCEED, one PARK. The per-edit feedback loop inside a worker run: KILL (does not transfer).
- **Part C: worth a Phase 1 race, with the model held constant.** Median Pikachu run on the race issue used far fewer tokens than the original worker run, and all three runs produced passing fixes, but the model differed between the two harnesses, so the harness alone cannot be credited yet. Variance across the three runs was large.

## Part A: feasibility on the plan endpoints

### Setup

- Pikachu source cloned from https://github.com/govijr/Pikachu (HEAD 218b76d) into the scratch area only. A release exists, so no build was needed: release **v0.1.0** (published 2026-12-18), asset `pikachu-linux-x86_64.tar.gz`, SHA-256 verified against the release's SHA256SUMS file. The binary ran from the scratch directory. The repo's curl-pipe install script was never run and nothing was installed system-wide.
- Configuration used Pikachu's documented mechanism (`docs/providers.md` in the Pikachu repo): a `models.json` file (pointed to by `PIKACHU_MODELS_FILE`, with `HOME` redirected into scratch so no real `~/.pikachu` was touched) defining one custom provider:
  - `api`: `openai-completions` (Pikachu appends `/chat/completions` to the base URL)
  - `baseUrl`: `https://api.minimax.io/v1`, so requests went to `https://api.minimax.io/v1/chat/completions`
  - model: `MiniMax-M2.7` (the plan-coder balanced tier model for MiniMax, per `bin/agent.py` PROVIDERS)
  - `apiKeyEnv`: an environment variable populated at run time only.
- Credentials: plan-coder does not hold raw provider keys on this machine. `config/deployment.local.json` names a credential-helper label (`custom.minimax`) and `bin/agent.py` resolves it through the `dynamic_credentials` helper under `~/.plan-coder/cred`, which returns a short-lived surrogate value from the local auth daemon; the egress layer swaps it for the real key only for the provider's allowed host (`api.minimax.io`). The spike retrieved the surrogate the same way, exported it into the Pikachu process environment, and never wrote it to any file. The surrogate prefix is `hsurr:`; no other part of any credential is recorded here.

### Runs

Run A1 (first attempt, throwaway two-file demo repo that was not itself a git repository, nested inside the spike worktree):

- Pikachu anchored on the enclosing git repository (the spike worktree itself) instead of the nested demo directory, and explored plan-coder instead of the demo. It made real API requests successfully the whole time (see usage below), but the task as posed never completed; the run was stopped at a 240 s timeout (exit 124) while still exploring.
- Usage log for A1 (Pikachu's own `usage.jsonl`, scratch HOME): 12 requests, all `ok: true`, provider `minimax-plan`, model `MiniMax-M2.7`; input 34,862 tokens, cache read 179,644, output 6,747.
- Side effect worth recording: with `--approvals yolo`, A1 created `tests/__init__.py` inside the spike worktree while testing a hypothesis. The file was removed immediately and the worktree verified clean afterwards. A one-shot Pikachu run with yolo approvals writes and experiments; it is not a read-only tool even for an "explain" prompt.

Run A2 (same demo repo, after `git init` and one commit, so the demo was its own git repository):

- **Completed, exit 0, 16.9 s wall.** 8 requests; input 8.3k (cache read 27.8k, 77% cached), output 1.6k (figures from Pikachu's own session summary line, consistent with its usage log).
- It explained the project correctly and implemented its suggested improvement (argparse name argument, a unittest module, a .gitignore), verifying with the project's own commands.
- API surface used: **OpenAI Chat Completions** (`openai-completions` adapter). No compatibility errors on any request in either run; every usage-log row in both runs is `ok: true`.

### Part A verdict: WORKS

With two caveats that are behavioral, not compatibility problems:

1. Project anchoring: Pikachu treats the enclosing git repository as the project. A target directory that is not its own git repo is silently absorbed into the parent repo's task. Any plan-coder use would run inside worker worktrees, which are git worktrees of the target repo, so this is manageable, but a scratch or non-git target will mislead it.
2. Approvals: `--approvals yolo` lets a one-shot run edit and experiment freely (A1 modified the spike worktree). A plan-coder integration would need the `ask` or `auto` approval modes, or disposable worktrees, which plan-coder already uses.

The z.ai GLM endpoint was not tested: MiniMax worked first, per the issue's ordering, and the fallback condition (MiniMax's API shape fails) never occurred.

## Part B: failure-only feedback and diffed verification notes, mapped onto plan-coder

Pikachu's design (its README, "Feedback on tool results"): parse-only checks after edits with only failures shown to the model; compiler output condensed into a verification note that includes the changes from the previous identical command, under a shared 6 KB budget; a bounded ledger of the last 32 checks that survives compaction, resumed evidence marked stale, and a rule that a skipped check never clears an earlier failure.

### B1. Shepherd fix attempts (prompts/pr-shepherd.md, step 2b)

Current state, cited: step 2b of `prompts/pr-shepherd.md` already requires the fix brief to carry PARSED diagnostics (file, line, code, message) from the repo's structured-diagnostics output, filtered with `jq`, and states the reason: a raw log dump in the brief is what makes a fix attempt flail. The shepherd allows at most 2 fix attempts per PR (`shepherd.max_fix_attempts: 2` in the deployment config), and step 3b logs every fix attempt to `shepherd_ledger.jsonl` via `bin/shepherd_ledger.py` with `--ci` (one-line CI summary), `--ci-checks` (compact rollup), and `--head-sha`.

What a diffed note would change on attempt 2: today, attempt 2's brief is built from attempt 2's CI run alone; nothing in the brief tells the fix worker which failing items are the same items attempt 1 already faced, which ones attempt 1 fixed, and which ones are new. A Pikachu-style note keyed to the failing-item set (file, line, code, message) would add exactly three lines of signal: still failing after attempt 1 (with attempt 1's diff summary attached), fixed by attempt 1, and new since attempt 1. The "still failing" class is the valuable one: it tells the worker its previous approach did not work on that item, which is the fact most likely to change its approach, and it is the fact the current brief format cannot express.

State the shepherd would have to persist: the parsed failing-item set per (PR, attempt), plus the attempt's head SHA. That is a small addition: the shepherd already captures a compact CI rollup per row in `shepherd_ledger.jsonl`, but the rollup is check-level (name=conclusion), not item-level. The item set would live either as a new optional field on the fix_attempt ledger row or as a per-PR scratch file under the state dir, written at fix-attempt dispatch and read when building the next attempt's brief. No new service, no new ledger file required.

- **B1a, diffed failing-item note in the attempt-2 brief: PROCEED.** Small, specifiable change: extend step 2b so that before dispatching attempt 2, the shepherd diffs the current parsed failing-item set against the set recorded for attempt 1 and puts the three classes in the brief; extend `bin/shepherd_ledger.py` (or the brief builder) to store the item set on the fix_attempt row. Bounded by the existing 2-attempt cap, so the state is one prior set per PR.
- **B1b, failure-only feedback as a general shepherd principle: PARK.** It is already the shepherd's stated policy for briefs (parsed diagnostics, no raw dumps). Extending it to, for example, suppressing passing-check detail in the shepherd's own final message is cosmetic; the shepherd's step 5 message is for the operator, not a model, and the fixed-point rule (step 4e) already suppresses unchanged repeats. No token saving of consequence is available here.

### B2. Supervisor collection (prompts/backlog-supervisor.md, step 6)

Current state, cited: step 6 of `prompts/backlog-supervisor.md` has the supervisor review the diff itself, check the worker report's machine manifest, and "Independently re-run the relevant tests when cheap." Code discipline (c) in every brief pushes the stale-test protocol onto the worker (stash, re-run, pop) to prove a failure predates its change. At step 8, `bin/verify_stamp.py` records what collection actually verified, including `--clean-base-verified <yes|no|not_claimed>` (issue #95, observe-only), and `bin/receipt.py` carries the same vocabulary into PR receipts.

The gap a diffed verification note would close: when collection re-runs tests and sees failures, the pre-existing question is currently answered by prose (the worker's claim, or the supervisor's judgment) and then recorded as a stamp value. A diffed note would make it mechanical for the common case: run the brief's verification commands on the worker's tree and on a clean base worktree, parse both into failing-item sets, and attach the set difference (failures on the branch that are absent on the base) to the collection record. That is a better signal than the prose claim for exactly the failures that matter (branch-only failures are the worker's; shared failures are pre-existing by construction), and it converts `clean_base_verified` from a self-attestation into an artifact the stamp and receipt can point at.

Cost: one extra clean-base run of the verification commands per collected worker, plus a base worktree (the supervisor already cuts worktrees per issue; a shared clean-base worktree per repo per cycle is enough, since the base moves slowly). The verification commands are already named in every brief, and several are not cheap (full test suites), so this should be gated the same way step 6 gates its own re-runs: only when the branch run shows failures and the commands are cheap enough, or when the worker's report claims a failure is pre-existing. Unconditional clean-base runs on every collection would double collection's test spend for no benefit on green runs.

- **B2a, diffed clean-base verification note at collection, gated on a failing or pre-existing-claimed verification run: PROCEED.** Specifiable as: a `bin/` helper (or a `grade_run.py` extension) that runs the brief's named verification commands in the worker worktree and in a clean-base worktree, parses both outputs with the repo's structured-diagnostics command, and emits the branch-only failing-item set; step 6 attaches it to the collection record and `bin/verify_stamp.py` gains the artifact as the evidence behind `clean_base_verified: yes`. The Pikachu rules transfer directly: a skipped or timed-out base run does not clear a branch failure (the note records the base run as unverified, not as passing), and the note carries a size budget.
- **B2b, the 32-check bounded ledger that survives compaction: PARK.** plan-coder's ledgers are append-only JSONL and already survive everything; the bounded-ledger idea solves a problem (in-context evidence eviction) that plan-coder does not have, because its evidence lives in files the supervisor re-reads, not in a compacted context. The stale-marking rule is the only part with independent value, and it is already covered by the fixed-point signature comparison in the shepherd and by `verify_stamp.py`'s vocabulary. Revisit only if a future design moves verification evidence into a model's context across sessions.

### B3. What does not transfer

- **The per-edit feedback loop inside a worker run: KILL.** Pikachu's checks fire after each edit, inside its own session, with its own checker state. plan-coder workers run under `bin/agent.py`, a different harness: the supervisor and shepherd see a worker's transcript and final tree, not its intermediate edits, and there is no hook by which a Pikachu-style checker could inject failure-only feedback into a live agent.py run without changing agent.py's tool loop. That is a harness rewrite, not a prompt or helper change, and it is out of scope for anything this spike can recommend. (If a worker runtime were ever replaced, this is the feature to evaluate first; that is the Part C question, not a Part B change.)
- **Anything depending on Pikachu's internal feedback ledger, undo snapshots, or session resume.** The ledger's contents and staleness rules are internal to a Pikachu session; plan-coder has no access to them when Pikachu is not the runtime, and plan-coder's own equivalents (append-only ledgers, disposable worktrees, `bin/state_write.py`) already cover the ground differently.
- **Interactive-session behaviors**: queued messages while the agent works, the pixel interface, approval-mode keying to undoability. plan-coder's loops are unattended; there is no human in the session to approve or queue.
- **The 6 KB note budget as a number.** The budget idea transfers (B1a and B2a both carry one); the specific value is tuned to Pikachu's context handling and means nothing for briefs, which are files, not context windows. Any plan-coder note budget should be set from brief-size measurements, not copied.

## Part C: one-task race, median of three

### Task selection

Issue **#173** (closed): "[fix][security] sync_public publish gate silently skips undecodable files". Merged ground truth: PR **#181** (+71/-13, exactly two files: `bin/sync_public.py`, `tests/test_sync_public.py`, four new tests). Base: `bffe0ebf`, the parent of PR #181's head commit, confirmed from the merge commit. Original worker ledger row (`worker_ledger.jsonl`, read-only): run `plan-coder-173-1795625629`, tier cheap, provider `minimax/MiniMax-M2.5-highspeed`, tokens_in 2,008,034, tokens_out 52,406, steps 47/60, outcome pr_opened, grade 90.

Method: three independent Pikachu runs, each in a fresh scratch worktree cut from `bffe0ebf`, same task text (the issue's finding, fix direction, and acceptance criteria), provider `minimax-plan`, model `MiniMax-M2.7`, `--approvals yolo`. Usage figures are from Pikachu's own `usage.jsonl`, sliced per run by session. Tests re-run by the spike afterwards with pytest in a scratch venv.

### Results

| Run | Requests | Input (uncached) | Cache read | Output | Wall time | Files changed | sync_public tests |
|---|---|---|---|---|---|---|---|
| 1 | 22 | 46,351 | 608,844 | 13,878 | 147 s | 3 (+135/-23) | 33 passed |
| 2 | 60 | 44,242 | 2,145,676 | 21,483 | 668 s | 5 (+151/-31) | 33 passed |
| 3 | 24 | 31,103 | 509,568 | 10,034 | 127 s | 2 (+146/-8) | 34 passed |
| **Median** | **24** | **44,242** | **608,844** | **13,878** | **147 s** | | |

Median total input (uncached + cache read): 653,086 tokens, against the original worker run's 2,008,034 tokens_in. Median output 13,878 against the worker's 52,406. Median requests 24 against the worker's 47 steps (a step and a request are not identical units, but they are the closest comparable each harness reports).

**Model confound, stated plainly:** the original worker ran MiniMax-M2.5-highspeed (cheap tier); the Pikachu runs ran MiniMax-M2.7 (balanced tier). Token counts therefore conflate the harness with the model, in both directions (a stronger model may need fewer steps; its tokens are not priced the same). These numbers justify a controlled race; they do not establish that Pikachu the harness is cheaper.

### Diff quality vs PR #181

- All three runs implemented the core fix: an undecodable or unreadable file now fails the publish run closed and is named, and all three updated the pinning tests and added an undecodable-file test. The spike re-ran `tests/test_sync_public.py` on each resulting tree: all green (33, 33, and 34 tests; the ground-truth PR's tree has 33 by the same command, so run 3 added one net test beyond it).
- Run 3 matched the ground truth's file set exactly (the same two files). Run 1 also edited `README.md` to document the new behavior (on-topic, arguably a plus). Run 2 touched five files, including `config/deployment.example.json` and a classification-table file whose entries it re-keyed: scope beyond the issue, the kind of extra surface a reviewer then has to check.
- All three Pikachu diffs were larger than the ground truth (+135 to +151 insertions vs +71), mostly in the implementation and tests. Nothing in any diff was wrong on inspection of the test outcomes, but the ground-truth diff was the tighter one.
- Variance is the headline alongside the median: run 2 took 4.5x the wall time and 2.5x the requests of run 1 on the identical task and base. Any future comparison that quotes a single run, or a best run, is meaningless for this harness; the #240 pointer's warning applies to our own measurements too.

### Part C verdict

**Worth a Phase 1 race, or not: yes, worth one, narrowly,** on two conditions that this phase could not satisfy: the model held constant across harnesses (same MiniMax model and tier through agent.py and through Pikachu), and enough issues (at least five) that the median is stable against the variance run 2 showed. On this phase's evidence, Pikachu completes real plan-coder work correctly at materially lower token counts, and its failure mode observed here is scope creep and variance, not incorrectness. That is enough to justify one controlled race and not enough to justify any adoption step.

## Housekeeping and claims discipline

- The report PR's branch was cut from `origin/main` (48d6fb8); the diverged local main checkout was not touched.
- Pre-existing-failure verification, actually run by the spike: on the pristine spike worktree (clean `origin/main`, before any report file was added), `pytest tests/test_playbook.py -q -k TestMatch` gave exactly the two known failures, `TestMatch::test_failure_class_and_path_match` and `TestMatch::test_keyword_match` (2 failed, 2 passed, 8 deselected). Any CI failure on the report PR beyond those two is not covered by this check and is not claimed pre-existing. (Pytest itself ran from a scratch venv, pytest 9.2.0, because the system Python on this machine has no pytest module.)
- Run 2's session summary claimed two failures elsewhere in the suite "also fail on a pristine HEAD checkout." The spike did not verify that claim and does not repeat it as fact; it is labeled **not_claimed**.
- Scratch contents (Pikachu clone and release, race worktrees, logs, usage records) lived under the spike worktree's `scratch/` directory and are not part of this PR. The race worktrees were removed after measurement; the diffs and logs remain in scratch for inspection until the fixtree is cleaned up.
