# Omega keepers Phase 0: durable run leases and idempotency, memory audit receipts

Issue: plan-coder #232, Phase 0 only. Pointer: #231 (Omega, Future AGI; verdict there
stays mine, do not adopt). This report is design and evidence only. No harness code,
prompt, or cron file was changed by this spike.

**Verdict, Part A: PROCEED (narrow).** Only the persistent idempotency registry
proceeds, with the claim scoped to (repo, issue, phase) and held through
collection, merge, and an awaiting operator verdict state. The lease half, as
pitched in #231, is KILL: tested against the two duplicate dispatch
incidents, a lease scoped to a run or step, expiring when that run finishes,
would have prevented neither merge, because neither duplicate was concurrent
with the original run. Both second reports reached merge while the originals
awaited Alex's verdict.

**Verdict, Part B: PROCEED (narrow).** A hash chain over the append only ledgers,
plus a hash sealed erasure receipt anchored outside the ledger, adds tamper
evidence the current ledgers cannot provide, at the cost of one small module and
no new service. The signed half is KILL: the harness has no signing key custody
story, and a self signature from a single operator system proves nothing a hash
seal plus an external anchor does not.

Every factual claim below is labelled by source: gh state (read live on
2026-12-17), harness code (read from `~/workspace/skills/plan-coder/bin/` and the
repo templates in `prompts/`), ledger rows (read from the state dir), or
inference. Where evidence could not be found, the report says so instead of
filling the gap.

---

## 1. The current lifecycle, mapped

Read from `prompts/backlog-supervisor.md`, `prompts/pr-shepherd.md`, and the
`bin/` sources named in each row.

| Step | Mechanism today | Source |
|---|---|---|
| Submit | Supervisor selects an open issue, checks it is not gated, closed, already done, or covered by a waiver | supervisor prompt, step 3 |
| Persist | Run state in `workers.json` (status, repo, issue, branch, workdir, brief, started_at, pr, tokens); state saves only through `bin/state_write.py` (validate, rotating backup, atomic replace) | supervisor prompt step 1; `state_write.py` header |
| Claim | Implicit only. A slot in `workers.json` with status working, collecting, escalated, or split_suggested means the issue is taken. There is no claim record, no claim token, and no lease field | supervisor prompt steps 1 and 3 |
| Checkpoint | Partial. Stale rules act as informal expiry: status working or collecting older than 4 hours with no report is reset; status collecting older than 1 hour is reset to working. Escalated and split_suggested entries are exempt | supervisor prompt step 1 |
| Work | One worker per issue, one worktree per worker, branch `worker/<issue>-<slug>`; `bin/worktree_slots.py` optionally retains worktrees per (repo, issue) | supervisor prompt; `worktree_slots.py` header |
| Dispatch guard | Prompt level checks: skip an issue with an already open PR (`gh pr list --search "#<issue>"`); skip an issue with a live worker; `bin/ledger_check.py` exits non zero only when an issue has 2 or more failed ledger rows and no pr_opened row | supervisor prompt step 3; `ledger_check.py` docstring and code |
| Run identity | `agent.py --run-id` is a free form caller supplied string (convention `<repo>-<issue>-<timestamp>`), used for the transcript filename. It is not checked for uniqueness anywhere | `agent.py` argument handling |
| Collect | Supervisor reads `WORKER_REPORT.md`, verifies the manifest against git, re-runs tests, opens the PR, registers it in `shepherd.json`, appends one row to `worker_ledger.jsonl` | AGENTS.md run lifecycle; supervisor prompt steps 6 to 8 |
| Approve and merge | Shepherd merges under the aggressive merge policy, or flags NEEDS ALEX. Since the Dec 13 incident, the shepherd prompt and the plan-coder skill carry a textual rule: hold a duplicate PR for Alex, never merge it under aggressive mode | shepherd prompt merge policy; skill file |
| Receipt | `bin/receipt.py` seals a per PR receipt with a SHA-256 hash of its canonical body at terminal disposition. The file header states plainly that the seal is a hash, not a signature: it proves the receipt was not edited after sealing, nothing about whether its facts were true. Sealed hashes are indexed in `receipts_ledger.jsonl` | `receipt.py` header and seal code |
| Trigger | Shepherd writes `pending_trigger` into `shepherd.json`; the main agent relays it exactly once and clears it. This is the one place the harness already specifies an exactly once handoff, and it is prompt specified, not code enforced | shepherd prompt step 4 |

Two observations drive both parts of this report:

1. Concurrency is already handled, coarsely but adequately, by the `workers.json`
   status field plus the 1 hour and 4 hour stale rules. That is a lease in all
   but name, with expiry tuned to worker runtimes.
2. Nothing in the chain is mechanically keyed to the unit of work. The unit
   (repo, issue, phase) appears in branch names, run ids, and ledger rows as
   convention, but no code refuses a second dispatch, a second PR, or a merge
   because a first one already exists for the same unit. Every guard against
   duplicates is a prompt instruction to check, not a check that can fail closed.

---

## 2. Part A evidence: the two duplicate incidents

All timestamps and states in this section are gh state read on 2026-12-17,
plus ledger rows quoted from the state dir.

### Case 1: issue #211 (Git refs as the state store)

- Original run: PR #213, branch `worker/211-git-refs-state-phase0`, created
  2026-12-11T05:09:51Z. State today: still OPEN, unmerged.
- Duplicate run: PR #215, branch `worker/211-git-refs-state-store`, created
  2026-12-11T23:06:06Z, about 18 hours later. Verdict in its body: narrow
  PROCEED to a Phase 1 proposal.
- Shepherd ledger, 2026-12-11T23:23:58Z: PR #215 logged `merged_by_shepherd`,
  UNSTABLE only from pre-existing test failures verified on clean main. The
  merge closed issue #211 (closed 2026-12-11T23:23:53Z) while PR #213, the
  original report for the same issue and phase, sat open. It is still open.

### Case 2: issue #210 (failure driven harness edit proposals)

- Original run: PR #212, branch `worker/210-harness-editor-phase0`, created
  2026-12-11T04:59:23Z. Verdict in its body: KILL, per the issue's
  pre-registered bars. State today: CLOSED, never merged.
- Duplicate run: PR #220, branch `worker/210-harness-edit-phase0`, created
  2026-12-13T04:57:22Z, about 48 hours later. Verdict in its body: PROCEED to
  a Phase 1 proposal, the opposite of the original.
- Shepherd ledger, 2026-12-13T05:21:54Z: PR #220 logged `merged_by_shepherd`,
  clean base verified. The merge closed issue #210. The KILL in PR #212 was
  never reconciled before the duplicate merged.

### What the ledgers do not show

The worker ledger contains exactly one row each for issues #210 and #211, and
both rows are the duplicate runs (run ids `plan-coder-210-1797136865`,
ts 2026-12-13T04:57:00Z, and `plan-coder-211-1797028795`, ts
2026-12-11T23:10:41Z, both outcome pr_opened). No worker ledger row for either
original run was found. Whether the originals were collected through a route
that skipped the ledger append, or their rows were recorded elsewhere, could
not be verified from the state dir. This gap matters for the spec below: any
registry that lives only in the worker ledger inherits a hole exactly where
the incidents happened, namely dispatches that did not pass through the
standard collection path.

### Failure mode, stated plainly

Neither incident was a concurrency failure. In both cases the original work
was finished and visible as an open PR when the duplicate was dispatched, and
in both cases the harmful step was not the duplicate run itself (wasted tokens,
roughly one balanced run each) but the duplicate PR being merged while the
original was still open, in case 2 against a standing KILL verdict. The checks
that should have caught this existed as prompt text (skip an issue with an
already open PR; reconcile verdicts before dispatch and before merge), but
nothing mechanical enforced them at dispatch, at PR registration, or at merge.

---

## 3. Part A spec: persistent idempotency registry, no lease

### 3.1 What is killed, and why

A formal lease layer (claim records with expiry, renewal, and fencing tokens,
in the Omega submit, persist, claim, checkpoint, approve, resume style) is
KILL for this harness:

- Tested against both incidents, it prevents neither. Any lease consistent
  with the existing stale rules (1 to 4 hours) expires long before an 18 hour
  or 48 hour duplicate arrives. A lease long enough to span 48 hours would
  block legitimate re-dispatch after a failed or abandoned run, which the
  retry guard already handles with better information.
- The concurrency it would formalize is already covered by the `workers.json`
  status field and the stale rules (section 1, observation 1).
- It adds states the harness does not need, against the issue's kill criterion
  of restating what the harness already guarantees.

### 3.2 The spec that proceeds

One new concept: a **unit key**, recorded persistently, checked mechanically
at three points.

Unit key: `<repo>#<issue>:<phase>`, where phase is `phase0`, `phase1`, or
`build`. The key is derived from data the harness already carries (repo,
issue, branch slug) and needs no new identifier scheme; run ids stay as they
are.

Registry: one append only JSONL file in the state dir, `dispatch_ledger.jsonl`,
written with the same conventions as the existing ledgers. One row per event:

```json
{"ts": "...", "unit": "plan-coder#210:phase0", "event": "dispatched",
 "run_id": "...", "route": "supervisor|main-agent|manual",
 "branch": "worker/210-...", "pr": null}
{"ts": "...", "unit": "plan-coder#210:phase0", "event": "pr_opened",
 "run_id": "...", "pr": 212, "verdict": "KILL"}
{"ts": "...", "unit": "plan-coder#210:phase0", "event": "disposed",
 "pr": 212, "disposition": "held_for_alex|merged|closed_unmerged",
 "supersedes": null}
```

Events: `dispatched`, `pr_opened` (with the report verdict when the PR is a
Phase 0 report), `disposed`. A unit is **live** when it has a `pr_opened`
event with no later `disposed` event. A unit is **verdict locked** when a
`pr_opened` event carries a verdict and no disposition has recorded Alex
disposing of it.

Claim scope, per the Dec 17 scope amendment on #232: the claim on a unit key
is held through collection, through merge, and through an awaiting operator
verdict state. It does not expire while a report PR for that key is open or
a verdict is pending, however long Alex takes to rule. This wider scope is
the whole point of the design: the Dec 11 and Dec 13 failures were not
concurrent double execution of one step, they were second report PRs
reaching merge while the originals awaited Alex's verdict, and a claim that
expires when a run finishes would not have prevented either merge (section
3.3). Expiry and recovery apply only to a claim with no live worker, no open
report PR, and no pending verdict. That narrow expiry case is the abandoned
dispatch: a `dispatched` event with no `pr_opened` event and no live worker
past the existing stale window, reconciled by a `disposed` row as described
under recovery rules below, never by a timer deleting a claim that a report
PR or a pending verdict still holds.

Three mechanical checks, each a small extension of machinery that exists:

1. **Dispatch check.** Extend `bin/ledger_check.py` (or a sibling invoked from
   the same place in the supervisor prompt) to exit non zero when the unit is
   live or verdict locked, in addition to its current failed retry rule. Every
   dispatch route, including a direct main agent dispatch, must append the
   `dispatched` row first; a route that does not write the row is the known
   hole from section 2, so the Phase 1 proposal must include a way to detect
   a worker branch or open PR for the unit that has no registry row, and
   backfill it as live. The gh side check already exists in prompt text
   (`gh pr list --search`); Phase 1 makes it part of the same script so the
   registry cannot silently diverge from GitHub.
2. **Registration check.** When the supervisor registers a PR in
   `shepherd.json`, a second live PR for the same unit is refused registration
   as a normal tracked PR and is instead recorded as a duplicate hold
   (NEEDS ALEX), with the first PR named. This is the current textual rule,
   moved to the registration step where the state is written.
3. **Merge check.** Before merging any report PR, the shepherd checks the
   claim registry for the unit key: if another PR for the same unit exists
   in any state with an unreconciled verdict, or a live original is still
   open or awaiting Alex's verdict, the second report is held for Alex
   instead of merging on CI alone. CI green, including clean base verified,
   never clears the hold. This codifies the lesson already written into the
   skill file after PR #220 merged.

Recovery rules: the registry is append only, so recovery is replay. If the
registry file is lost, it is rebuilt from the worker ledger plus a gh scan
for `worker/*` PRs, exactly the reconstruction route `state_write.py`'s
header describes for the state files. A claim is eligible for expiry
reconciliation only when it has no live worker, no open report PR, and no
pending verdict; it is then marked disposed by a reconciliation row, never
by editing history. A claim held by an open report PR or a pending verdict
is never expired by reconciliation, however old it is.

Fit check, stated plainly as the amendment asks: the wider claim scope does
fit the existing machinery. Holding a claim through an awaiting verdict
state needs no timer, no renewal, and no new service; it is one more event
type and a disposition row that only Alex's verdict can produce, which is
the same shape as the existing escalated and split_suggested entries in
`workers.json` that the stale rules already exempt from expiry. What a
step level lease alone cannot fix is precisely these duplicate merges, and
this report claims no prevention from a step level lease (section 3.1). The
prevention claimed in section 3.3 comes only from the persistent unit key,
the awaiting verdict hold, and the shepherd merge check.

### 3.3 Honest test against the incidents

- Case 1 (#211): the dispatch check would have flagged the second dispatch
  only if the original run's events were in the registry. Given the missing
  ledger rows in section 2, that is not guaranteed for the route the original
  took, which is why the backfill requirement is part of the spec and not an
  afterthought. The registration and merge checks would have caught it
  regardless: PR #213 was open and live when PR #215 arrived, so #215 would
  have been held as a duplicate instead of merged. The wasted duplicate run
  might still have happened; the harmful merge would not.
- Case 2 (#210): same shape, stronger result. PR #212 carried a KILL verdict,
  so the unit was verdict locked. PR #220 would have been held at
  registration and at merge until Alex disposed of the KILL. The conflicting
  PROCEED could not have silently superseded it.
- What the spec does not do: it does not stop two routes from starting work
  in the same minutes (the existing status field and worktree isolation cover
  that), and it does not judge which of two reports is right. It only
  guarantees the second one cannot be merged past the first without Alex.

### 3.4 Bar check, Part A

- Closes a real, evidenced failure mode: yes, the duplicate merge, evidenced
  by two incidents with gh and ledger records (section 2). The lease variant
  of the same idea closes none, and is killed inside this verdict.
- Fits the existing machinery without a rewrite: yes. One new append only
  file, one extended check script, and two checks at steps that already read
  and write state. No change to `state_write.py`, no new service, no runtime.
- Kill criteria: the registry is not a restatement of an existing guarantee,
  because the existing guarantee is prompt text that failed twice in three
  days. It is checkable against both past incidents (section 3.3) and by
  unit tests on the check script.

**Part A verdict: PROCEED (narrow), to a Phase 1 proposal for the idempotency
registry only. The lease design does not proceed.**

---

## 4. Part B evidence: what the ledgers guarantee today

- `worker_ledger.jsonl` and `shepherd_ledger.jsonl` are plain append only
  JSONL. Append only is a convention of the writers, not a property of the
  files: any process that can write the state dir can edit or delete a
  historical row, and nothing in the current tooling would detect it. The
  weekly tuning pass reads these ledgers as its loss signal, so an undetected
  edit poisons tuning, not just history.
- `bin/receipt.py` is the one tamper evident artifact today, and it covers
  per PR receipts only. Its seal is a SHA-256 hash of the receipt body; the
  header is explicit that this is not a signature. A sealed receipt file
  edited after sealing fails `receipt.py verify`, but the seal lives in the
  same file as the body, so the protection rests on the hash being recorded
  elsewhere, which `receipts_ledger.jsonl` does (it indexes `seal_sha256`
  per receipt). That cross reference is the pattern Part B generalises.
- The memory forget flow (the forget skill) already produces a receipt like
  artifact: `~/workspace/memory/forget/pending.json` lists the claim ids and
  the exact citations removed or rewritten, with verification metadata only
  and the forgotten text kept out. It is a plain JSON file, unsigned and
  unhashed, and nothing anchors it after the cleanup completes. A later
  reader cannot verify that the file they see is the file the cleanup wrote,
  and there is no record format at all for a correction (a claim replaced,
  not removed).

Gap, stated plainly: today there is no way to prove a ledger row or a forget
record was not edited after the fact, except for sealed PR receipts. That is
the only gap Part B claims. Convenience, search, and audit theatre are not
claimed.

---

## 5. Part B design: hash chain plus anchored erasure receipt

### 5.1 What is killed, and why

Digital signatures are KILL for this design. The harness deliberately keeps
credentials in the environment or a credential helper, never in files the
harness reads (`receipt.py` and AGENTS.md both reflect this). A signing key
for ledger receipts would need custody, rotation, and a verifier story, and
in a single operator system the signer and the verifier are the same party,
so a signature adds no trust a hash seal plus an external anchor does not.
Omega's signed erasure receipt makes sense in a multi tenant product; it is
ceremony here.

### 5.2 The design that proceeds

One small module (working name `bin/chain.py`), no new service, no key.

**Chained ledger rows.** For the two main ledgers, each new row gains two
fields, computed by the append helpers that already exist
(`shepherd_ledger.py append`, and the worker ledger append at collection):

```json
{"ts": "...", "...existing fields...": "...",
 "prev_hash": "<sha256 of the previous row's canonical form>",
 "row_hash": "<sha256 of this row's canonical form, including prev_hash>"}
```

Canonical form: `json.dumps` with sorted keys and no whitespace, the same
canonicalisation `receipt.py seal_of` already uses. Genesis row uses a
`prev_hash` of 64 zeros. Rows written before the chain starts are a legacy
prefix: verification reports the chain as valid from the first chained row
and states the prefix length, rather than pretending the whole history is
chained.

**Verify.** `chain.py verify <ledger>` walks the file, recomputes each
`row_hash`, and reports the first row where the chain breaks, or the chained
row count and the current head hash. Editing, deleting, or reordering a
chained row breaks every later hash, so a single edit is detectable and
localisable to the first broken row. Honest limit: a writer who edits a row
and recomputes the whole chain defeats the chain alone. That is why the head
hash is anchored.

**Anchor.** At each shepherd terminal disposition and at each supervisor
collection, the current head hash of each ledger is written into the sealed
receipt for that disposition (receipts are already sealed and indexed in
`receipts_ledger.jsonl`). Rewriting ledger history then also requires
rewriting sealed receipts whose hashes are indexed in a second file, and a
Phase 1 option, not required, is posting the daily head hash to a GitHub
issue comment, which puts one copy outside the state dir entirely.

**Erasure and correction receipt.** A new receipt type in the same format
family as `receipt.py`, written when the forget flow completes and when a
memory claim is corrected:

```json
{"kind": "erasure_receipt", "ts": "...",
 "subject_ref": "<hash of the subject identifier, never the content>",
 "claims_removed": ["<claim id>", "..."],
 "citations_removed": ["MEMORY.md#L7", "..."],
 "generated_media_removed": ["blob:<uuid>", "..."],
 "verification": {"method": "fresh memory search, 0 active hits",
                  "checked_at": "..."},
 "ledger_head_at_receipt": "<row_hash of the last ledger row>",
 "seal": {"sha256": "<hash of the canonical body, as in receipt.py>"}}
```

Rules carried over from the forget skill: identifiers and verification
metadata only, never the forgotten content; a correction receipt records the
replaced claim id and the replacing claim id, not either text. The receipt
is verifiable in two steps anyone can re-run: recompute the seal, and
re-run the verification search to confirm the claims are still absent.

### 5.3 Test against a concrete case

The design is checkable without any new incident, by a mutation test that
Phase 1 must include: take a copy of `shepherd_ledger.jsonl`, chain it,
then (a) edit one field in a middle row, (b) delete a row, (c) swap two
rows. Verification must fail in all three cases and name the first broken
row in case (a). A control copy, unedited, must verify clean. For the
erasure receipt, the test is the forget flow's own verification: a receipt
whose listed claims are still searchable is a failed receipt, by
construction.

There is no past tampering incident to test against, and this report does
not invent one. The Oct 2026 state file truncations (`workers.json`
2026-10-23, `shepherd.json` 2026-10-26, per the `state_write.py` header)
show the state dir's files do get damaged in practice; they were detected
because the files stopped parsing, which is exactly the failure a silent
edit would not produce.

### 5.4 Bar check, Part B

- Proves something the current ledgers cannot: yes, post hoc edit detection
  for ledger rows and a verifiable erasure record, neither of which exists
  today outside per PR receipts (section 4).
- Cost: one small module plus two fields in append helpers the harness
  already owns. No new service, no key custody, no runtime.
- Kill criteria: not a restatement (no chaining exists today), no new
  runtime or service, and checkable by the mutation test in section 5.3.
  The signed variant fails the cost and trust analysis and is killed inside
  this verdict.

**Part B verdict: PROCEED (narrow), to a Phase 1 proposal for the hash chain
and the hash sealed erasure receipt. Signatures do not proceed.**

---

## 6. Evidence notes and gaps

Read for this report: issue #232 and pointer #231 in full (gh); PRs #212,
#213, #215, #220 (gh titles, bodies, states, timestamps); `bin/state_write.py`,
`bin/worktree_slots.py`, `bin/ledger_check.py`, `bin/receipt.py` (header and
seal machinery), `bin/shepherd_ledger.py` (append and summary surface),
`bin/agent.py` (run id handling); `prompts/backlog-supervisor.md` and
`prompts/pr-shepherd.md` (lifecycle, guards, trigger rule); the repo
`AGENTS.md`; the forget skill; `worker_ledger.jsonl`, `shepherd_ledger.jsonl`,
`shepherd.json`, `workers.json`, and `receipts_ledger.jsonl` in the state dir
(read only); prior Phase 0 report patterns in PR #213 (`spikes/<slug>/REPORT.md`)
and PR #219 (`docs/` report plus prototype), and the retrospective style of
`docs/spikes/shepherd-snapshot-phase0-report.md`.

Not verified, stated plainly:

- No worker ledger rows for the original #210 and #211 runs were found
  (section 2). The route those runs took, and whether a row was written
  somewhere else, could not be established from gh or the state dir.
- Omega's own claims (durable runs, memory receipts) were taken from the
  #231 mining record, not re-verified against the Omega repo in this spike.
  Neither verdict depends on Omega's claims being true; both borrow only
  the design shapes.
- Token costs of the duplicate runs are not quoted, because the ledger rows
  for the originals are missing and the duplicates' rows do not separate
  report cost from total run cost in a way this report could verify.
- No prototype code was written. Phase 0 here is design and evidence only,
  per the issue limits; the mutation test in section 5.3 and the check
  script behaviour in section 3.2 are Phase 1 deliverables, not results.

## 7. Summary for the Phase 1 decision

| Part | Verdict | What proceeds | What does not |
|---|---|---|---|
| A | PROCEED (narrow) | Persistent unit key idempotency registry; dispatch, registration, and merge checks | Leases, claim tokens, fencing |
| B | PROCEED (narrow) | Hash chained ledger rows; anchored, hash sealed erasure and correction receipts | Signatures and any key custody scheme |

Either part can be approved independently. Neither requires the other, and
neither authorises Omega adoption, a harness rewrite, or any cron change.
Phase 1 for either part is a separate proposal and a separate go from Alex.
