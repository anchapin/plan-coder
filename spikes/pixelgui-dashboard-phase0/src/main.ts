#!/usr/bin/env node
/**
 * Phase 0 pixelgui dashboard -- entry point.
 *
 * Usage:  node src/main.ts [STATE_DIR]
 *
 * The state dir defaults to the bundled synthetic sample in
 * `sample-state/` next to this file.  The dashboard is READ-ONLY: it
 * opens the state dir, reads it, and re-renders when a state file
 * changes.  It never writes to the state dir and never triggers,
 * dispatches or merges anything.
 *
 * Rendering uses the Electron-free core entry point of
 * `@zenbu-labs/pixel` (`@zenbu-labs/pixel/core`), because the package's
 * main entry (`dist/index.js`) `require`s `electron`, which this VM
 * cannot install (see REPORT.md, "pinned version / API breakage").
 */
import { createEngineRoot } from "@zenbu-labs/pixel/core";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { Dashboard } from "./app.ts";
import { StateWatcher } from "./watch.ts";

const here = dirname(fileURLToPath(import.meta.url));
const defaultStateDir = resolve(here, "..", "sample-state");
const stateDir = resolve(process.argv[2] ?? defaultStateDir);

const platform = {
  installConsoleCapture() {},
  setProfileDirectory() {},
  exportProfile: () => null,
  requestFrameRate() {},
  onTerminalResize: () => () => {},
  onProcessExit: () => () => {},
  exitWithEngine(error: string | null) {
    if (error) process.stderr.write(`pixel engine exited: ${error}\n`);
  },
};

const tty = process.stdout.isTTY ? (process.env.TTY ?? "/dev/tty") : undefined;

let root: ReturnType<typeof createEngineRoot> | null = null;
try {
  root = createEngineRoot(
    {
      tty,
      cwd: here,
      devtools: false,
      onEngineExit: (error) => {
        process.stderr.write(`pixel engine exited: ${error ?? "ok"}\n`);
      },
    },
    platform,
  );
} catch (error) {
  process.stderr.write(
    `pixel: cannot start the terminal engine here (${(error as Error).message}).\n` +
      "This VM has no Kitty-protocol terminal; see REPORT.md (proof gap).\n",
  );
  process.exit(3);
}

const watcher = new StateWatcher(stateDir);
watcher.on("snapshot", (snapshot) => {
  root?.render(Dashboard({ snapshot }));
});

watcher.start();
root?.render(Dashboard({ snapshot: watcher.snapshot() }));

process.on("SIGINT", () => {
  watcher.stop();
  root?.stop();
  process.exit(0);
});
