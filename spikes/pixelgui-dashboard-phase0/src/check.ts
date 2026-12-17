#!/usr/bin/env node
/**
 * Headless check for the Phase 0 pixelgui dashboard spike.
 *
 * Three things are proven here, all headless (no terminal needed):
 *
 *  1. ACCURACY -- a synthetic state dir with known values is read by the
 *     very same aggregation layer the terminal UI renders, and every
 *     displayed number is compared with the known source value.
 *  2. REFRESH LATENCY -- a state file is mutated and the time until the
 *     aggregation layer emits the updated value is measured.  This is the
 *     data-to-update latency; terminal paint latency is NOT measurable
 *     on this VM (no Kitty-protocol terminal) and is reported as a
 *     proof gap, not claimed here.
 *  3. READ-ONLY -- the (hash, mtime) of every file in the state dir is
 *     compared before and after the run: the prototype must not write.
 *
 * Usage:
 *   node src/check.ts [--samples N] [--state-dir DIR]
 *
 * `--state-dir DIR` adds a read-only spot-check pass over a real state
 * dir (it is only ever read).
 */
import {
  cpSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  statSync,
  writeFileSync,
  appendFileSync,
} from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { buildSnapshot, type Snapshot } from "./aggregate.ts";
import { formatPanels } from "./app.ts";
import { StateWatcher } from "./watch.ts";

const here = dirname(fileURLToPath(import.meta.url));
const spikeRoot = resolve(here, "..");
const sampleState = join(spikeRoot, "sample-state");
const tmpRoot = join(spikeRoot, ".check-tmp");

// ---------------------------------------------------------------------
// the known values of the synthetic fixture (hand-computed from the
// fixture files; the fixture is a copy of `sample-state/`).
//
// cycle window = the 2h bucket that holds the newest ledger row:
//   2026-12-16T20:15..22:00 is inside 2026-12-16T20:00:00Z .. 22:00:00Z
// ---------------------------------------------------------------------
const EXPECTED = {
  windowStartIso: "2026-12-16T20:00:00.000Z",
  windowEndIso: "2026-12-16T22:00:00.000Z",
  inFlight: 2,
  tokensInFlight: 3000,
  funnelOpen: 4,
  needsAlex: 1,
  held: 1,
  merged: 2,
  burnRuns: 3,
  burnTokensOut: 600,
  burnTokensIn: 6000,
};

let failures = 0;
function check(name: string, actual: unknown, expected: unknown): void {
  const ok = JSON.stringify(actual) === JSON.stringify(expected);
  if (!ok) failures += 1;
  process.stdout.write(
    `${ok ? "PASS" : "FAIL"}  ${name}: actual=${JSON.stringify(actual)} expected=${JSON.stringify(expected)}\n`,
  );
}

function digest(dir: string): Record<string, string> {
  const out: Record<string, string> = {};
  if (!existsSync(dir)) return out;
  for (const name of readdirSync(dir).sort()) {
    const path = join(dir, name);
    const stat = statSync(path);
    if (!stat.isFile()) continue;
    const hash = createHash("sha256").update(readFileSync(path)).digest("hex");
    out[name] = `${hash}:${stat.mtimeMs}:${stat.size}`;
  }
  return out;
}

function freshFixture(name: string): string {
  const dir = join(tmpRoot, name);
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  cpSync(sampleState, dir, { recursive: true });
  return dir;
}

// ---------------------------------------------------------------------
// arguments
// ---------------------------------------------------------------------
const args = process.argv.slice(2);
let samples = 7;
let realStateDir: string | null = null;
for (let i = 0; i < args.length; i += 1) {
  if (args[i] === "--samples") samples = Number(args[i + 1]);
  if (args[i] === "--state-dir") realStateDir = resolve(args[i + 1]);
}

process.stdout.write(`# headless check -- node ${process.version}\n`);
process.stdout.write(`# fixture: ${sampleState}\n`);

rmSync(tmpRoot, { recursive: true, force: true });
mkdirSync(tmpRoot, { recursive: true });

// ---------------------------------------------------------------------
// 1. ACCURACY
// ---------------------------------------------------------------------
const fixture = freshFixture("fixture");
const before = digest(fixture);

const snapshot: Snapshot = buildSnapshot(fixture);
const panels = formatPanels(snapshot);

check("window start", snapshot.window.startIso, EXPECTED.windowStartIso);
check("window end", snapshot.window.endIso, EXPECTED.windowEndIso);
check("workers in flight", snapshot.workers.inFlight, EXPECTED.inFlight);
check("tokens in flight", snapshot.workers.tokensInFlight, EXPECTED.tokensInFlight);
check("pr funnel open", snapshot.funnel.open, EXPECTED.funnelOpen);
check("pr funnel NEEDS ALEX", snapshot.funnel.needsAlex, EXPECTED.needsAlex);
check("pr funnel held", snapshot.funnel.held, EXPECTED.held);
check("pr funnel merged", snapshot.funnel.merged, EXPECTED.merged);
check("burn runs", snapshot.burn.runs, EXPECTED.burnRuns);
check("burn tokens out", snapshot.burn.tokensOut, EXPECTED.burnTokensOut);
check("burn tokens in", snapshot.burn.tokensIn, EXPECTED.burnTokensIn);

// the displayed strings must carry the same numbers
const displayed = [
  ...panels.funnel,
  ...panels.burn,
  `WORKERS IN FLIGHT — ${panels.workers.length ? snapshot.workers.inFlight : 0}`,
];
for (const line of displayed) {
  process.stdout.write(`# displayed: ${line}\n`);
}
check("displayed funnel lines", panels.funnel.join(" | "),
  `open: ${EXPECTED.funnelOpen} | NEEDS ALEX: ${EXPECTED.needsAlex} | held: ${EXPECTED.held} | merged: ${EXPECTED.merged}`);
check("displayed burn lines", panels.burn.join(" | "),
  `runs: ${EXPECTED.burnRuns} | tokens out: ${EXPECTED.burnTokensOut} | tokens in: ${EXPECTED.burnTokensIn}`);
check("displayed worker rows", panels.workers.join(" | "),
  "matchline#1453  working  tokens=1000 | plan-coder#224  collecting  tokens=2000");

// ---------------------------------------------------------------------
// 2. REFRESH LATENCY (data-to-update; paint latency is a proof gap)
// ---------------------------------------------------------------------
const mutable = freshFixture("mutable");
const watcher = new StateWatcher(mutable, { pollIntervalMs: 250, debounceMs: 10 });
const latencies: number[] = [];
let expectedTokensOut = EXPECTED.burnTokensOut;

// measure: write -> watcher emits the updated value
const measureOne = (): Promise<number> =>
  new Promise((resolvePromise, rejectPromise) => {
    const target = join(mutable, "worker_ledger.jsonl");
    const row = JSON.stringify({
      ts: "2026-12-16T21:45:00Z",
      repo: "latency-probe",
      issue: 1,
      run_id: `latency-${latencies.length + 1}`,
      tier: "cheap",
      tokens_in: 1,
      tokens_out: 10,
      outcome: "pr_opened",
      pr_url: "",
    });
    const timer = setTimeout(() => {
      watcher.off("snapshot", onSnapshot);
      rejectPromise(new Error("timeout waiting for the updated value"));
    }, 10000);
    const onSnapshot = (next: Snapshot) => {
      if (next.burn.tokensOut !== expectedTokensOut) return;
      clearTimeout(timer);
      watcher.off("snapshot", onSnapshot);
      resolvePromise(performance.now() - started);
    };
    watcher.on("snapshot", onSnapshot);
    const started = performance.now();
    appendFileSync(target, row + "\n");
    expectedTokensOut += 10;
  });

watcher.start();
for (let i = 0; i < samples; i += 1) {
  const ms = await measureOne();
  latencies.push(ms);
  process.stdout.write(`# latency sample ${i + 1}: ${ms.toFixed(1)} ms\n`);
}
watcher.stop();

const sorted = [...latencies].sort((a, b) => a - b);
const median = sorted[Math.floor(sorted.length / 2)];
const max = sorted[sorted.length - 1];
const min = sorted[0];
process.stdout.write(
  `# latency: samples=${latencies.length} min=${min.toFixed(1)}ms median=${median.toFixed(1)}ms max=${max.toFixed(1)}ms\n`,
);
check("latency median under 2000 ms", median < 2000, true);
check("latency max under 2000 ms", max < 2000, true);

// ---------------------------------------------------------------------
// 3. READ-ONLY assertions
// ---------------------------------------------------------------------
const after = digest(fixture);
check("state dir unchanged (hash+mtime+size)", after, before);

// the mutable fixture must have changed (proves the probe is real)
const mutableAfter = digest(mutable);
check("mutable fixture changed", mutableAfter["worker_ledger.jsonl"] !== before["worker_ledger.jsonl"], true);

if (realStateDir) {
  const realBefore = digest(realStateDir);
  const realSnapshot = buildSnapshot(realStateDir);
  const realPanels = formatPanels(realSnapshot);
  const realWatcher = new StateWatcher(realStateDir);
  realWatcher.start();
  realWatcher.stop();
  const realAfter = digest(realStateDir);
  check("real state dir unchanged (hash+mtime+size)", realAfter, realBefore);
  process.stdout.write(
    `# real state dir spot-check (read-only): ${realStateDir}\n` +
      `#   in flight=${realSnapshot.workers.inFlight} open=${realSnapshot.funnel.open} ` +
      `needsAlex=${realSnapshot.funnel.needsAlex} held=${realSnapshot.funnel.held} ` +
      `merged=${realSnapshot.funnel.merged} tokensOut=${realSnapshot.burn.tokensOut}\n` +
      `#   window ${realSnapshot.window.startIso} .. ${realSnapshot.window.endIso}\n` +
      `#   funnel lines: ${realPanels.funnel.join(" | ")}\n`,
  );
}

rmSync(tmpRoot, { recursive: true, force: true });

process.stdout.write(
  failures === 0
    ? `# RESULT: PASS (${failures} failures)\n`
    : `# RESULT: FAIL (${failures} failures)\n`,
);
process.exit(failures === 0 ? 0 : 1);
