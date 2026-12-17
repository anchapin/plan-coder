/**
 * The dashboard UI for the Phase 0 pixelgui spike.
 *
 * `formatPanels()` (in `panels.ts`) is the single source of truth for
 * the strings that are displayed: the terminal UI (`Dashboard`) renders
 * exactly those strings, and the headless check (`src/check.ts`) asserts
 * the very same strings against known source values.  There is no second
 * rendering path, so what is checked is what is shown.
 *
 * The UI is written with `React.createElement` (no JSX) so that the
 * spike runs under plain `node src/main.ts` via Node's built-in type
 * stripping -- no build step in a read-only spike.
 */
import { createElement, type ReactElement } from "react";
import { Box, Text } from "@zenbu-labs/pixel/core";
import type { Snapshot } from "./aggregate.ts";
import { formatPanels, type PanelText } from "./panels.ts";

export { formatPanels };
export type { PanelText };

const MUTED: [number, number, number, number] = [0.55, 0.6, 0.68, 1];
const ACCENT: [number, number, number, number] = [0.35, 0.78, 0.98, 1];
const WARN: [number, number, number, number] = [0.98, 0.72, 0.3, 1];
const OK: [number, number, number, number] = [0.45, 0.85, 0.5, 1];

/** The pixel (React) tree for the three panels. Read-only, display only. */
export function Dashboard({ snapshot }: { snapshot: Snapshot }): ReactElement {
  const panels = formatPanels(snapshot);
  return createElement(
    Box,
    {
      style: {
        flexDirection: "column",
        width: "100%",
        height: "100%",
        padding: 12,
        gap: 10,
        background: [0.07, 0.08, 0.1, 1],
        color: [0.9, 0.92, 0.95, 1],
        fontSize: 13,
      },
    },
    createElement(
      Text,
      { style: { color: ACCENT, fontWeight: "bold", fontSize: 15 } },
      panels.header,
    ),
    createElement(
      Box,
      { style: { flexDirection: "column", gap: 4, padding: 8, background: [0.11, 0.13, 0.16, 1], cornerRadius: 6 } },
      createElement(
        Text,
        { style: { color: ACCENT, fontWeight: "bold" } },
        `WORKERS IN FLIGHT — ${snapshot.workers.inFlight}`,
      ),
      ...panels.workers.map((line) =>
        createElement(Text, { key: line, style: { color: MUTED } }, line),
      ),
    ),
    createElement(
      Box,
      { style: { flexDirection: "column", gap: 4, padding: 8, background: [0.11, 0.13, 0.16, 1], cornerRadius: 6 } },
      createElement(
        Text,
        { style: { color: ACCENT, fontWeight: "bold" } },
        `PR FUNNEL — ${panels.window}`,
      ),
      ...panels.funnel.map((line, index) =>
        createElement(
          Text,
          { key: line, style: { color: index === 1 ? WARN : index === 3 ? OK : MUTED } },
          line,
        ),
      ),
    ),
    createElement(
      Box,
      { style: { flexDirection: "column", gap: 4, padding: 8, background: [0.11, 0.13, 0.16, 1], cornerRadius: 6 } },
      createElement(
        Text,
        { style: { color: ACCENT, fontWeight: "bold" } },
        `CYCLE TOKEN BURN — ${panels.window}`,
      ),
      ...panels.burn.map((line) =>
        createElement(Text, { key: line, style: { color: MUTED } }, line),
      ),
    ),
  );
}
