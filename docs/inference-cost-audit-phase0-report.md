# Inference cost audit — Phase 0 report (issue #224)

**Mode:** report-only. No prompt, model, effort, tool, cron-body, workflow or
config change was made; this file is the only artefact of this run.
**Evidence base:** the committed copy of this repository only
(`bin/`, `prompts/`, `tests/`, `docs/`, `config/deployment.example.json`).
No live deployment, no live state dir, no live transcript corpus was read.
**Token estimates:** the repo's own convention — 4 characters per token
(`docs/spikes/headroom-phase0.md`, "chars per token (estimate) | 4.0").

---

## 0. Verdict (stated first)

**NO-GO** for the issue's Phase 1 cost-reduction work, against the issue's own
gate. The gate opens on any one of:

| # | Gate condition | Met? | Why |
|---|---|---|---|
| G1 | first-call cache hits **well below** the identical-prefix expectation | **Not met — and not shown by the code** | The worker role's first block is *already* a byte-identical, separately-addressed system message (`bin/agent.py:1785-1789`), and nothing session-, repo-, date- or worktree-specific precedes it (§2). The provider layer sends no cache-control field at all (`bin/agent.py:1555-1557`), so there is no breakpoint to mis-place and no below-expectation first-call behaviour the code can exhibit. Cache hits are **not observable** from this harness's telemetry (§1.4) — unmeasurable, not "below expectation". |
| G2 | **wasted calls above 10% of calls per run** | **Not met as stated — the metric cannot be computed from committed data** | The committed corpus gives calls/run (median **41**, p90 **60**) and a strong adjacent waste signal (**33.7%** of runs hit the 60-step cap, §3.1), but the *fraction of calls that are wasted* needs live transcripts: the transcript already carries the typed per-call taxonomy (`tool_result_kinds`, `bin/agent.py:695-712`) and no committed transcript corpus exists. Measured-call waste classification is an **instrumentation gap** (§3.3, §8). |
| G3 | **cuttable tool-definition load** | **Not met** | The only role whose tool list this repo owns is the worker: **5 tools, 1,712 chars ≈ 428 tokens**; with the two opt-in extras, **3,263 chars ≈ 816 tokens** — under 1.6% of the median worker's final prompt (53,178 tokens, §4). The supervisor/shepherd tool lists are owned by the host scheduler and are not in this repo (§4.2). The large surfaces in this system are **prompt bodies and tool *output***, not tool *definitions* (§4.3, §6). |

Closest thing to a gate-positive signal, stated honestly: **33.7% of worker runs
in the committed corpus exhausted the 60-step cap** (§3.1) and the median run
ends with a 53,178-token prompt of which **11.7% is tool output** (§3.3). That
is a *burn* signal, not one of the three gate conditions, and it is the strongest
argument for a follow-up **instrumentation-only** phase (§8) — which is out of
scope for this report-only run.

---

## 1. First-call cache behaviour per role

### 1.1 What the harness actually sends (code evidence)

The only model-calling code path in this repo is `bin/agent.py`:

* `bin/agent.py:1551-1557` — `chat_once()` builds the request payload as
  `{"model": ..., "messages": ..., "tools": ..., "tool_choice": "auto"}` and
  POSTs it to `provider["chat_url"]` (`bin/agent.py:55-76`: MiniMax
  `https://api.minimax.io/v1/chat/completions`, z.ai
  `https://api.z.ai/api/coding/paas/v4/chat/completions`).
* **There is no `cache_control` field, no `system` array, and no cache-related
  key anywhere in the request.** `grep -rn "cache_control\|cached_tokens\|cache_read\|cache_creation"`
  over the whole worktree returns **zero hits** (command in Appendix A3).
* Therefore: **no explicit cache breakpoint exists in this harness, for any
  role.** The only "breakpoint-like" structure is the message boundary in the
  OpenAI-style `messages` array.

**Do not assume Anthropic cache semantics here.** These two providers take
OpenAI-compatible chat-completion payloads; whether they do automatic
prefix caching, at what minimum prefix length, and how cached tokens are
reported is **provider behaviour that this repo does not pin down**. Any
statement of the form "the first call should have hit the cache" would be an
Anthropic-shaped assumption, and it is not made in this report.

### 1.2 How the first block is built, per role

| Role | First block construction | Code |
|---|---|---|
| **worker** | `system_prompt = SYSTEM_PROMPT` (module constant, `bin/agent.py:187-216`), optionally `+ "\n" + CODE_MAP_PROMPT` (`bin/agent.py:393`, constant) when the code-map gate is on; then `messages = [{"role": "system", ...}, {"role": "user", "content": brief}]` | `bin/agent.py:1785-1791` |
| **goldfish brief reviewer** | a worker run: same `SYSTEM_PROMPT`, different brief/tier/steps (`--model-tier cheap --max-steps 25`) | `prompts/backlog-supervisor.md` step 4b (Goldfish brief-review) |
| **jittest hypothesis/test runs** | worker runs with `balanced`/`cheap` tiers and a 30k output cap | `config/deployment.example.json` → `workers.jittest` |
| **supervisor cycle** | the cron **body** is the *rendered* prompt (`prompts/backlog-supervisor.md`), installed into an external scheduler; the host agent's own system block is not in this repo | `bin/install_crons.py:36-56`, `bin/render_prompts.py` |
| **shepherd cycle** | same shape: rendered `prompts/pr-shepherd.md` body installed into the scheduler | `bin/install_crons.py:36-56` |
| **harness-tune cycle** | same shape: rendered `prompts/harness-tune.md` body | `bin/install_crons.py:36-56` |

For the three **scheduled** roles the session is owned by the host scheduler,
so the *first block* (the host's system prompt and the host's tool
definitions) is **not observable from this repository**. Only the *user-visible
body* is.

### 1.3 Hash / identity argument for the worker role (code evidence)

The worker role's first block is a module-level string constant, so it is
**byte-identical across every worker run of the same deployment**, by
construction — there is no interpolation, no path, no date, no run id in it.
Measured (Appendix A2):

```
sha256(SYSTEM_PROMPT)          = 3f513465831ebfc0b0a26e925dcc9b1ca0646b00b56db10c30be88aa7480c514
sha256(json(TOOLS))             = b0c6460e0122e62979b77cc5decdccef1aee260048c1367c6414a45c075194a5
sha256(SYSTEM_PROMPT+CODE_MAP)  = 95448ec0d44d979f53b50651963a4175588f3dd6983326a7b76ed64be4b50532
sha256(json(TOOLS+ctx+codequery))= 2146ec492473a5c631465d455af1193875cff20fc9f23ae0550248b05f77107c
```

Consequences, all provable from code:

1. The **prefix that is shared by every worker run** = the system message
   (1,816 chars ≈ 454 tokens; 2,212 chars ≈ 553 tokens with the code-map
   paragraph) **plus** the tool definitions (1,712 chars ≈ 428 tokens; 3,263
   chars ≈ 816 tokens with the two opt-in tools) — i.e. **≈ 882 tokens (base) to
   ≈ 1,369 tokens (full)** of shared prefix.
2. Everything that is **specific to one run** — the task brief, the repo, the
   issue, the worktree — enters *after* that prefix, as the **user** message
   (`bin/agent.py:1790`). It never precedes it.
3. Within a run, the conversation grows by appended assistant/tool messages
   (`bin/agent.py:1823`, `bin/agent.py:1844-1851`), so any provider-side
   automatic prefix caching would have a growing prefix to reuse *inside* the
   run, and a fresh (but identical) prefix at the **first** call of every run.

**The identity argument does not extend to the model id.** The payload's
`model` field varies by tier (`bin/agent.py:55-76` tier ladder; `--model-tier`
default `balanced`, `bin/agent.py:1628-1636`), so the *whole* request is only
byte-identical across runs of the **same role, same tier, same feature flags**
(`WORKER_STORED_OUTPUT`, `WORKER_CODE_MAP` — `bin/agent.py:1781-1787`).

### 1.4 What is provable vs what needs live instrumentation

| Claim | Status |
|---|---|
| The worker's first block is byte-identical across runs of the same role/tier/flags | **Proved from code** (§1.3 hashes) |
| No cache-control / cache-breakpoint field is sent | **Proved from code** (`bin/agent.py:1555-1557`, zero-hit grep) |
| The supervisor/shepherd first block | **Instrumentation gap** — owned by the host scheduler, outside this repo |
| Whether the provider cached the first call, and how many tokens were served from cache | **Instrumentation gap** — the harness reads only `usage.prompt_tokens` / `usage.completion_tokens` (`bin/agent.py:1819-1821`) and **no cache-specific usage field exists anywhere in the repo** (zero-hit grep, Appendix A3). Cache hits are structurally invisible to this harness. |
| Latency per call | **Instrumentation gap, but the field exists**: `duration_ms` is written per step (`bin/agent.py:1852-1853`) into the transcript, which is not committed. |

**Contradiction to record** (not to resolve): `bin/agent.py:595-597` asserts
"prompt tokens are dominated by cache reads (a typical run shows ~2.3M in vs
~24k out)". That comment cannot be reconciled with the code as it stands —
the request carries no cache directive and the usage parsing has no
cache-specific field, so the ~2.3M figure must have come from a provider-side
bill or an external observation. It is recorded here as an **unverified claim**,
not as evidence.

---

## 2. Prefix construction: is anything session-/repo-/date-/worktree-specific before the first breakpoint?

**Worker role: no.** The order of the request is

```
messages[0] = {"role": "system", "content": SYSTEM_PROMPT [ + CODE_MAP_PROMPT ]}   bin/agent.py:1788-1789
messages[1] = {"role": "user",   "content": brief}                                   bin/agent.py:1790
messages[2..] = assistant / tool messages appended during the loop                  bin/agent.py:1823, 1841-1849
```

`SYSTEM_PROMPT` (`bin/agent.py:187-216`) contains **no** path, repo name,
issue number, branch, worktree, date, operator name or run id — it is the
same text for every worker of every repo. The code-map paragraph
(`bin/agent.py:393`) is likewise constant; it describes the *existence* of a
`code_query` tool, not the worktree's contents. The per-run variable content
(the brief) is a **later** message, so it cannot poison the shared prefix.

**Can the shared harness prompt be split so the identical part is stored on
its own?** For the worker role: **it already is.** The shared part is a
distinct `system` message; the per-run part is a distinct `user` message. There
is nothing left to split. The only residual per-run variance *inside* the
shared prefix is the **optional** tool set and the optional code-map paragraph,
both of which are toggled by env flags (`WORKER_STORED_OUTPUT`,
`WORKER_CODE_MAP`) that are deployment-stable
(`bin/agent.py:1781-1787`). A deployment that flips those flags changes its
prefix once — an operator action, not a per-run action.

**Scheduled roles (supervisor / shepherd / harness-tune): the question cannot be
answered from this repo.** Their bodies are rendered once and installed into
the scheduler (`bin/install_crons.py:36-56`, `bin/render_prompts.py`), and the
*host* decides how the body is placed relative to the host's system block.
What this repo controls is only the body text:

* the body is rendered from `prompts/*.md` with deployment-level tokens
  (`{{operator.name}}`, `{{state.dir}}`, `{{repos.bullets}}`, `{{skill.dir}}`,
  `{{worktrees.dir}}`) — **stable per deployment, not per cycle**
  (`bin/render_prompts.py:70-95`, `bin/install_crons.py:38-60`);
* nothing date-, cycle-, issue- or state-specific is *substituted into* the
  body — the per-cycle facts (open issues, `workers.json` contents, CI state)
  are read at run time by the host agent, i.e. they enter the context *after*
  the body, in the same position as the worker's brief;
* rendered body sizes (example config, Appendix A1): supervisor **53,336
  chars ≈ 13,334 tokens**, harness-tune **20,272 chars ≈ 5,068 tokens**,
  shepherd **14,818 chars ≈ 3,705 tokens**.

So for the scheduled roles the "identical part stored on its own" split is
**already the body-vs-runtime-facts boundary**, and the *host's* first block
remains unmeasurable here.

---

## 3. Calls per run by role, and wasted-call classes

### 3.1 Calls per run — worker role (measured from committed data)

Source: the committed Phase-0 report `docs/spikes/headroom-phase0.md`
(484 runs in a 14-day window; 469 of those rows have every field parseable —
the remaining rows carry a missing/empty field, see that report's Table 6).
Command and script: Appendix A4.

```
runs parsed: 469
calls/run (steps): median 41  p90 60  min 2  max 60
runs at the 60-step cap: 158 (33.7%)
final prompt tokens_in: median 53178  p90 113086
completion tokens_out: median 21926  p90 66365  max 192981
tool-output chars per run: exec median 21626  read_file 1628  list_dir 0  other 201
tool-output share of final context: median 11.73%  p90 16.58%
harness truncation-cap hits per run: median 24  total 11677
```

One step = one model call (`bin/agent.py:1813` → `chat()` inside `run_step()`),
so **median 41 model calls per worker run**, p90 60 (the deployment's
`workers.max_steps` = 60, `config/deployment.example.json`).

**33.7% of runs burned all 60 steps.** The harness itself names that failure
mode: "runs that reach the step cap still exploring end with an empty diff and
are discarded" (`bin/agent.py:600-601`, the mid-run gate prompt). Two machine
gates exist to interrupt it: the mid-run no-edit nudge (`bin/agent.py:1894-1900`,
fires at `max_steps//2`) and the empty-diff completion gate
(`bin/agent.py:1902-1908`, up to 2 extra rounds). Each gate costs **one extra
model call** — bounded waste, by design.

### 3.2 Calls per run — supervisor / shepherd / harness-tune

**Not measurable from committed data.** No committed transcript, cron-run
record or per-cycle call log exists for the scheduled roles; `bin/attention.py`
reports *ledger-visible attention units*, not model calls. What the committed
code does give is a **structural bound** from the prompt bodies themselves:

* the shepherd body names **≥ 2 `gh` invocations per tracked PR per cycle**
  (`gh pr view` + `gh pr checks`, `prompts/pr-shepherd.md` step 1-2), plus
  `gh pr diff` twice more when the test-tamper/judging-file checks are enabled
  (step 2d/2e) and up to `{{shepherd.max_fix_attempts}}` (= 2 in the example
  config) *worker* fix-attempt runs per PR (step 2b) — each fix attempt is a
  full worker run of up to 25-60 steps;
* the shepherd cadence is 30 minutes (`config/deployment.example.json` →
  `shepherd.interval_minutes`), so a PR tracked for a day costs **~48 cycles ×
  ≥2 calls = ~96 calls** of which only the final merge changes anything — the
  structural version of "re-review with nothing new";
* the supervisor body performs `gh issue list` per repo, `gh pr list` per repo,
  `ledger_check.py` and `failover.py` per candidate issue, and launches
  `{{supervisor.max_parallel}}` (6) workers per cycle (`prompts/backlog-supervisor.md`
  steps 1-5).

**What instrumentation would be needed:** a per-cycle counter of model calls
per role. The cron-run record already has to exist for `bin/tune_pass_cost.py`
(it accepts `--cron-run FILE` and reads `usage.prompt_tokens` /
`usage.completion_tokens` — `bin/tune_pass_cost.py:30-42`), so the *hook* is
in place; the ledger it writes is just not committed and does not count calls
per cycle.

### 3.3 Wasted-call classes

| Class | Definition the harness can already express | Status |
|---|---|---|
| **Blocked / unusable tool attempts** | typed by `_tool_result_kind()` (`bin/agent.py:695-712`): `exec_timeout`, `exec_nonzero`, `edit_miss` (old_text not found), `path_escape`, `tool_error:<Exc>`; the exec guard's refusal is visible in the result string as `exit=126 / [exec-guard] BLOCKED` (`bin/agent.py:1227-1230`) | **Instrumentation gap**: the taxonomy is recorded per call in the transcript (`tool_result_kinds`, `bin/agent.py:1858`) and consumed by `bin/headroom_phase0.py` (which reports "runs with typed `tool_result_kinds`" vs without — `bin/headroom_phase0.py:765-767`), but **no transcript corpus is committed**, so the blocked-attempt rate cannot be counted here. |
| **Recovery turns** | the same taxonomy plus the gate counters (`gate_triggers: empty_diff=N, midrun_no_edit=M`, written into the machine manifest `bin/agent.py:758-759` and the ledger) | **Instrumentation gap** (needs transcripts / live ledger). |
| **Single-file reads that could batch** | the worker tool set has **no batch read**: `exec`, `read_file`, `write_file`, `edit_file`, `list_dir` (`bin/agent.py:219-306`). Measured from the committed corpus: median **1,628 chars** of `read_file` output per run versus **21,626 chars** of `exec` output per run (§3.1) — i.e. the read path is *not* the context hog; `exec` output is, by ~13×. | **Measured, and the class is small**: batching reads would address ≈ 1,628 of ≈ 23,455 chars of tool output per run (≈ 7%). |
| **Re-review with nothing new** | shepherd ledger rows `action: checked` with unchanged CI state, plus `needs_alex`/`needs_operator` flag re-presentation. Committed Phase-0 hand count (`bin/attention.py:1-8`): over the most recent **20 shepherd cycles / 28 tasks**, **32 ledger-visible attention units**, of which **26 (81.2%)** sat on tasks that did **not** finish correctly, "dominated by retained operator flags re-presented every cycle" | **Measured (committed, ledger-level)** — but in *attention units*, not in model calls; converting to calls needs the per-cycle call log (§3.2). |
| **Final turns producing output nobody reads** | the worker's last assistant text becomes `WORKER_REPORT.md` (`bin/agent.py:1916-1932`); a run with no assistant text yields the literal `"(no summary produced)"` (`bin/agent.py:1793`). Whether anyone reads it is decided at collection (supervisor step 1). | **Instrumentation gap**: the ledger's `outcome` / `grade` / `pr_url` fields (`examples/worker_ledger.example.jsonl`) classify this, but only for live ledgers. Committed fixtures (`tests/fixtures/*/worker_ledger.jsonl`) are **synthetic test data**, not a run corpus, and are not used as measurement here. |

---

## 4. Tool-definition inventory per role

### 4.1 Worker (the only role this repo owns)

Built at `bin/agent.py:1781-1783`:

```python
tools = list(TOOLS) + ([CTX_READ_TOOL] if ctx_store is not None else []) \
    + ([CODE_QUERY_TOOL] if codemap is not None else [])
```

| tool | defined at | chars | ≈tokens | always advertised? |
|---|---|---|---|---|
| `exec` | `bin/agent.py:223-237` | part of the 1,712-char base | — | yes |
| `read_file` | `bin/agent.py:238-256` | ″ | — | yes |
| `write_file` | `bin/agent.py:257-274` | ″ | — | yes |
| `edit_file` | `bin/agent.py:275-293` | ″ | — | yes |
| `list_dir` | `bin/agent.py:294-306` | ″ | — | yes |
| **base set total** | `bin/agent.py:219-306` | **1,712** | **≈ 428** | yes |
| `ctx_read` (Context Mode) | `bin/agent.py:351-379` | 777 | ≈ 194 | only if `WORKER_STORED_OUTPUT` on |
| `code_query` (code map) | `bin/codemap.py:207-…` | 774 | ≈ 194 | only if `WORKER_CODE_MAP` on and the index built |
| **full set total** | | **3,263** | **≈ 816** | — |

(measured by `json.dumps` of the tool lists; Appendix A2.)

**Tools a role can see but cannot use** — for the worker, every advertised tool
is implemented and reachable (`Worker.run_tool`, `bin/agent.py:1167-1190`).
The *capability* gaps are inside tools, and they are where a "see but cannot
use" cost lives:

* `exec` can be **refused**: the exec guard blocks a command that names a path
  outside the worktree (`exec_guard_check`, `bin/agent.py:928-955`; refusal
  string at `bin/agent.py:1227-1230`), and credential-shaped env vars are
  dropped from the command's environment (`exec_guard_env`,
  `bin/agent.py:958-963`). The guard is opt-in per deployment
  (`config/deployment.example.json` → `workers.exec_guard.enabled: true`).
* `read_file`/`write_file`/`edit_file`/`list_dir` are **confined** to the
  workdir (`Worker._safe`, `bin/agent.py:1161-1165`); a path outside raises
  `ValueError` → the tool result becomes `tool error: ValueError: path escapes
  workdir: …`, classified as `path_escape` (`bin/agent.py:695-712`).
* `read_file` truncates at a byte cap (`bin/agent.py:334-350`), `write_file`
  **refuses** oversized writes, `ctx_read` returns at most
  `WORKER_CTX_READ_MAX_CHARS` (8,000) chars (`bin/agent.py:327-329`).

So the honest count of "visible but unusable" surfaces for the worker is
**0 tools, but 2 tools with materially narrowed capability** (`exec` under the
guard; the file tools under `_safe`) — the cost of that narrowing is paid in
**wasted attempts** (§3.3, class 1), which the transcript taxonomy already
counts.

### 4.2 Supervisor / shepherd / harness-tune

**Not measurable from this repo.** These sessions run inside the host
scheduler's agent, whose tool definitions belong to the host, not to
`bin/`. This repo only dictates *which commands* the body must run
(`gh …`, `python3 {{skill.dir}}/bin/….py`, `git …`). Rendered body sizes are
in §2; the host's tool-definition load is unknown here and must be measured
from the host's session telemetry.

### 4.3 Is the tool-definition load "cuttable"?

No, for the one role we can see:

* worker tool definitions: **≈ 428–816 tokens**;
* median worker's final prompt: **53,178 tokens** (§3.1);
* ⇒ the entire tool-definition load is **≈ 0.8%–1.5%** of one prompt, and
  the shared prefix as a whole (≈ 882–1,369 tokens) is **≈ 1.7%–2.6%**;
* the real context mass is **tool *output*** — median **11.7%** of the final
  context, p90 16.6% (§3.1), with `exec` output ≈ 21,626 chars/run vs 1,628
  chars of `read_file` output.

Cutting the worker's tool list is therefore worth at most ~400 tokens per
call against a 53k-token prompt: **G3 is not met**.

---

## 5. Model and effort by role, with cost/latency framing, and one proposed randomized split

### 5.1 Model and effort per role (code evidence)

| Role | Model selection | Effort knob | Code |
|---|---|---|---|
| worker | tier → model: cheap = `MiniMax-M2.5-highspeed` / `glm-5.3-flashx`; balanced = `MiniMax-M2.7` / `glm-5.3-flash`; flagship = `MiniMax-M3` / `glm-5.3` (`--model-tier` default `balanced`); explicit `--model` overrides | **none sent** — the payload has no `reasoning_effort` / `thinking` / `temperature` key (`bin/agent.py:1555-1557`); effort is whatever the provider's model default is | `bin/agent.py:55-76`, `1631-1640` |
| worker, flagship tier | same ladder, `--max-steps {{workers.max_steps}}` (=60 in the example config) | same | `prompts/backlog-supervisor.md:9` |
| goldfish brief review | `cheap` tier, `--max-steps 25`, `--max-tokens-out 30000` | same | `config/deployment.example.json` → `workers.goldfish` |
| jittest hypothesis / test runs | `balanced` / `cheap`, `--max-steps 25`, 30k output cap | same | `config/deployment.example.json` → `workers.jittest` |
| shepherd fix attempts | "same `agent.py` invocation pattern as the supervisor", bounded by `{{shepherd.max_fix_attempts}}` (=2) | same | `prompts/pr-shepherd.md:12` |
| supervisor / shepherd / harness-tune cycles | **not specified in this repo** — the host agent's model choice lives in the scheduler, not in `bin/` | — | `bin/install_crons.py:36-56` |

**Consequence for cost work:** there is **no effort dial to turn** in this
harness. The only model-side levers are (a) tier→model selection, (b) step
cap, (c) output-token cap (`--max-tokens-out`, off by default), and (d) the
cycle-level `cycle_tokens_out_budget` (off by default). Any proposal phrased as
"lower the effort level" has no knob to turn — it must be phrased as tier
selection.

### 5.2 Cost / latency framing in plan credits

* **Cost unit.** Token plans are flat-rate with 5-hour and weekly resets
  (`README.md:11`); unused quota is waste. The billable quantity this harness
  can see is `usage.prompt_tokens` + `usage.completion_tokens`
  (`bin/agent.py:1819-1821`) — **prompt tokens are not capped** by the burn
  guard because they "are dominated by cache reads" (`bin/agent.py:595-601`,
  an unverified claim, §1.4).
* **Measured worker cost (committed corpus, §3.1):** median **21,926 output
  tokens** (p90 66,365, max 192,981) and a median final prompt of **53,178
  tokens**, over **41 calls**. Rough credit shape per run: ≈ 41 calls ×
  ~53k prompt tokens ≈ **2.2M prompt tokens** billed per run end-to-end, versus
  ≈ 22k completion tokens. That ratio (≈ 100:1 prompt:completion) is the
  single most important cost fact for this audit: **the bill is dominated by
  re-sent context, not by generated text** — and the context is dominated by
  tool output and by the growing conversation, not by tool definitions (§4.3).
* **Latency.** Per-call duration is already recorded (`duration_ms`,
  `bin/agent.py:1852-1853`) in the transcript; median call latency is
  **not measurable from committed data** (no transcript corpus is committed).
* **Cycle-level cost.** The supervisor's cycle budget counts only
  `tokens_out` of collected workers ("the review run's tokens_out counts
  toward the cycle budget", `prompts/backlog-supervisor.md` step 4b;
  `config/deployment.example.json` → `workers.cycle_tokens_out_budget`), so
  **prompt-token cost — the dominant term — is not budgeted per cycle**.

### 5.3 One proposed randomized split (pre-registered, quality check fixed in advance)

**Question.** Does routing "cheap-eligible" briefs to a stronger tier raise
quality enough to pay for the extra credits — or is the cheap tier's cost
advantage already buying the same quality?

**Design (single split, worker role only, no prompt/model/effort change to any
role's configuration):**

* **Population:** worker dispatches whose brief the supervisor already
  classified as *small and fully specified* (the `cheap` tier's stated use,
  `prompts/backlog-supervisor.md:9`).
* **Randomisation:** per eligible dispatch, coin-flip the tier —
  **arm A** `cheap` (MiniMax-M2.5-highspeed / glm-5.3-flashx) vs **arm B**
  `balanced` (MiniMax-M2.7 / glm-5.3-flash). The assignment is recorded in
  the ledger row (the ledger already carries `tier` and `providers_used` —
  `examples/worker_ledger.example.jsonl`). Everything else held fixed: same
  prompt, same brief, same `--max-steps` (60), same tool set, same output cap,
  same merge policy. **No prompt, model-default, effort or tool change is
  proposed** — only which of two already-shipped tiers a dispatch lands on.
* **Pre-registered window:** `min_sample: 20` runs per arm, `min_weeks: 2`,
  matching the repo's existing experiment-row convention
  (`examples/experiments.example.jsonl`; `docs/EXPERIMENTS.md` §6 as quoted in
  `docs/proposals/harness-tune-experiment-registry.md:24-40`).
* **Primary metric (cost):** `tokens_out` per merged PR (median) — the metric
  the repo's own registry uses for the Context-Mode experiment
  (`examples/experiments.example.jsonl`, id `001`).
* **Guardrails (cost):** PR-opened rate; step-cap hit rate (the 33.7% measured
  in §3.1 must not rise in arm B).
* **Quality check — fixed IN ADVANCE, and *not* "number of findings":**
  1. **Acted-on rate (primary quality metric):** of the PRs produced by each
     arm, the fraction that were **merged** with **no shepherd `fix_attempt`
     and no `rerun`** within the 14-day window, and whose ledger `grade`
     (from `bin/grade_run.py`) is **≥ the arm-agnostic pre-registered floor**
     (to be fixed from the pre-split distribution of grades on the same
     population, before the split starts). This is an *outcome* metric
     (did the work get used), not a count of findings.
  2. **Blind-judged sample (secondary):** a random **20 merged PRs per arm**,
     graded blind to arm by the existing `bin/grade_run.py` rubric with the
     arm label stripped from the diff/trace, scored ≥ the pre-registered
     floor. Fewer findings is **not** by itself a quality signal — a diff with
     fewer findings but a lower acted-on rate is a loss, and the verdict must
     say so.
* **Verdict rule:** cost win only if arm B's acted-on rate is **not worse**
  (within a pre-registered tolerance band) *and* its blinded grade floor is
  met; otherwise the cheap tier stays. Verdict must be **stratified by repo**
  (an aggregate win with a per-repo loss is `inconclusive`, per
  `docs/proposals/harness-tune-experiment-registry.md:32-37`).
* **What it does not license:** this split tests *tier routing*, not caching,
  not prompt shape, not tool definitions. It cannot satisfy G1/G3.

---

## 6. Code Mode: which surfaces are large enough for search-plus-execute over a typed spec, and what sandbox it would need

### 6.1 Size check per surface (measured)

| Surface | Size | Tool-definition load | Verdict |
|---|---|---|---|
| worker tool set | 5 (+2) tools, 1,712 (+1,551) chars | ≈ 428 (+388) tokens | **Far too small.** Code Mode's premise is that loading every tool definition is expensive; here it is ≤ 1.5% of one prompt (§4.3). |
| worker's *tool output* per run | median 23,455 chars of tool output/run; median final prompt 53,178 tokens | — | This *is* the large surface — but it is **output**, not definitions. A code-mode spec would have to address output volume, i.e. it is the Context Mode problem (`bin/agent.py:305-330`, `docs/spikes/headroom-phase1.md`), already specced and gated OFF pending its live A/B. |
| supervisor prompt body | 53,336 chars ≈ 13,334 tokens (example config) | host-owned, unknown | The load is **prose**, not tool definitions — Code Mode does not apply to prose. |
| shepherd prompt body | 14,818 chars ≈ 3,705 tokens | host-owned, unknown | same |
| harness-tune prompt body | 20,272 chars ≈ 5,068 tokens | host-owned, unknown | same |
| the **repo** the worker edits | 56 `bin/` modules, 33,539 lines of Python; plus `prompts/`, `tests/`, `docs/` | — | **The one surface genuinely large enough for search-plus-execute over a typed spec** — but the repo **already has** that: `bin/codemap.py`'s `code_query` (off by default, `bin/agent.py:393`, `bin/codemap.py:207`) and an FTS5 index over transcripts (`bin/transcript_search.py`). |
| transcript corpus | 801 files / 32,977 steps in the frozen corpus (`docs/spikes/headroom-phase0.md`) | — | Also already indexed (`bin/transcript_search.py`). |

**Conclusion for item 6:** *no harness surface is large enough on the
tool-definition axis for a search-plus-execute-over-a-typed-spec to beat
loading the tool definitions.* The surfaces that are large enough are
(a) the worker's tool **output**, addressed by Context Mode rather than Code
Mode, and (b) the repo/transcript corpus, addressed by `code_query` and
`transcript_search.py`. Adding a Code-Mode surface would be a **new** tool
(additive context cost), not a subtraction.

### 6.2 The sandbox that would be required before executing generated code is safe

The repo is explicit that its current containment is **not** a sandbox:

* `bin/agent.py:790-800` — "So the guard raises the cost of a casual escape
  and makes the attempt visible in the transcript. It is **NOT** a security
  boundary: a worker that must be contained needs an **OS-level sandbox**."
* `config/deployment.example.json` → `workers.exec_guard._about`: "The guard is
  a coarse string check, **not a sandbox or a security boundary**."
* `Worker._safe` (`bin/agent.py:1161-1165`) confines *file paths* only; a shell
  pipeline, `python3 -c`, a network fetch or a subprocess that walks the
  filesystem itself all escape it (`bin/agent.py:783-790`).

Minimum sandbox for a Code-Mode exec surface (none of which exists in this
repo today — no container, bubblewrap, seccomp or namespace code is present):

1. **Process isolation**: a container or `bubblewrap`/`unshare` sandbox per
   execution, PID + mount + network namespaces, user namespace mapped to
   non-root.
2. **Filesystem**: read-only root; the worktree bind-mounted read-write
   (matching `Worker._safe`); `/tmp` scratch; no access to `~`,
   `~/.plan-coder` (which holds the credential-helper dir and state),
   `~/.cargo` credentials or `/proc`/`/sys` write paths.
3. **Network**: denied by default (no `gh`, no provider API from inside the
   sandbox). Any GitHub access must stay in the harness process, behind a
   capability-gated tool — a sandboxed code surface cannot call `gh`.
4. **Environment**: the credential scrub already implemented
   (`exec_guard_env`, `bin/agent.py:958-963`) must be applied *inside* the
   sandbox, not merely to the parent shell.
5. **Resources**: CPU/memory/PID caps and a wall-clock timeout, plus the
   existing output caps (`bin/agent.py:334-350`, `326-330`) so a runaway
   generated program cannot flood the context.
6. **Auditability**: every sandboxed execution must be logged with the same
   typed result taxonomy (`bin/agent.py:695-712`) and redacted
   (`_redact`, `bin/agent.py:672-693`) so the transcript stays reviewable.

Until 1–6 exist, a Code-Mode surface would have to be **proposal-only**: the
harness could ship a spec-shaped tool that *plans* an execution (search +
emit a typed call) while the actual execution still goes through the existing
guarded `exec`. That variant is worth measuring — but it is a new tool, and
per §6.1 the tool-definition side of the ledger is not where the money is.

---

## 7. Caveats honoured (and one contradiction recorded)

1. **No Anthropic cache semantics assumed.** The provider layer sends an
   OpenAI-style payload with **no cache-control field**
   (`bin/agent.py:1555-1557`); the only providers are MiniMax and z.ai
   (`bin/agent.py:55-76`). Anything about cache breakpoints, minimum cacheable
   prefix length, or cache-hit accounting for these providers is **not
   determinable from this repo** and is marked as such throughout (§1.4).
2. **Cloudflare-style numbers are a before/after split, not an experiment.**
   No Cloudflare reference exists anywhere in this worktree (zero-hit grep).
   The committed numbers that *resemble* before/after splits — e.g. the
   Context-Mode replay's "−26.36% of a replayed tool-heavy context"
   (`bin/agent.py:305-312`) — are **replays of a frozen corpus**, not
   controlled experiments, and are treated here as directional only. The
   randomized split proposed in §5.3 is the repo's first properly
   pre-registered test of a cost hypothesis, and even it is tier-routing only.
3. **Fewer findings is not a quality signal.** The goldfish brief-review
   rubric explicitly makes "the findings block the only deliverable"
   (`prompts/backlog-supervisor.md` step 4b) and this report treats a
   finding-count drop as *uninformative* by itself (§5.3 quality check).
4. **Contradiction recorded, not resolved:** `bin/agent.py:595-597` claims
   prompt tokens are "dominated by cache reads (a typical run shows ~2.3M in
   vs ~24k out)", while the code reads no cache-specific usage field and sends
   no cache directive. Treated as an **unverified claim** (§1.4).

---

## 8. Instrumentation gaps — exactly what would be needed

| Gap | Needed instrumentation (read-only, no behaviour change) | Where it would go |
|---|---|---|
| Cache hits / cache-read tokens per call | parse and log the provider's cache-specific usage fields (if any) alongside `prompt_tokens` | `bin/agent.py:1819-1821` (usage parsing), transcript step rows |
| Wasted-call fraction per run | already typed per call via `_tool_result_kind` (`bin/agent.py:695-712`) and already written to the transcript (`tool_result_kinds`, `bin/agent.py:1858`); needs a **committed** summary over the live corpus | `bin/headroom_phase0.py` already consumes it (`bin/headroom_phase0.py:765-767`) — extend its report with a per-run wasted-call ratio |
| Calls per run for the **scheduled** roles | a per-cycle call counter; the cron-run record hook already exists for tokens (`bin/tune_pass_cost.py:30-42`) but does not count calls, and the ledger it writes is not committed | `bin/tune_pass_cost.py` (+ a cycle counter), `bin/attention.py` (cycle grouping, `CYCLE_GAP_SECONDS = 1800`) |
| "Re-review with nothing new" in **calls** | per-cycle, per-PR action rows with an unchanged-state marker; `bin/attention.py` counts flag *presentations* but not redundant `checked` rows | `bin/attention.py` / `bin/shepherd_ledger.py` |
| Supervisor/shepherd **first block** | the host scheduler's session telemetry (system prompt, tool definitions, cache hits) — **outside this repo** | host side |
| Model/effect **latency** | `duration_ms` is already logged per step (`bin/agent.py:1852-1853`); needs the corpus committed | transcript |
| Per-role **effort** | the harness sends no effort field; the provider's default effort is unobservable from the payload | provider-side |

---

## Appendix A — reproduction

All commands were run from the repository root; outputs are quoted verbatim.

### A1 — rendered prompt bodies (example config)

```
$ python3 bin/render_prompts.py --config config/deployment.example.json --out /tmp/rendered
backlog-supervisor.md -> /tmp/rendered/backlog-supervisor.rendered.md (53336 chars)
harness-tune.md -> /tmp/rendered/harness-tune.rendered.md (20190 chars)
pr-shepherd.md -> /tmp/rendered/pr-shepherd.rendered.md (14746 chars)
```

(The `chars` figures printed by the renderer exclude the trailing newline;
file sizes on disk were 53,632 / 20,272 / 14,818 bytes. Token estimates in this
report use the 4-chars-per-token convention from
`docs/spikes/headroom-phase0.md`.)

### A2 — first-block identity and tool-definition size

```
$ python3 - <<'EOF'
import sys, json, hashlib
sys.path.insert(0, 'bin')
import agent
from codemap import CODE_QUERY_TOOL
sp = agent.SYSTEM_PROMPT
print("sha256 SYSTEM_PROMPT:", hashlib.sha256(sp.encode()).hexdigest())
base = list(agent.TOOLS)
print("sha256 tools(base):", hashlib.sha256(json.dumps(base).encode()).hexdigest())
full = base + [agent.CTX_READ_TOOL, CODE_QUERY_TOOL]
print("sha256 tools(full):", hashlib.sha256(json.dumps(full).encode()).hexdigest())
print("sha256 system+codemap:", hashlib.sha256((sp + "\n" + agent.CODE_MAP_PROMPT).encode()).hexdigest())
print("chars: system", len(sp), "system+codemap", len(sp + "\n" + agent.CODE_MAP_PROMPT))
print("chars: tools(base)", len(json.dumps(base)), "tools(full)", len(json.dumps(full)))
EOF
sha256 SYSTEM_PROMPT: 3f513465831ebfc0b0a26e925dcc9b1ca0646b00b56db10c30be88aa7480c514
sha256 tools(base): b0c6460e0122e62979b77cc5decdccef1aee260048c1367c6414a45c075194a5
sha256 tools(full): 2146ec492473a5c631465d455af1193875cff20fc9f23ae0550248b05f77107c
sha256 system+codemap: 95448ec0d44d979f53b50651963a4175588f3dd6983326a7b76ed64be4b50532
chars: system 1816 system+codemap 2212
chars: tools(base) 1712 tools(full) 3263
```

### A3 — cache-directive / cache-usage surface: zero hits

```
$ grep -rn "cache_control\|cached_tokens\|cache_read\|cache_creation" . \
    --include=*.py --include=*.md --include=*.json --include=*.yml | grep -v "^./.git"
(no output)
```

### A4 — worker calls/run and context shape, from the committed corpus

Script (run from the repo root; it reads only the committed report
`docs/spikes/headroom-phase0.md`):

```python
# /tmp/inference_cost_stats.py
import statistics
from collections import Counter
rows = []
for line in open("docs/spikes/headroom-phase0.md", encoding="utf-8"):
    if not line.startswith("| "):
        continue
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) != 15 or c[0] == "run_id" or set(c[0]) <= set("-: "):
        continue
    try:
        r = dict(run=c[0], repo=c[1], issue=int(c[2]), steps=int(c[3]),
                 final_in=int(c[4]), out=int(c[5]), exec_c=int(c[6]),
                 read_c=int(c[7]), list_c=int(c[8]), other_c=int(c[9]),
                 tool_tok=int(c[10]), share=float(c[11].rstrip("%")),
                 trunc=int(c[12]))
    except ValueError:
        continue
    rows.append(r)
def med(k): return statistics.median([r[k] for r in rows])
def pct(k, p): return sorted(r[k] for r in rows)[int(round(p * (len(rows) - 1)))]
print("runs parsed:", len(rows))
print("calls/run (steps): median %d  p90 %d  min %d  max %d" % (
    med("steps"), pct("steps", .90), min(r["steps"] for r in rows), max(r["steps"] for r in rows)))
cap = sum(1 for r in rows if r["steps"] >= 60)
print("runs at the 60-step cap: %d (%.1f%%)" % (cap, 100 * cap / len(rows)))
print("final prompt tokens_in: median %d  p90 %d" % (med("final_in"), pct("final_in", .90)))
print("completion tokens_out: median %d  p90 %d  max %d" % (
    med("out"), pct("out", .90), max(r["out"] for r in rows)))
print("tool-output chars per run: exec median %d  read_file %d  list_dir %d  other %d" % (
    med("exec_c"), med("read_c"), med("list_c"), med("other_c")))
print("tool-output share of final context: median %.2f%%  p90 %.2f%%" % (
    med("share"), pct("share", .90)))
print("harness truncation-cap hits per run: median %d  total %d" % (
    med("trunc"), sum(r["trunc"] for r in rows)))
print("repos:", Counter(r["repo"] for r in rows).most_common())
```

```
$ python3 /tmp/inference_cost_stats.py
runs parsed: 469
calls/run (steps): median 41  p90 60  min 2  max 60
runs at the 60-step cap: 158 (33.7%)
final prompt tokens_in: median 53178  p90 113086
completion tokens_out: median 21926  p90 66365  max 192981
tool-output chars per run: exec median 21626  read_file 1628  list_dir 0  other 201
tool-output share of final context: median 11.73%  p90 16.58%
harness truncation-cap hits per run: median 24  total 11677
repos: [('fluxion', 126), ('planar-nexus', 68), ('matchline', 63), ('building-ai-pocs', 45), ('staging-studio', 44), ('plan-coder', 43), ('portkit-v2', 35), ('armored-archer', 32), ('retrofit-copilot', 13)]
```

(469 of the report's 484 in-window rows have all fields parseable; the rest are
the rows the report itself lists as having a missing/empty field.)

### A5 — test suite

```
$ python3 -m pytest tests/ -q
2 failed, 874 passed, 2 skipped, 130 subtests passed in 87.35s (0:01:27)
FAILED tests/test_playbook.py::TestMatch::test_failure_class_and_path_match
FAILED tests/test_playbook.py::TestMatch::test_keyword_match - AssertionError...
```

The two failures are **pre-existing**, proven by the stale-test protocol
(`git stash -u` → re-run → `git stash pop`): with this report stashed, the
same two tests fail identically on the clean tree (`2 failed, 10 passed` for
`tests/test_playbook.py`). A docs-only diff introduces none.
