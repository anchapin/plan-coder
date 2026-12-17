/**
 * The displayed strings of the three panels.
 *
 * Kept free of any pixel import so that the headless check can assert
 * the exact text the terminal UI shows (the pixel tree in `app.ts`
 * renders these very strings).
 */
import type { Snapshot } from "./aggregate.ts";

export interface PanelText {
  header: string;
  window: string;
  workers: string[];
  funnel: string[];
  burn: string[];
  /** Every number the panels display, in display order. */
  numbers: { label: string; value: number; text: string }[];
}

/** The exact strings the three panels display. */
export function formatPanels(snapshot: Snapshot): PanelText {
  const window = `${snapshot.window.startIso} .. ${snapshot.window.endIso}`;
  const workers: string[] = [];
  for (const row of snapshot.workers.rows) {
    workers.push(`${row.repo}#${row.issue}  ${row.status}  tokens=${row.tokens ?? 0}`);
  }
  if (workers.length === 0) workers.push("(no workers in flight)");

  const funnel: string[] = [
    `open: ${snapshot.funnel.open}`,
    `NEEDS ALEX: ${snapshot.funnel.needsAlex}`,
    `held: ${snapshot.funnel.held}`,
    `merged: ${snapshot.funnel.merged}`,
  ];

  const burn: string[] = [
    `runs: ${snapshot.burn.runs}`,
    `tokens out: ${snapshot.burn.tokensOut}`,
    `tokens in: ${snapshot.burn.tokensIn}`,
  ];

  const numbers = [
    { label: "workers in flight", value: snapshot.workers.inFlight, text: String(snapshot.workers.inFlight) },
    { label: "tokens in flight", value: snapshot.workers.tokensInFlight, text: String(snapshot.workers.tokensInFlight) },
    { label: "pr funnel open", value: snapshot.funnel.open, text: String(snapshot.funnel.open) },
    { label: "pr funnel needs alex", value: snapshot.funnel.needsAlex, text: String(snapshot.funnel.needsAlex) },
    { label: "pr funnel held", value: snapshot.funnel.held, text: String(snapshot.funnel.held) },
    { label: "pr funnel merged", value: snapshot.funnel.merged, text: String(snapshot.funnel.merged) },
    { label: "burn runs", value: snapshot.burn.runs, text: String(snapshot.burn.runs) },
    { label: "burn tokens out", value: snapshot.burn.tokensOut, text: String(snapshot.burn.tokensOut) },
    { label: "burn tokens in", value: snapshot.burn.tokensIn, text: String(snapshot.burn.tokensIn) },
  ];

  return {
    header: `plan-coder dashboard — ${snapshot.generatedAt} — ${snapshot.stateDir}`,
    window,
    workers,
    funnel,
    burn,
    numbers,
  };
}
