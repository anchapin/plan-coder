/**
 * State-dir watcher for the Phase 0 pixelgui dashboard spike.
 *
 * Mechanism: `fs.watch` on the state dir (catches create/rename/replace
 * of the state files) *plus* `fs.watch` on each state file *plus* a
 * polling fallback that compares the (mtime, size) signature of every
 * state file every `pollIntervalMs`.  The polling pass is the safety
 * net (fs.watch is best-effort on some filesystems); on this VM the
 * fs.watch event is the one that usually fires first.
 *
 * READ-ONLY: the watcher only reads the state dir.  It never writes.
 */
import { EventEmitter } from "node:events";
import { watch, statSync, existsSync } from "node:fs";
import { join } from "node:path";
import { buildSnapshot, type Snapshot } from "./aggregate.ts";

export const WATCHED_FILES = [
  "workers.json",
  "shepherd.json",
  "worker_ledger.jsonl",
  "shepherd_ledger.jsonl",
];

export interface WatcherOptions {
  pollIntervalMs?: number;
  debounceMs?: number;
}

function signature(path: string): string {
  try {
    const stat = statSync(path);
    return `${stat.mtimeMs}:${stat.size}`;
  } catch {
    return "missing";
  }
}

export class StateWatcher extends EventEmitter {
  readonly stateDir: string;
  private readonly pollIntervalMs: number;
  private readonly debounceMs: number;
  private watchers: { close(): void }[] = [];
  private timer: NodeJS.Timeout | null = null;
  private debounce: NodeJS.Timeout | null = null;
  private last: Snapshot | null = null;
  private lastSignature = "";
  private running = false;

  constructor(stateDir: string, options: WatcherOptions = {}) {
    super();
    this.stateDir = stateDir;
    this.pollIntervalMs = options.pollIntervalMs ?? 250;
    this.debounceMs = options.debounceMs ?? 10;
  }

  /** Current snapshot (read-only aggregation over the state dir). */
  snapshot(): Snapshot {
    return buildSnapshot(this.stateDir);
  }

  start(): void {
    if (this.running) return;
    this.running = true;
    const dirWatcher = watch(this.stateDir, { persistent: false }, () => this.schedule());
    this.watchers.push(dirWatcher);
    for (const name of WATCHED_FILES) {
      const path = join(this.stateDir, name);
      if (!existsSync(path)) continue;
      try {
        this.watchers.push(watch(path, { persistent: false }, () => this.schedule()));
      } catch {
        // a file may vanish between existsSync and watch(); the poll
        // fallback still covers it.
      }
    }
    this.timer = setInterval(() => this.poll(), this.pollIntervalMs);
    this.timer.unref?.();
    this.lastSignature = this.currentSignature();
    this.last = this.snapshot();
  }

  stop(): void {
    this.running = false;
    for (const watcher of this.watchers) {
      try {
        watcher.close();
      } catch {
        // ignore
      }
    }
    this.watchers = [];
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
    if (this.debounce) clearTimeout(this.debounce);
    this.debounce = null;
  }

  private currentSignature(): string {
    return WATCHED_FILES.map((name) => `${name}=${signature(join(this.stateDir, name))}`).join("|");
  }

  private poll(): void {
    const signature = this.currentSignature();
    if (signature !== this.lastSignature) {
      this.lastSignature = signature;
      this.schedule();
    }
  }

  private schedule(): void {
    if (this.debounce) clearTimeout(this.debounce);
    this.debounce = setTimeout(() => {
      this.debounce = null;
      this.emitNow();
    }, this.debounceMs);
    this.debounce.unref?.();
  }

  private emitNow(): void {
    const next = this.snapshot();
    if (this.last && JSON.stringify(next) === JSON.stringify(this.last)) return;
    this.last = next;
    this.emit("snapshot", next);
  }
}
