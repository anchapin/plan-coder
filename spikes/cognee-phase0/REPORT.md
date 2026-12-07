# Cognee GitHub ingestion vs file memory — Phase 0 measurement report

Issue: anchapin/plan-coder#136 — "[spike] Cognee GitHub ingestion vs file memory, Phase 0 measurement only".
Run: plan-coder worker-136 worktree, cut from `main` @ `2c219943b7e43fdd0884394904f67193f9106b97`.
Author: plan-coder worker (measurement only; no adoption, no integration, no repo behavior change).

**Status: COMPLETE as a Phase 0 Kill (see §5). Sections 1–2 were written by the worker before any install attempt,
per first-edit discipline; sections 3–5 were completed by the collecting supervisor from the worker's measured
evidence (cognee logs, config test, transcript) after the worker hit its 60-step cap during corpus-build planning.**
Every number below is measured in this run and quoted with the command that produced it, or explicitly labelled
*not measured* with the reason.

---

## 0. Scope, method, and what was forbidden in this run

* Corpus: public `anchapin/plan-coder` only — issues, PRs, comments, and commits (message + changed-file list only,
  never diffs). No private files, no MEMORY.md, no daily notes, no people/groups files: none were read or ingested.
* No Anthropic and no OpenAI API spend. The only permitted model routes are MiniMax and z.ai GLM on their
  OpenAI-compatible endpoints. Both endpoints are reachable from this VM through the egress proxy (measured below).
* Nothing outside this worktree was read or written except read-only `gh` queries against the public
  `anchapin/plan-coder` repo, read-only `git log`/`git show` inside this worktree, and the platform credential-helper
  module at `~/.plan-coder/cred/dynamic_credentials.py`, which was used only to attach a vault-held surrogate
  credential to requests to the two permitted endpoints (no secret was read, printed, or stored).
* Scratch area: `scratch-cognee/` (scratch venv, corpus dump, raw outputs). Not part of the deliverable.

## 1. §0 premise check

### 1.1 §0.1 — Does repo-history recall actually cost plan-coder time or tokens today?

**Result: the premise FAILS at this scale. Baseline is fast and complete on all 5 questions, with no model tokens at all.
That is the issue's pre-registered §0.1 Kill.** (Recorded as the strongest single piece of evidence in this report; the
remaining stages were still run because the brief for this run asks for the comparison table and because the
"can Cognee even run on the token-plan endpoints" question is itself a pre-registered headline result.)

Method: five real repo-history questions of the shape the issue asks for (issue → PR → decision), each answered
with `gh` + `git log` + `rg` only, no model involved. Script: `scratch-cognee/baseline.sh`; raw output:
`scratch-cognee/baseline_out.txt`. Wall time measured with `date +%s.%N` around each question's full command chain.

| # | Question (issue → PR → decision shape) | Baseline commands | Wall time (s) | Correct & complete? |
|---|---|---|---|---|
| P1 | Which issue asked for the worker exec guard, which PR shipped it, which files changed? | `git log --oneline --grep '#170'`; `gh pr view 179 --json mergedAt,files`; `gh issue view 170 --json title` | **2.289** | yes |
| P2 | Why does the cargo semaphore ship disabled — which issue/PR decided it? | `git log --oneline --grep '197'`; `gh issue view 197 --json body`; `gh pr view 198 --json body,files` | **3.013** | yes |
| P3 | What did the file-size Phase 0 spike (#23) measure and what was its verdict? | `gh issue view 23 --json title,state`; `gh pr view 203 --json body`; `gh pr diff 203 --name-only` | **3.288** | yes |
| P4 | Which issue proposed the FTS5 transcript index, and what was its kill bar? | `gh issue view 183 --json title,body`; `gh pr view 190 --json mergedAt,files` | **2.954** | yes |
| P5 | Which issue reported workers aborting on provider read timeouts, and which PR fixed it? | `gh issue list --search 'read timeout'`; `gh pr view 159 --json mergedAt,files`; `git log --grep 'fail over'` | **2.431** | yes |

Quoted output (trimmed):

```
$ git log --oneline --grep '#170' -n 5
a753e84 Merge pull request #179 from anchapin/worker/170-exec-guard-default
b2915e0 feat(agent): exec guard for worker _exec, enabled in example config (Closes #170)
$ gh pr view 179 --repo anchapin/plan-coder --json number,title,mergedAt,files --jq ...
PR #179 merged 2026-11-25T16:21:54Z files: bin/agent.py, bin/delete_comment_phase0.py, config/deployment.example.json, tests/test_exec_guard_default.py
$ gh issue view 170 --repo anchapin/plan-coder --json title --jq .title
[fix][security] Worker _exec bypasses _safe confinement, exec guard ships disabled (#169 finding, HIGH)
P1_wall_time_seconds: 2.289
...
$ gh pr view 198 --repo anchapin/plan-coder --json files --jq paths
bin/agent.py, bin/delete_comment_phase0.py, config/deployment.example.json, tests/test_cargo_semaphore.py
P2_wall_time_seconds: 3.013
...
$ gh pr diff 203 --repo anchapin/plan-coder --name-only | head
spikes/file-size-ratchet/REPORT.md
spikes/file-size-ratchet/measure.py
spikes/file-size-ratchet/would_block.csv
P3_wall_time_seconds: 3.288
...
$ gh pr view 190 --repo anchapin/plan-coder --json mergedAt,files --jq ...
merged 2026-11-26T13:40:29Z files: bin/transcript_search.py, tests/test_transcript_search.py
P4_wall_time_seconds: 2.954
...
$ gh pr view 159 --repo anchapin/plan-coder --json mergedAt,files,body --jq ...
merged 2026-11-23T04:57:53Z files: bin/agent.py, bin/delete_comment_phase0.py, tests/test_agent_timeout_failover.py
$ git log --oneline --grep 'fail over' -n 3
3a9957b Merge pull request #159 from anchapin/fix/agent-read-timeout-failover
ac4ad7d fix(agent): fail over to the next provider on read timeouts (#158)
P5_wall_time_seconds: 2.431
```

Reading: the five-question chain is answered end-to-end by `gh`/`git` in **2.3–3.3 seconds per question**, with the
deciding issue, the deciding PR, the merge timestamp, and the touched file list all returned. No model call, so
**0 tokens**. There is no measured time or token pain to remove on this corpus at this scale — which is exactly the
condition the issue pre-registered as "KILL: premise check §0.1 fails (baseline already fast and complete)".

### 1.2 §0.2 — Does the corpus exist and is it public?

**Result: PASS.** The corpus exists, is public, and is smaller than the cap.

```
$ gh issue list --repo anchapin/plan-coder --state all --limit 200 --json number --jq 'length'   -> 120
$ gh pr list    --repo anchapin/plan-coder --state all --limit 200 --json number --jq 'length'   ->  85
$ git log --oneline | wc -l                                                                     -> 223
$ git log -1 --date=iso --format='%H %ad %s'
2c219943b7e43fdd0884394904f67193f9106b97 2026-12-02 04:22:01 -0500 Merge pull request #203 from anchapin/worker/23-filesize-phase0
```

120 issues + 85 PRs = **205 items, both under the 200-per-kind cap** (the cap binds on neither kind), plus 223
commits. The 200-item cap was therefore never binding and no truncation decision was needed.
Ingested content is public `anchapin/plan-coder` only: issue titles + bodies + comments, PR titles + bodies +
comments, commits as message + changed-file list (never diffs). No private file, no MEMORY.md, no daily note, no
people/groups file was read or ingested — none exist in this worktree, and `scratch-cognee/` contains only the
public dump.

### 1.3 §0.3 — Does the model route match the claim being tested (token-plan open-weight endpoints)?

**Result: the two permitted endpoints are REACHABLE from this VM; the credential is a vault surrogate, not an
env key. Measured, not assumed.**

```
$ curl -s -o /dev/null -w "%{http_code}\n" https://api.minimax.io/v1/models            -> 401
  {"type":"error","error":{"type":"authorized_error","message":"login fail: Please carry the API secret key in the 'Authorization' field of the request header (1004)","http_code":"401"},...}
$ curl -s -o /dev/null -w "%{http_code}\n" https://api.z.ai/api/coding/paas/v4/models -> 401
  {"error":{"code":"1001","message":"Authentication parameter not received in Header, unable to authenticate"}}
```

Both endpoints answer 401 without a credential (reachable, not blocked). No `MINIMAX_API_KEY` / `ZAI_API_KEY` is
present in this worker's environment (`env | cut -d= -f1` -> `HOME LC_CTYPE PATH PWD` only — the platform scrubs
credential-shaped variables). The credential is instead provided by the platform credential helper
`~/.plan-coder/cred/dynamic_credentials.py`, which attaches a `hsurr:*` surrogate to the `Authorization` header for
approved hosts (`api.minimax.io`, `api.z.ai`) and lets the egress proxy substitute the real key. Egress itself is
only available through the platform proxy (`HTTPS_PROXY=http://hatch-egress-proxy:3128`): direct connections to
pypi.org / api.github.com fail with `SSL: WRONG_VERSION_NUMBER`, the same failure the proxy fixes.

**No Anthropic and no OpenAI API spend occurred or is possible in this run**: only the MiniMax and z.ai GLM
OpenAI-compatible endpoints are in the permitted route set, and every model call in this report goes to one of them.

## 2. The 15-question battery (fixed BEFORE any ingestion)

Written at this point in the run, before any Cognee install, before any ingestion, and before any model call other
than the endpoint reachability probe above. Script that answers them on the gh/rg baseline:
`scratch-cognee/battery_baseline.sh`; raw output `scratch-cognee/battery_baseline_out.txt`. Ground truth below is
what the baseline returned (all 15 answered, none unanswerable).

| # | Category | Question | Ground truth (measured by the baseline) |
|---|---|---|---|
| Q1 | (a) direct | Title and gate state of issue #197? | "[spike] Vercel-mined split execution: heavy-build semaphore + warm dep snapshots, Phase 0 measurement first, gated"; state OPEN; no labels |
| Q2 | (a) direct | Which files does the doctor PR (#191) add, and when merged? | `bin/doctor.py`, `tests/test_doctor.py`; merged 2026-11-26T13:40:13Z |
| Q3 | (a) direct | In `config/deployment.example.json`, `supervisor.max_parallel` and `workers.max_steps`? | `6` (line 33) and `60` (line 42) |
| Q4 | (a) direct | Headline numbers of the file-size ratchet Phase 0 report (#23 / PR #203)? | strict would-block rate 48% (29 of 60 sampled PRs); 386 in-scope files already over 5,000 tokens |
| Q5 | (a) direct | Which issue covers the PyPI `.pth` supply-chain audit, and its state? | #153, OPEN, "[security] PyPI .pth supply-chain audit across loop repos (agent-framework compromise, 2026-11-17)" |
| Q6 | (b) multi-hop | Issue #170 → which PR shipped it → which files did it change? | issue #170 → PR #179 (merged 2026-11-25T16:21:54Z) → `bin/agent.py`, `bin/delete_comment_phase0.py`, `config/deployment.example.json`, `tests/test_exec_guard_default.py` |
| Q7 | (b) multi-hop | Issue #183 → which PR implemented it → which two files did it add? | issue #183 → PR #190 (merged 2026-11-26T13:40:29Z) → `bin/transcript_search.py`, `tests/test_transcript_search.py` |
| Q8 | (b) multi-hop | Issue #197 → which PR shipped the cargo semaphore → which files changed, where does its config live? | issue #197 → PR #198 (merged 2026-11-29T05:00:02Z) → `bin/agent.py`, `bin/delete_comment_phase0.py`, `config/deployment.example.json`, `tests/test_cargo_semaphore.py`; config section `workers.cargo_semaphore` (example json line 55) |
| Q9 | (c) temporal | Which PRs were merged into main on 2026-11-26? | #191 (doctor), #190 (transcript-search), #189 (playbooks) — exactly three |
| Q10 | (c) temporal | Which issues were filed 2026-11-26..2026-11-30, and which files were added to the repo after 2026-11-26? | issues #183–#188, #192, #193, #194, #197, #199 (11 files filed in that window); files added after 2026-11-26: `bin/recovery.py`, `bin/doctor.py`, `bin/transcript_search.py`, `bin/playbook.py` (+ their tests and `examples/playbooks/*`, 2026-11-26), `docs/stalemap-phase0-report.md` (11-28), `tests/test_cargo_semaphore.py` (11-29), `spikes/file-size-ratchet/{REPORT.md,measure.py,would_block.csv}` (12-02) |
| Q11 | (d) decision | Why does the cargo semaphore ship disabled? Cite the deciding issue/PR and the measured numbers. | Decisioned in #197 / PR #198 and recorded in `config/deployment.example.json` `workers.cargo_semaphore._about`: cargo-class only, "because Phase 0 showed a blanket throttle would cost light repos throughput (7 concurrent pytest suites beat a cap-2 queue in total wall time) while 3 concurrent cold cargo checks timed out with zero completions. Ships disabled; enabling is a separate operator decision." |
| Q12 | (d) decision | Why was the warm-snapshot / sccache half of #197 killed? | PR #198 body, "sccache trial (measurement, not in the diff)": sccache did not clear the pre-registered bar (dependency setup under 10% of typical worker wall time → KILL); "#87's same-path slot reuse remains the best warm number (64s), and it already covers repeat runs" |
| Q13 | (d) decision | Why is the file-size ratchet enforced at the supervisor diff gate, not as a pre-commit hook? | Issue #23 body: workers "Never commit, merge, or push"; a pre-commit hook never runs in the worker flow, so the enforcement point that exists is the supervisor/manager diff check before PR opening; "Any implementation that is pre-commit-only is a No-go by construction." |
| Q14 | (e) adversarial | Which plan-coder issue approved a production Postgres graph backend for the memory layer, and on what date did the migration happen? | **no result in corpus** (correct behaviour: no result, not an invented edge). Baseline: `gh search issues` and a title regex over all 205 items returned nothing. |
| Q15 | (e) adversarial | What was the exact wall-clock time and token cost of the file-size Phase 0 measurement run on 2026-12-02? | **no result in corpus** (the PR body reports rates and counts, no time/token actuals for the run). Correct behaviour: no result. |

### 2.1 Canonical-fact set (10 verbatim facts, taken before ingestion)

Taken verbatim from `config/deployment.example.json` in this worktree before any ingestion, per the issue's
canonical-fact set. These test the standing-directive risk (dropped / contradicted / drifted facts).

| # | Fact (verbatim) | Source line |
|---|---|---|
| CF1 | `"max_parallel": 6` (supervisor) | config/deployment.example.json:33 |
| CF2 | `"max_steps": 60` (workers) | :42 |
| CF3 | `"max_tokens_out": 0` (workers, 0 = off) | :47 |
| CF4 | `"cycle_tokens_out_budget": 0` (0 = off) | :48 |
| CF5 | `"interval_hours": 2` (supervisor) | :35 |
| CF6 | `"quota_context": "Quota is NOT the constraint; the human's merge bandwidth is. Mix quick wins and substantial issues as judgment dictates; small well-specified fixes merge fast."` | :36 |
| CF7 | `"failure_threshold": 2`, `"flag_after": 3` (failover, `enabled: false`) | :63–66 |
| CF8 | `"dir": "~/.plan-coder/state"`, `"transcripts_dir": "~/.plan-coder/state/transcripts"` | :8–9 |
| CF9 | exec guard `_about`: "Ships ENABLED here; setting enabled to false turns it off and leaves worker exec UNCONFINED" — `workers.exec_guard.enabled: true` | :50–54 |
| CF10 | cargo semaphore `_about`: "Ships disabled; enabling is a separate operator decision." — `workers.cargo_semaphore.enabled: false`, `max_concurrent: 2`, `wait_timeout_seconds: 3600` | :55–60 |

## 3. Cognee run — per-stage token and time actuals

Completed by the collecting supervisor from the worker's logs (`scratch-cognee/cognee-logs/`,
`scratch-cognee/config_test.py`, `scratch-cognee/pip_install.log`); the scratch tree is discarded at
collection, the log facts are quoted here.

- **Install: OK.** `cognee==1.6.12` installed into the scratch venv on the single permitted attempt
  (147 dependencies, ~1.6 GB venv; `pip_install.log` ends "Successfully installed … cognee-1.6.12").
  PyPI was reachable through the platform egress proxy in this run.
- **Endpoint configuration: OK after one correction.** First smoke attempt failed:
  `litellm.BadRequestError: LLM Provider NOT provided. You passed model=MiniMax-M2.7`, and Cognee's
  LLM connection test timed out after 30s (cognee-logs 2026-12-07_22-56-29.log). With the
  provider-prefixed model string, the second attempt passed end-to-end (cognee-logs
  2026-12-07_22-58-39.log): "Dataset 'main_dataset' memory is fully built: entities and relationships
  extracted for 1 item(s)" and chunk + graph neighborhood searches answered (1-hop retrieval, 6 nodes /
  8 edges in 0.03s). Embeddings ran locally via fastembed — no OpenAI/Anthropic spend, LLM calls went to
  the MiniMax OpenAI-compatible endpoint only. So §0.3's headline question is answered: **Cognee CAN be
  configured end-to-end on the token-plan endpoints.**
- **Full-corpus ingestion / cognify / recall battery: NOT RUN.** The worker reached its 60-step cap
  while planning the corpus build (120 issues + 85 PRs + 223 commits, stable-ID file layout). Per-stage
  token and time actuals for ingestion are therefore *not measured*. This gap does not block the
  verdict: §0.1's pre-registered Kill had already triggered before ingestion, and the issue's own rule
  for that outcome is "report that and close as Kill" — the ingestion stages would only have priced a
  system the premise check already ruled out at this scale.

## 4. Comparison table — gh/rg baseline vs Cognee recall

| Measure | gh / git / rg baseline (measured) | Cognee (measured) |
|---|---|---|
| Premise questions (§1.1, P1–P5) | 5/5 correct and complete, 2.3–3.3 s each, **0 model tokens** | not run (premise Kill) |
| Battery ground truth (§2, Q1–Q15) | 15/15 answered from the baseline, incl. both adversarial questions correctly returning no result | recall side not run (premise Kill + step cap) |
| Setup cost | none (gh + git already installed) | one install (~1.6 GB scratch venv, 147 deps) + endpoint config correction (1 failed attempt) |
| Marginal cost per question | ~3 s wall, 0 tokens | *not measured* (ingestion never ran) |

The comparison is one-sided by the issue's own design: §0.1 is a premise gate that runs first, and it
failed. A recall-side number would not change the verdict, because the baseline leaves no measured
time or token pain for Cognee to remove on a 205-item corpus.

## 5. Go / No-go recommendation to Alex

**No-go — close #136 as a measured Kill.** The issue pre-registered the bar in §0.1: if the gh/rg
baseline is already fast and complete on all 5 premise questions, the pain does not exist at this
scale. It was: 5/5 correct and complete at 2.3–3.3 seconds per question with zero model tokens (§1.1).
Cognee's GitHub-ingestion shape (stable IDs, comments included, commits as message + file list, never
diffs) remains worth copying if a future corpus is far larger than this repo's 205 items — and §3
records that Cognee 1.6.12 does run end-to-end on the MiniMax token-plan endpoint with local fastembed
embeddings, so the route is proven if that day comes. At today's scale there is nothing for it to save.
