/**
 * Read-only aggregation layer for the Phase 0 pixelgui dashboard spike.
 *
 * This module is deliberately free of any pixel/terminal dependency so
 * that it can be imported and exercised headlessly (see `src/check.ts`).
 * It only ever READS the state dir; it never writes, never creates and
 * never repairs anything.
 *
 * Aggregation semantics are copied from `bin/dashboard.py` (the same
 * repo, read-only reference):
 *   - `IN_FLIGHT_STATUSES` == dashboard.py `IN_FLIGHT_STATUSES`
 *     ("working", "collecting")
 *   - `NEEDS_ACTIONS` == dashboard.py `NEEDS_ACTIONS`
 *     ("needs_alex", "needs_operator")
 *   - `MERGE_ACTIONS` == `bin/shepherd_ledger.py` `MERGE_ACTIONS`
 *     ("merged", "merged_by_shepherd")
 *   - `CYCLE_SECONDS` == dashboard.py `CYCLE_SECONDS` (2h cycle bucket)
 *   - `prKey` == dashboard.py `pr_key`
 * Divergences are documented in REPORT.md.
 */
import { readFileSync, existsSync } from "node:fs";
import { join } from "node:path";

export const WORKERS_FILE = "workers.json";
export const SHEPHERD_FILE = "shepherd.json";
export const WORKER_LEDGER_FILE = "worker_ledger.jsonl";
export const SHEPHERD_LEDGER_FILE = "shepherd_ledger.jsonl";

/** dashboard.py: IN_FLIGHT_STATUSES */
export const IN_FLIGHT_STATUSES = ["working", "collecting"];
/** dashboard.py: NEEDS_ACTIONS */
export const NEEDS_ACTIONS = ["needs_alex", "needs_operator"];
/** bin/shepherd_ledger.py: MERGE_ACTIONS */
export const MERGE_ACTIONS = ["merged", "merged_by_shepherd"];
/** dashboard.py: CYCLE_SECONDS (the supervisor's ~2h cycle) */
export const CYCLE_SECONDS = 2 * 60 * 60;
/** dashboard.py: AGE_KEYS -- the timestamps a tracked PR may carry. */
export const AGE_KEYS = ["added_at", "tracked_at", "first_seen", "opened_at", "started_at", "ts"];

export type Row = Record<string, unknown>;

/** dashboard.py: read_json -- a missing/broken file reads as null. */
export function readJson(path: string): Row | null {
  try {
    const data = JSON.parse(readFileSync(path, "utf8"));
    return data && typeof data === "object" && !Array.isArray(data)
      ? (data as Row)
      : null;
  } catch {
    return null;
  }
}

/** dashboard.py: read_jsonl -- unparsable lines are skipped, never fatal. */
export function readJsonl(path: string): Row[] {
  const rows: Row[] = [];
  let raw: string;
  try {
    raw = readFileSync(path, "utf8");
  } catch {
    return rows;
  }
  for (const line of raw.split("\n")) {
    const text = line.trim();
    if (!text) continue;
    try {
      const row = JSON.parse(text);
      if (row && typeof row === "object" && !Array.isArray(row)) rows.push(row as Row);
    } catch {
      // skip
    }
  }
  return rows;
}

/** dashboard.py: worker_entries -- accepts a dict-of-entries or a list. */
export function workerEntries(workers: Row | null): Row[] {
  if (!workers) return [];
  // dashboard.py worker_entries: a missing/invalid "workers" key falls
  // back to the top-level dict itself (the real workers.json is flat,
  // keyed by worker slot) -- supervisor fix at collection, 2026-12-16:
  // without this fallback panel 1 read 0 on every real state dir.
  const raw =
    workers.workers && typeof workers.workers === "object" ? workers.workers : workers;
  const entries: Row[] = [];
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    for (const [runId, value] of Object.entries(raw as Record<string, unknown>)) {
      const item = value && typeof value === "object" ? { ...(value as Row) } : {};
      if (item.run_id === undefined) item.run_id = runId;
      entries.push(item);
    }
  } else if (Array.isArray(raw)) {
    for (const value of raw) {
      if (value && typeof value === "object") entries.push({ ...(value as Row) });
    }
  }
  return entries;
}

/** dashboard.py: tracked_prs -- accepts a dict of PRs or a list of URLs. */
export function trackedPrs(shepherd: Row | null): Row[] {
  if (!shepherd) return [];
  const tracked = shepherd.tracked_prs;
  const out: Row[] = [];
  if (tracked && typeof tracked === "object" && !Array.isArray(tracked)) {
    for (const [key, value] of Object.entries(tracked as Record<string, unknown>)) {
      const item = value && typeof value === "object" ? { ...(value as Row) } : {};
      if (item.pr_url === undefined) item.pr_url = key;
      out.push(item);
    }
  } else if (Array.isArray(tracked)) {
    for (const value of tracked) {
      if (typeof value === "string") out.push({ pr_url: value });
      else if (value && typeof value === "object") {
        const item = { ...(value as Row) };
        if (item.pr_url === undefined) item.pr_url = String(item.url ?? "");
        out.push(item);
      }
    }
  }
  return out;
}

/** dashboard.py: pr_number -- the trailing PR number of a PR URL. */
export function prNumber(value: unknown): string {
  const text = String(value ?? "").trim();
  if (!text) return "";
  const tail = text.replace(/\/+$/, "").split("/").pop() ?? "";
  return /^\d+$/.test(tail) ? tail : text;
}

/** dashboard.py: parse_ts -- ISO-8601 UTC timestamp -> epoch seconds. */
export function parseTs(value: unknown): number | null {
  if (typeof value !== "string" || !value) return null;
  const parsed = Date.parse(value.trim());
  if (Number.isNaN(parsed)) return null;
  return parsed / 1000;
}

/** dashboard.py: pr_key -- the join key of a shepherd ledger row. */
export function prKey(row: Row): string {
  const url = String(row.pr_url ?? "").trim().replace(/\/+$/, "");
  if (url) return "url:" + url;
  const repo = String(row.repo ?? "").trim();
  const number = row.pr;
  if (repo && number !== undefined && number !== null && number !== "") {
    return `${repo}#${number}`;
  }
  return "";
}

function num(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    if (Number.isFinite(parsed)) return parsed;
  }
  return null;
}

export interface InFlightRow {
  runId: string;
  repo: string;
  issue: string;
  status: string;
  tokens: number | null;
  startedAt: string | null;
  pr: string;
}

export interface FunnelPr {
  key: string;
  pr: string;
  repo: string;
  actions: string[];
  flagged: boolean;
  merged: boolean;
  held: boolean;
  open: boolean;
}

export interface Snapshot {
  stateDir: string;
  generatedAt: string;
  window: {
    startIso: string;
    endIso: string;
    seconds: number;
    anchorIso: string | null;
  };
  workers: {
    present: boolean;
    total: number;
    inFlight: number;
    tokensInFlight: number;
    rows: InFlightRow[];
  };
  funnel: {
    open: number;
    needsAlex: number;
    held: number;
    merged: number;
    prs: FunnelPr[];
  };
  burn: {
    runs: number;
    tokensOut: number;
    tokensIn: number;
  };
  files: { name: string; path: string; present: boolean }[];
}

function iso(stamp: number | null): string {
  if (stamp === null) return "";
  return new Date(stamp * 1000).toISOString();
}

function maxTs(rows: Row[]): number | null {
  let best: number | null = null;
  for (const row of rows) {
    const stamp = parseTs(row.ts);
    if (stamp !== null && (best === null || stamp > best)) best = stamp;
  }
  return best;
}

/**
 * Build one snapshot of the state dir.
 *
 * "This cycle" == the epoch-aligned 2h bucket (`CYCLE_SECONDS`, the same
 * bucket size dashboard.py uses) that contains the newest ledger row of
 * either ledger.  Every funnel and burn number below is scoped to that
 * one window.
 */
export function buildSnapshot(stateDir: string, now: number = Date.now() / 1000): Snapshot {
  const workersPath = join(stateDir, WORKERS_FILE);
  const shepherdPath = join(stateDir, SHEPHERD_FILE);
  const workerLedgerPath = join(stateDir, WORKER_LEDGER_FILE);
  const shepherdLedgerPath = join(stateDir, SHEPHERD_LEDGER_FILE);

  const workersRaw = readJson(workersPath);
  const shepherdRaw = readJson(shepherdPath);
  const workerRows = readJsonl(workerLedgerPath);
  const shepherdRows = readJsonl(shepherdLedgerPath);

  // -- panel 1: workers in flight (dashboard.py IN_FLIGHT_STATUSES) ----
  const entries = workerEntries(workersRaw);
  const rows: InFlightRow[] = [];
  let tokensInFlight = 0;
  for (const entry of entries) {
    const status = String(entry.status ?? "unknown");
    if (!IN_FLIGHT_STATUSES.includes(status)) continue;
    const tokens = num(entry.tokens);
    if (tokens !== null) tokensInFlight += Math.trunc(tokens);
    rows.push({
      runId: String(entry.run_id ?? ""),
      repo: String(entry.repo ?? "(no repo)"),
      issue: entry.issue === undefined || entry.issue === null ? "" : String(entry.issue),
      status,
      tokens,
      startedAt: entry.started_at === undefined ? null : String(entry.started_at),
      pr: entry.pr === undefined || entry.pr === null ? "" : String(entry.pr),
    });
  }
  rows.sort((a, b) => (a.repo + a.issue).localeCompare(b.repo + b.issue));

  // -- the cycle window -----------------------------------------------
  const anchor = Math.max(
    ...[maxTs(shepherdRows), maxTs(workerRows)].filter((v): v is number => v !== null),
    Number.NEGATIVE_INFINITY,
  );
  const hasAnchor = Number.isFinite(anchor);
  const windowStart = hasAnchor ? Math.floor(anchor / CYCLE_SECONDS) * CYCLE_SECONDS : 0;
  const windowEnd = windowStart + CYCLE_SECONDS;
  const inWindow = (row: Row): boolean => {
    const stamp = parseTs(row.ts);
    return stamp !== null && stamp >= windowStart && stamp < windowEnd;
  };
  const shepherdWindow = shepherdRows.filter(inWindow);
  const workerWindow = workerRows.filter(inWindow);

  // -- panel 2: PR funnel over the window ------------------------------
  // One entry per distinct PR (dashboard.py pr_key / needs_queue):
  // a shepherd row is a polling event, not a PR.
  const byPr = new Map<string, FunnelPr>();
  for (const row of shepherdWindow) {
    const key = prKey(row);
    if (!key) continue;
    const action = String(row.action ?? "");
    let entry = byPr.get(key);
    if (!entry) {
      entry = {
        key,
        pr: String(row.pr ?? prNumber(row.pr_url)),
        repo: String(row.repo ?? ""),
        actions: [],
        flagged: false,
        merged: false,
        held: false,
        open: false,
      };
      byPr.set(key, entry);
    }
    entry.actions.push(action);
    if (NEEDS_ACTIONS.includes(action)) entry.flagged = true;
    if (MERGE_ACTIONS.includes(action)) entry.merged = true;
    if (action === "merge_conflicts") entry.held = true;
  }
  // PRs that shepherd.json tracks and that can be placed in the window
  // (they carry one of the AGE_KEYS timestamps) count towards "open"
  // even when the ledger has no row for them in the window.
  for (const item of trackedPrs(shepherdRaw)) {
    const url = String(item.pr_url ?? "").trim().replace(/\/+$/, "");
    if (!url) continue;
    const key = "url:" + url;
    let stamp: number | null = null;
    for (const ageKey of AGE_KEYS) {
      const parsed = parseTs(item[ageKey]);
      if (parsed !== null) {
        stamp = parsed;
        break;
      }
    }
    if (stamp === null || stamp < windowStart || stamp >= windowEnd) continue;
    if (byPr.has(key)) continue;
    byPr.set(key, {
      key,
      pr: prNumber(url),
      repo: String(item.repo ?? ""),
      actions: [],
      flagged: false,
      merged: false,
      held: false,
      open: false,
    });
  }
  for (const pr of [...byPr.values()]) {
    // open  = seen in the window and not merged in the window
    // held  = blocked on conflicts in the window and not merged after
    // flagged = needs_alex/needs_operator in the window and not merged after
    const mergedAfterFlag = pr.merged && pr.flagged;
    pr.open = !pr.merged;
    pr.held = pr.held && !pr.merged;
    if (mergedAfterFlag) pr.flagged = false;
  }
  const prs = [...byPr.values()];
  const funnel = {
    open: prs.filter((pr) => pr.open).length,
    needsAlex: prs.filter((pr) => pr.flagged).length,
    held: prs.filter((pr) => pr.held).length,
    merged: prs.filter((pr) => pr.merged).length,
    prs,
  };

  // -- panel 3: cycle token burn (dashboard.py burn panel: tokens_out) --
  let tokensOut = 0;
  let tokensIn = 0;
  for (const row of workerWindow) {
    const out = num(row.tokens_out);
    if (out !== null) tokensOut += Math.trunc(out);
    const inn = num(row.tokens_in);
    if (inn !== null) tokensIn += Math.trunc(inn);
  }

  return {
    stateDir,
    generatedAt: new Date(now * 1000).toISOString(),
    window: {
      startIso: iso(windowStart),
      endIso: iso(windowEnd),
      seconds: CYCLE_SECONDS,
      anchorIso: hasAnchor ? iso(anchor) : null,
    },
    workers: {
      present: workersRaw !== null,
      total: entries.length,
      inFlight: rows.length,
      tokensInFlight,
      rows,
    },
    funnel,
    burn: {
      runs: workerWindow.length,
      tokensOut,
      tokensIn,
    },
    files: [workersPath, shepherdPath, workerLedgerPath, shepherdLedgerPath].map((path) => ({
      name: path.split("/").pop() ?? path,
      path,
      present: existsSync(path),
    })),
  };
}
