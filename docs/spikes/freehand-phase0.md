# Phase 0 — Freehand harness-overhead census and design (issue #205)

**Scope: measurement and design only.** No harness change, no prompt edit, no
config edit, no dispatch change. The only file this phase adds is this
report. Nothing in `prompts/`, `bin/`, `config/`, or `tests/` was touched, and
no Freehand (or any external) code was run.

Deliverables, in order:

1. **Static prefix census** (§2) — measured per run type, with the file and
   the counting command for every number.
2. **Meter footer A/B design** (§4) — design only, not implemented, not run.
3. **Frontier-only minimal-brief test design** (§5) — design only, not run.

Verdicts against the issue's three bars are in §6.

---

## 1. Method, and its limits

### 1.1 Token estimator

No tokenizer is available in this worktree and the environment budget forbids
installing one:

```
$ python3 -c "import tiktoken"; python3 -c "import transformers"
ModuleNotFoundError: No module named 'tiktoken'
ModuleNotFoundError: No module named 'transformers'
```

So tokens are estimated with the repo's own convention — **chars ÷ 4.0** —
declared at `bin/headroom_phase0.py:99` (`CHARS_PER_TOKEN = 4.0`) and reused in
`docs/spikes/headroom-phase0.md` ("chars per token (estimate) | 4.0"). Every
token number in this report is an **estimate with that convention**, not a
provider tokenizer count.

Known limits of the estimate (stated so nobody over-reads the numbers):

* 4.0 chars/token is calibrated for English prose. Tool-definition JSON is
  denser (≈3–3.5 chars/token), so the tool-schema token figures here are
  **upper bounds**; the prose figures (prompts, briefs, system text) are
  within roughly ±10%.
* Estimates are comparable to each other (same estimator on both sides of
  every ratio in this report), which is what the share calculations need.
* The one place in this report where **real** provider token counts are used
  is the denominator: `tokens_in` in `docs/spikes/headroom-phase0-runs.json`
  is the provider's own `usage.prompt_tokens` (see
  `docs/spikes/headroom-phase0.md` → "final tokens_in -- `tokens_in` of the
  last step of the run"), not an estimate. Mixing estimator and provider
  counts is stated explicitly wherever a ratio combines them (§3.3).

### 1.2 Commands run (exact, reproducible)

All commands were run from the repo root of this worktree
(`/home/hatch/workspace/fixtrees/plan-coder-worker-205`), read-only.

```bash
# template bodies, placeholder counts, rendered sizes (example config)
python3 /tmp/fh_measure.py     # scratch script; prints the JSON quoted below
```

The scratch script's content is reproduced in §1.3 so the numbers can be
re-derived without it. It only reads files inside this worktree and writes
nothing.

```bash
# per-step sizes inside each prompt body
python3 - <<'EOF'
import re, os
ROOT="."
def body(fn):
    t=open(os.path.join(ROOT,"prompts",fn),encoding="utf-8").read().splitlines()
    return "\n".join(t[t.index("---")+1:]).strip()
for fn in ("backlog-supervisor.md","pr-shepherd.md","harness-tune.md"):
    b=body(fn)
    idx=[(m.start(), m.group(0)) for m in re.finditer(r"(?m)^\d+[.)] ", b)]
    sizes=[]
    for i,(s,lab) in enumerate(idx):
        e=idx[i+1][0] if i+1<len(idx) else len(b)
        sizes.append((e-s, lab.strip()))
    sizes.sort(reverse=True)
    print(fn, "body_chars", len(b))
    for s,l in sizes[:5]:
        print("   step", l, "chars", s, "tokens_est", round(s/4))
EOF

# denominators: worker-run input volumes (provider tokens_in)
python3 - <<'EOF'
import json, statistics as st, math
d=json.load(open('docs/spikes/headroom-phase0-runs.json'))
rows=[r for r in d['rows'] if r['final_tokens_in']>0 and r['end_to_end_tokens_in']>0]
def q(vals,p):
    vals=sorted(vals); k=(len(vals)-1)*p; f=math.floor(k); c=math.ceil(k)
    return vals[f] if f==c else vals[f]+(vals[c]-vals[f])*(k-f)
fin=[r['final_tokens_in'] for r in rows]; e2e=[r['end_to_end_tokens_in'] for r in rows]
steps=[r['steps'] for r in rows]
print("rows kept",len(rows),"of",len(d['rows']))
print("final: median %.0f p25 %.0f p75 %.0f min %d max %d"%(st.median(fin),q(fin,.25),q(fin,.75),min(fin),max(fin)))
print("e2e: median %.0f p25 %.0f p75 %.0f"%(st.median(e2e),q(e2e,.25),q(e2e,.75)))
print("steps: median %.0f mean %.1f max %d"%(st.median(steps),st.mean(steps),max(steps)))
static=454+428+875          # system + tool defs + example brief, chars/4
print("static est tokens:", static)
sh=[static/f for f in fin]
sh2=[static*r['steps']/e for r,e in zip(rows,e2e)]
print("share of final ctx: median %.3f%% p75 %.3f%% p90 %.3f%%"%(st.median(sh)*100,q(sh,.75)*100,q(sh,.90)*100))
print("share of run total input: median %.3f%% p75 %.3f%% p90 %.3f%% max %.3f%%"%(
    st.median(sh2)*100,q(sh2,.75)*100,q(sh2,.90)*100,max(sh2)*100))
EOF
```

(The full output of this script is quoted in §3.3.)

### 1.3 The scratch measurement script (for reproduction)

```python
# /tmp/fh_measure.py — reads only; writes nothing
import json, os, re, importlib.util
ROOT = "/home/hatch/workspace/fixtrees/plan-coder-worker-205"
CPT = 4.0   # chars per token: bin/headroom_phase0.py:99 CHARS_PER_TOKEN

def body_of(path):
    text = open(path, encoding="utf-8").read(); lines = text.splitlines()
    cut = lines.index("---")          # header/body separator, see render_prompts.py
    return "\n".join(lines[cut + 1:]).strip(), text

# 1. template bodies + placeholder census
for fn in ("backlog-supervisor.md", "pr-shepherd.md", "harness-tune.md"):
    body, full = body_of(os.path.join(ROOT, "prompts", fn))
    print(fn, len(full.encode()), len(body), round(len(body) / CPT),
          len(re.findall(r"\{\{[a-zA-Z0-9_.]+\}\}", body)))

# 2. render with the EXAMPLE config (config/deployment.example.json),
#    using the repo's own renderer, bin/render_prompts.py
cfg = json.load(open(os.path.join(ROOT, "config", "deployment.example.json")))
spec = importlib.util.spec_from_file_location(
    "rp", os.path.join(ROOT, "bin", "render_prompts.py"))
rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
derived = rp.derived(cfg)
for fn in ("backlog-supervisor.md", "pr-shepherd.md", "harness-tune.md"):
    body, _ = body_of(os.path.join(ROOT, "prompts", fn))
    r = re.sub(r"\{\{([a-zA-Z0-9_.]+)\}\}",
               lambda m: rp.lookup(cfg, derived, m.group(1)) or m.group(0), body)
    static_len = len(re.sub(r"\{\{[a-zA-Z0-9_.]+\}\}", "", body))
    print(fn, "rendered", len(r), "static", static_len, "injected", len(r) - static_len)

# 3. harness system text and tool definitions (bin/agent.py)
src = open(os.path.join(ROOT, "bin", "agent.py"), encoding="utf-8").read()
system = re.search(r'SYSTEM_PROMPT = """(.*?)"""', src, re.S).group(1)
codemap = re.search(r'CODE_MAP_PROMPT = """(.*?)"""', src, re.S).group(1)
tools_src = re.search(r"TOOLS = \[.*?\n\]", src, re.S).group(0)
ns = {}; exec(compile(tools_src, "tools", "exec"), ns); tools = ns["TOOLS"]
print("system", len(system), "rules", len(system.split("Rules:", 1)[1]),
      "codemap", len(codemap), "tools_json", len(json.dumps(tools)),
      "tools_desc", len(json.dumps([t["function"]["description"] for t in tools])),
      "n_tools", len(tools))

# 4. worker brief examples (examples/BRIEF*.md)
for fn in sorted(os.listdir(os.path.join(ROOT, "examples"))):
    if fn.startswith("BRIEF"):
        t = open(os.path.join(ROOT, "examples", fn), encoding="utf-8").read()
        print(fn, len(t), round(len(t) / CPT))
```

---

## 2. Deliverable 1 — static prefix census

### 2.1 What "static prefix" means here

For a worker run the context is rebuilt every turn and re-sent every turn, so
the **static prefix** of a worker run is everything the harness re-sends
unchanged on every step:

* the harness system text (`bin/agent.py` `SYSTEM_PROMPT`, plus
  `CODE_MAP_PROMPT` when the code-map gate is on),
* the tool definitions (`bin/agent.py` `TOOLS`, plus `CTX_READ_TOOL` /
  `CODE_QUERY_TOOL` when their gates are on),
* the worker brief (`BRIEF.md`, read at `bin/agent.py:1769` and sent as the
  single user message).

For the three orchestration runs (supervisor, PR shepherd, weekly
harness-tune) the prompt template body *is* the static prefix: it is rendered
once and delivered as the run's task prompt.

### 2.2 Orchestration prompts (per cycle, not per step)

Template body = the file content after the `---` header/body separator (the
separator convention is `bin/render_prompts.py`, which renders only the body).
"Rendered" = the body with `{{token}}` placeholders substituted from
`config/deployment.example.json` via the repo's own renderer
(`rp.derived` + `rp.lookup`; every token resolved, no unresolved tokens).

| run type | file | file bytes | template body chars | body tokens (est) | placeholders (unique) | static template chars | injected config chars | injected tokens (est) | rendered chars | rendered tokens (est) |
|---|---|---|---|---|---|---|---|---|---|---|
| supervisor cycle | `prompts/backlog-supervisor.md` | 54,455 | 53,733 | **13,433** | 118 (35) | 51,478 | 1,858 | 464 | 53,336 | **13,334** |
| PR shepherd | `prompts/pr-shepherd.md` | 15,546 | 14,964 | **3,741** | 51 (14) | 13,957 | 789 | 197 | 14,746 | **3,686** |
| weekly harness-tune | `prompts/harness-tune.md` | 20,836 | 20,177 | **5,044** | 50 (10) | 19,329 | 861 | 215 | 20,190 | **5,048** |

Reading: the **template body is the heavy part** — injected deployment
config contributes 3.5% (supervisor), 5.3% (shepherd), 4.3% (harness-tune) of
the rendered size. Trimming the static prefix would mean trimming the
template prose, not the config injection.

Largest steps inside each prompt body (the step-level split the prompt
checkers use — `bin/prompt_check.py:181` `LENGTH_MAX = 20000`,
`bin/prompt_check_supervisor.py:46` `STEP_MAX_CHARS = 20000`,
`bin/prompt_check_harness_tune.py:43` `STEP_MAX_CHARS = 14000`):

| prompt | largest step | chars | tokens (est) |
|---|---|---|---|
| supervisor | step 4 (issue selection + briefing rules) | 18,809 | 4,702 |
| supervisor | step 7 (PR assembly) | 14,183 | 3,546 |
| supervisor | step 8 (ledger append) | 9,652 | 2,413 |
| shepherd | step 2 (CI triage / fix loop) | 6,758 | 1,690 |
| harness-tune | step 1 (inputs / evidence gathering) | 6,892 | 1,723 |

Supervisor step 4 alone is 4.7K estimated tokens — a third of that prompt's
prefix in one paragraph of briefing rules.

### 2.3 Worker run prefix (the per-run cost that repeats every step)

| component | source | chars | tokens (est) | always present? |
|---|---|---|---|---|
| harness system text | `bin/agent.py:187` `SYSTEM_PROMPT` | 1,816 | 454 | yes |
| — of which the "Rules:" block | same, `system.split("Rules:",1)[1]` | 1,639 | 410 | yes |
| tool definitions (JSON schema) | `bin/agent.py:219` `TOOLS` (5 tools) | 1,712 | 428 | yes |
| — of which tool descriptions | `t["function"]["description"]` joined | 588 | 147 | yes |
| — of which tool names | `t["function"]["name"]` joined | 60 | 15 | yes |
| code-map paragraph | `bin/agent.py:393` `CODE_MAP_PROMPT` | 395 | 99 | only when `WORKER_CODE_MAP=1` (`bin/codemap.py:266` `code_map_enabled`, off by default) |
| worker brief | `examples/BRIEF.example.md` | 3,500 | 875 | yes (per run) |
| worker brief (gap variant) | `examples/BRIEF.gap.example.md` | 2,702 | 676 | yes (per run) |
| worker brief (visual variant) | `examples/BRIEF.visual.example.md` | 2,897 | 724 | yes (per run) |

**Worker static prefix total** (system text + 5 tool schemas + the example
brief): **7,028 chars ≈ 1,757 estimated tokens**. With the code-map gate on:
7,423 chars ≈ 1,856 tokens.

Tool count carried by a default worker run: **5** (`exec`, `read_file`,
`write_file`, `edit_file`, `list_dir`). `ctx_read` joins only when stored
output is enabled (`bin/agent.py` comment: "OFF by default"), and `code_query`
only when the code map was built — so a default run is 5 tools, 7 tools with
both gates on.

The brief is the largest single component of the worker prefix (875 of 1,757
estimated tokens, 50%). The three shipped example briefs span 676–875
estimated tokens; a real brief is written at runtime by the supervisor
(supervisor step 4), so this is a **proxy**, not a measurement of a live
brief — named as such.

### 2.4 Context: the paper's audit numbers (quoted from issue #205)

The Freehand paper's audit of agent harnesses, as quoted in the issue, for
side-by-side reading only (not a measurement of this repo):

| harness | static prefix (paper) | tools (paper) |
|---|---|---|
| Codex | ~15.1K | 23 |
| Claude Code | ~8.5K | 22 |
| Gemini CLI | ~9.5K | 16 |
| Freehand | ~0.35K | 1 |

This repo's numbers against that table:

| this repo's run type | prefix (est) | tools | note |
|---|---|---|---|
| worker run (default) | ~1.76K | 5 | ~5× Freehand's prefix, ~1/9 of Codex's |
| worker run (both gates on) | ~1.86K | 7 | still ~1/8 of Codex's |
| supervisor cycle prompt | ~13.3K | n/a (main agent's tools) | same order as Codex's *entire* harness prefix |
| PR shepherd prompt | ~3.7K | n/a | below Claude Code's prefix |
| weekly harness-tune prompt | ~5.0K | n/a | below Claude Code's prefix |

The one number here that is in the paper's ballpark is the **supervisor
prompt**, not the worker harness: 13.3K estimated tokens is ~88% of Codex's
15.1K prefix, delivered once per supervisor cycle into a Codex-class main
agent that carries its own ~15.1K prefix on top.

---

## 3. Deliverable 1 (cont.) — the share of a typical worker run

### 3.1 Denominator

Per-run worker input volume is available in this worktree as provider-reported
counts in `docs/spikes/headroom-phase0-runs.json` (484 rows; window
2026-10-31 → 2026-11-14; `chars_per_token: 4.0`; corpus = worker
transcripts). 481 rows carry non-zero `tokens_in` (3 rows have zero tokens and
are excluded from ratio arithmetic).

| quantity | value | source |
|---|---|---|
| runs in window | 484 (481 with tokens) | `docs/spikes/headroom-phase0-runs.json` → `rows` |
| `final_tokens_in` (last step's prompt) | median **52,508** (p25 33,406 / p75 78,017; max 203,699) | same file, `rows[].final_tokens_in` (provider `usage.prompt_tokens`) |
| `end_to_end_tokens_in` (sum over the run's steps) | median **1,268,990** (p25 410,142 / p75 2,575,714) | same file, `rows[].end_to_end_tokens_in` |
| steps per run | median **41** (mean 38.1, max 60) | same file, `rows[].steps` |
| average input per step | median **31,463** tokens | `end_to_end_tokens_in / steps` |
| run cadence | 481 runs / 14 days ≈ **34 runs/day**; days are non-uniform (5, 5, 16, 11, 3, 30, 7, 8, 58, 6, 32, 93, 155, 52) | `rows[].mtime` per day |

Two denominators are used below, and both are stated:

* **D1 — final context**: the last step's prompt (`final_tokens_in`). The
  static prefix as a share of the context the worker ends the run with.
* **D2 — total run input**: `end_to_end_tokens_in` for the whole run. The
  static prefix is re-sent every step, so its share of what the run actually
  consumed is `static_tokens × steps / end_to_end_tokens_in`. This is the
  honest "share of per-run tokens" number and the one the kill bar is judged
  on.

### 3.2 The shares

Static prefix = 1,757 estimated tokens (system + 5 tool schemas + example
brief). Shares computed per run, then summarised over the 481 runs.

| denominator | median share | p75 | p90 | max |
|---|---|---|---|---|
| D1: of final context (`final_tokens_in`) | **3.35%** | 5.26% | 12.52% | — |
| D2: of total run input (`end_to_end_tokens_in`) | **5.58%** | 8.70% | 18.12% | 70.7% |

Per-step view: the static prefix is 5.58% of the median per-step input
(31,463 tokens).

The tail is real but small: the p90 run (18.1% of run input) is a short,
explore-heavy run (the 70.7% max is a 2-step run where the static prefix is
re-sent only twice against a tiny total).

### 3.3 The two numbers a reader is most likely to check

```
$ python3 - <<'EOF'   # (script in §1.2, quantiles included)
...
static est tokens: 1757
share of final ctx: median 3.346% p75 5.260% p90 12.521%
share of run total input: median 5.584% p75 8.699% p90 18.122% max 70.708%
EOF
```

---

## 4. Deliverable 2 — meter-footer A/B design (design only; NOT implemented, NOT run)

### 4.1 The intervention (specified, not built)

A footer appended to each worker turn's context by the harness, carrying:

```
[meter] turn 12/60 | ctx 41,203 tok | in 318,402 | out 21,880 | elapsed 00:04:12
```

fields: turn index, current context size, cumulative tokens in / out for the
run, elapsed wall time. Size estimate: ~30 tokens per turn.

Implementation site (named for Phase 1, **not** written here): the message
assembly in `bin/agent.py` (`messages = [{"role": "system", ...}, {"role":
"user", ...}]` around line 1788) would gain the footer as an appended block
on the user message each turn. Phase 0 changes nothing.

### 4.2 Pre-registration

| item | pre-registered value |
|---|---|
| population | worker runs on the same repos and the same issue class as the current mix (issue classes: code change / test fix / refactor; no new repo, no new issue type) |
| arms | **meter on** vs **meter off** (off = today's behaviour, byte-for-byte) |
| assignment | deterministic per run, not per issue: parity of `sha1(run_id)` — so the same issue retried lands in the same arm (avoids contamination) while runs stay balanced across repos/tiers |
| balance | 50/50; blocked by run id hash, stratified post hoc by repo and tier (`docs/METRICS.md` §1 principle 4: "Stratify or lie") |
| duration | two weeks of supervisor cycles (≈ 315 worker runs at the current cadence — see §4.3) |
| primary outcome | **steps to first edit** (median per arm) — the fastest signal that the footer changed behaviour |
| secondary outcomes | **empty-diff rate** (ledger `outcome == "failed:empty-diff"`), **tokens per opened PR** (ledger `tokens_out` of `pr_opened` rows), PR-opened rate (73.5% baseline) |
| guardrails | PR-opened rate must not drop; tokens_out per run must not rise >10%; no new failure class |
| analysis | Mann-Whitney U for steps-to-first-edit; two-proportion z-test for rates; report median + IQR and n per arm, and the stratified breakdown |
| stopping rule | no peeking; the analysis runs once, at the end of the two-week window, on the full assignment log |
| decision | pre-registered: meter ON is kept only if steps-to-first-edit improves **and** no guardrail regresses |

### 4.3 Sample size

**Run volume available in two weeks** (from files in this worktree):

* `docs/spikes/headroom-phase0-runs.json` → 481 worker runs in the 14-day
  window 2026-10-31 → 2026-11-14 (≈ **34 runs/day**, so ≈ 481 per two weeks).
* `docs/METRICS.md` §2 → 588 worker runs 2026-09-28 → 2026-11-14; **315 runs
  since Nov 1** (14 days) = 22.5/day.

These disagree (34/day vs 22.5/day) because the corpus window and the ledger
window cover different mixes (the corpus has a heavy 2026-11-13 tail of 155
runs). **Assumption stated explicitly:** the design assumes the *lower*,
conservative figure of **315 runs per two weeks → ≈157 runs per arm**; the
optimistic corpus figure would give ≈240 per arm. All power numbers below are
given for **157/arm** with the 240/arm figure in brackets.

**Baselines** (from `docs/METRICS.md` §2, measured 2026-11-14):

| baseline | value |
|---|---|
| PR-opened rate (all time) | 432/588 = **73.5%** |
| empty-diff failure class | **21** of 588 runs = **3.57%** |
| tokens_out per run | median **27.4k**; per merged PR median **29.7k** (n=173) |
| grade coverage | 247/588 = **42%** (grades started mid-stream) |

**Power (two-proportion, two-sided α=0.05, power 0.80; normal approximation):**

| comparison | n per arm needed | verdict at 157/arm |
|---|---|---|
| PR-opened 73.5% → 80% | 662 | **underpowered** |
| PR-opened 73.5% → 83% | 295 | **underpowered** |
| empty-diff 3.57% → 1% | 530 | **underpowered** |
| empty-diff 3.57% → 6% | 1,211 | **underpowered** |
| minimum detectable PR-rate move at 157/arm | **+12.7 pts** (73.5% → 86.2%) [240/arm: +10.5 pts] | only a very large effect |
| minimum detectable empty-diff move at 157/arm | **+12.0 pts** (3.6% → 15.6%) [240/arm: +10.0 pts] | only a very large *increase*; reductions are undetectable |

**Continuous outcome (steps to first edit).** Baseline spread is **not
measurable from this worktree** (`docs/METRICS.md` §3.1 lists "First-edit
step" as ◐ approximable from `grade_run.py` signals + transcripts, with only
42% grade coverage). With an assumed per-run sd of 8 steps (explicit
assumption), two-sided α=0.05, power 0.80:

| effect to detect | n per arm needed | two-week feasibility |
|---|---|---|
| 1 step | 1,005 | needs ≈ 89 days at 315 runs / 2 weeks — infeasible |
| 2 steps | 251 | needs ≈ 502 runs ≈ 22 days — **just past** two weeks |
| 3 steps | 112 | 224 runs ≈ 10 days — feasible |

**Verdict on the issue's second bar** ("the meter A/B proceeds to Phase 1
only if the design shows a measurable effect is detectable at a sample size
this loop produces in about two weeks of cycles"): with ≈157 runs per arm,
the pre-registered outcome set is only powered for (a) a ≥12.7-point move in
PR-opened rate, or (b) a ≥3-step move in steps-to-first-edit at an assumed
sd of 8. An empty-diff-rate reduction — the most likely place a context
footer would help — needs ~530 per arm, ≈ 3.4× the two-week volume. **The
meter A/B as designed does NOT clear the two-week detectability bar; it is
HOLD, not Phase 1.** And it is moot anyway: §6 shows the premise it would
test is already killed.

**Instrumentation gaps the design depends on** (must be closed in Phase 1, or
the outcome measures do not exist):

1. *Steps to first edit* is not a ledger field. The ledger row
   (`examples/worker_ledger.example.jsonl`) carries `steps: "34/60"` — used
   steps, not the first-edit step. It must be derived from the transcript's
   per-step machine manifest (`bin/grade_run.py`), which lives in the
   transcripts dir, **outside this worktree**.
2. *Tokens per opened PR* needs a ledger→PR join; `docs/METRICS.md` §2
   already does this join for the baseline (n=173 merged PRs).
3. *Empty-diff rate* exists in the ledger but at 3.57% baseline — too rare to
   be a two-week primary outcome.

### 4.4 What Phase 1 would need before running this

Close the three instrumentation gaps, snapshot the assignment log
(run_id → arm) so the analysis can be run blind, and fix the two-week
window's run count *before* starting (the power table above must be
recomputed from the actual cadence of the window being used).

---

## 5. Deliverable 3 — frontier-only minimal-brief test design (design only; NOT run)

### 5.1 Pre-registration

| item | pre-registered value |
|---|---|
| scope | **one** issue, run twice: once with a **Freehand-style minimal brief**, once with the **standard brief** |
| model | **frontier model only**, one fixed model id, same tier/route, same step cap, same provider chain |
| Freehand-style brief | short runtime description of the defect; **one** shell command to reproduce; the model keeps its own notes (no SCOPE/ROOM/PROOF/Code-discipline scaffolding, no acceptance-criteria bullet list) |
| standard brief | today's brief shape (SCOPE / ROOM / PROOF / acceptance criteria / verification commands / Code discipline — `examples/BRIEF.example.md`) |
| why frontier-only | the paper reports the **lower-tier reversal**: minimal briefing that helps frontier models *hurts* MiniMax/GLM runs. Per the issue's hard stop, minimal briefing is **permanently out of scope** for MiniMax/GLM worker runs; no evidence measured in this phase overturns that reversal. This test therefore runs on a **separate tap**, on a frontier model only, and its result may never be propagated to the cheap/balanced worker tiers. |
| n | 1 issue per arm — a **qualitative, pre-registered case study**, not a statistical experiment. No p-values; the bar is pass/fail on pre-registered criteria. |
| timing | runs only **after** this Phase 0 report is filed, on the separate tap, and only when the frontier route is available. Phase 0 does not schedule it. |

### 5.2 Pass bar (all must hold)

1. The minimal-brief run produces a **non-empty diff** (the empty-diff gate
   does not fire) **and** passes the repo's own test command.
2. It satisfies the issue's acceptance criteria as recorded in the report —
   verified by the same `bin/grade_run.py` grading the standard-brief run
   gets; the minimal-brief grade is **not lower** than the standard-brief
   grade.
3. Its total input (`tokens_in`) is **≤ 60%** of the standard-brief run's,
   and its `tokens_out` is **≤ 80%**.
4. Its steps-to-first-edit is **not more than 2 steps** worse than the
   standard-brief run.
5. It needs **no second attempt** (no retry, no escalation).

### 5.3 Kill bar (any one kills the minimal-brief path, frontier tier only)

1. The minimal-brief run ends with an empty diff, or fails the repo's tests.
2. Its grade is lower than the standard-brief run's.
3. Its `tokens_in` is **not** meaningfully below the standard-brief run's
   (i.e. the brief is not where the tokens are) — this is the most likely
   outcome, and it is the point of the test.
4. It needed a second attempt, or exceeded the step cap.

**Kill semantics:** a kill closes the minimal-brief path for the **frontier
tier only**. It does not license any change to the worker-tier briefs, and it
does not reverse the paper's lower-tier finding.

### 5.4 Explicitly not done in Phase 0

No minimal brief was written, no frontier run was dispatched, no tap was
opened, no config, prompt, or dispatch code was changed.

---

## 6. Verdicts against the issue's bars

### Bar 1 — "static prefix is a small share of per-run tokens ⇒ overhead concern is dead"

> *"If the census shows the static prefix is a small share of per-run tokens
> (say under 10% of a typical worker run's input), the overhead concern is
> dead: report that and close, no A/B work follows."*

**VERDICT: MET for worker runs — the prefix-overhead concern is dead; the
branch closes and no A/B work follows.**

* Static prefix of a worker run: **1,757 estimated tokens** (system text 454
  + tool schemas 428 + example brief 875), 5 tools (§2.3).
* Denominator **D2** (total billed run input, `end_to_end_tokens_in`, median
  1,268,990 over 481 runs in `docs/spikes/headroom-phase0-runs.json`):
  **5.58% median** (p75 8.70%) — **under 10%**.
* Denominator **D1** (final context, `final_tokens_in`, median 52,508):
  **3.35% median** (p75 5.26%) — **under 10%**.
* Both denominators are provider-reported `usage.prompt_tokens` from a
  worktree file, not an estimate. The numerator is an estimate (§1.1), and it
  is the largest plausible numerator: 1,757 tokens includes the full brief
  (the biggest single component) and the full tool schema.

**Conditional part — the orchestration runs.** The kill bar is written about
"a typical worker run's input", and that is what is measured above. For the
supervisor cycle the prefix is **13.3K estimated tokens** (§2.2), the same
order as Codex's whole 15.1K harness prefix from the paper — and it is
delivered into a Codex-class main agent that carries its own prefix on top.
**The share of a supervisor run's input is NOT measurable from this
worktree**: the only per-run token corpus available here
(`docs/spikes/headroom-phase0-runs.json`) contains *worker* runs only; there
are no supervisor or shepherd transcripts in this tree. The missing
measurement is named: **a supervisor/shepherd transcript corpus with
per-step `tokens_in`** (the same shape as the worker corpus; the transcripts
directory referenced in `docs/spikes/headroom-phase0.md` §Parameters lives
outside this worktree). Until that exists, the supervisor-prefix verdict is
**conditional**: the numerator is measured and large; the denominator is
unmeasured. Under the issue's bar, this conditionality does **not** reopen
the worker-side work — it only names the one place a future census could
still find overhead.

### Bar 2 — "the meter A/B proceeds to Phase 1 only if a measurable effect is detectable at a sample size this loop produces in about two weeks"

**VERDICT: NOT MET — HOLD. The meter A/B does not proceed to Phase 1.**

At the loop's two-week volume (≈315 runs → ≈157 per arm, from
`docs/METRICS.md` §2 and `docs/spikes/headroom-phase0-runs.json`):

* PR-opened rate: only a **≥12.7-point** move is detectable (needs 662/arm
  for 73.5% → 80%).
* Empty-diff rate (baseline 3.57%): a reduction to 1% needs **530/arm** —
  ≈3.4× the two-week volume — so the most plausible benefit of a context
  footer is **not measurable in two weeks**.
* Steps to first edit: **≥3 steps** (at an assumed sd of 8) is detectable;
  a 2-step effect needs 251/arm ≈ 22 days, just past the window; a 1-step
  effect needs 1,005/arm ≈ 89 days.

So the design is written and pre-registered (§4) but the detectability bar
fails, and it is moot under Bar 1 (the premise it would test — prefix
overhead — is already killed).

### Bar 3 — "the frontier minimal-brief test proceeds only on a separate tap after Phase 0 reports, and only ever on a frontier model"

**VERDICT: ELIGIBLE IN PRINCIPLE, NOT EXERCISED IN PHASE 0.** The design is
pre-registered in §5 with a pass bar and a kill bar. It may run only after
this report is filed, on a separate tap, on a frontier model only, and its
result may never be propagated to MiniMax/GLM worker runs (the paper's
lower-tier reversal stands; nothing measured here overturns it). No tap was
opened, no brief was written, no run was dispatched in Phase 0.

---

## 7. What Phase 0 changed, and what it did not

* **Changed:** this file, `docs/spikes/freehand-phase0.md` (new).
* **Not changed:** `prompts/`, `bin/`, `config/`, `tests/`, and every other
  existing file. `config/deployment.local.json` was never read or written
  (the census renders from `config/deployment.example.json`).
* **Not run:** Freehand, any external code, any worker run, any dispatch.

### Reproduction

```bash
python3 /tmp/fh_measure.py          # census JSON (script in §1.3)
python3 -m pytest tests/ -q         # suite: unchanged, docs-only change
git status --porcelain             # exactly one new file
```

### Test suite

```
$ python3 -m pytest tests/ -q
2 failed, 874 passed, 2 skipped, 130 subtests passed in 78.97s (0:01:18)
FAILED tests/test_playbook.py::TestMatch::test_failure_class_and_path_match
FAILED tests/test_playbook.py::TestMatch::test_keyword_match
```

Both failures **predate this change** — proved with the stale-test protocol
(the change is documentation-only, so nothing else could have caused them):

```
$ git stash -u -q && python3 -m pytest tests/test_playbook.py -q
2 failed, 10 passed in 0.35s
FAILED tests/test_playbook.py::TestMatch::test_failure_class_and_path_match
FAILED tests/test_playbook.py::TestMatch::test_keyword_match
$ git stash pop
```

The same two failures occur with this report stashed (i.e. on the clean
`main` tree) and with it present: **not a regression from Phase 0**.

```
$ git status --porcelain
?? docs/spikes/freehand-phase0.md
```

Exactly one new file, as required.
