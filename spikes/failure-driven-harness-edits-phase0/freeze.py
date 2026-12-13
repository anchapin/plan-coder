#!/usr/bin/env python3
"""Freeze the historical shepherd run set into a visible/held-out split.

Phase 0 of issue #210 (offline, report-only): "can an editor model propose
harness-prompt edits that beat the current prompt when scored against
held-out graded historical runs?"

Historical runs cannot be re-run, so the graded corpus is the frozen record
of what the shepherd actually did.  This script turns the two ledger copies
in ``inputs/`` (read-only input data) into a frozen run set:

  * one *episode* per (repo, pr) tracked by the shepherd, i.e. the whole
    sequence of shepherd actions taken on that PR, plus the worker ledger
    runs linked to that PR (grade, gate_triggers, tokens, outcome);
  * a deterministic visible/held-out split, stratified by the episode's final
    state so both halves carry the same mix of outcomes.

The split rule is fixed and reproducible: no RNG, only a salted SHA-256 of
the episode key, evaluated *inside* each stratum.  Re-running this script on
the same inputs reproduces byte-identical ``visible.json`` / ``heldout.json``.

Run BEFORE any candidate edit is drafted -- the held-out half is touched by
the scoring script only.

Usage:
    python3 spikes/failure-driven-harness-edits-phase0/freeze.py            # write the split
    python3 spikes/failure-driven-harness-edits-phase0/freeze.py --check    # verify the split is reproducible
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "inputs")
SALT = "plan-coder-210-phase0-v1"
SPLIT_RATIO = 0.5  # fraction of each stratum that goes to the VISIBLE set


def _read_jsonl(path: str) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _final_state(rows: list[dict]) -> str:
    """Collapse an episode's action sequence into one final-state class."""
    actions = [r.get("action") for r in rows]
    if "merged_by_shepherd" in actions or "merged" in actions:
        return "merged"
    if "closed_unmerged" in actions:
        return "closed_unmerged"
    if any(a in ("needs_alex", "needs_operator") for a in actions):
        return "flagged"
    if "merge_conflicts" in actions:
        return "conflicting"
    if any(a in ("fix_attempt", "rerun", "trigger_requested") for a in actions):
        return "acted"
    return "other"


def _episode_key(repo: str, pr) -> str:
    return f"{repo}#{pr}"


def build_episodes() -> tuple[list[dict], dict]:
    shepherd = _read_jsonl(os.path.join(INPUTS, "shepherd_ledger.jsonl"))
    workers = _read_jsonl(os.path.join(INPUTS, "worker_ledger.jsonl"))

    by_pr: dict[tuple[str, object], list[dict]] = {}
    pr_urls: dict[tuple[str, object], set[str]] = {}
    for row in shepherd:
        key = (row.get("repo", ""), row.get("pr"))
        by_pr.setdefault(key, []).append(row)
        url = row.get("pr_url")
        if url:
            pr_urls.setdefault(key, set()).add(url)

    workers_by_url: dict[str, list[dict]] = {}
    for w in workers:
        url = w.get("pr_url")
        if url:
            workers_by_url.setdefault(url, []).append(w)

    episodes = []
    for key in sorted(by_pr, key=lambda k: (str(k[0]), str(k[1]))):
        rows = sorted(by_pr[key], key=lambda r: r.get("ts", ""))
        urls = sorted(pr_urls.get(key, set()))
        wruns = []
        seen = set()
        for url in urls:
            for w in workers_by_url.get(url, []):
                rid = w.get("run_id")
                if rid in seen:
                    continue
                seen.add(rid)
                wruns.append(
                    {
                        "run_id": rid,
                        "outcome": w.get("outcome"),
                        "grade": w.get("grade"),
                        "gate_triggers": w.get("gate_triggers"),
                        "tokens_in": w.get("tokens_in"),
                        "tokens_out": w.get("tokens_out"),
                        "tokens_total": w.get("tokens_total"),
                        "steps": w.get("steps"),
                        "tier": w.get("tier"),
                        "note": w.get("note"),
                    }
                )
        episodes.append(
            {
                "key": _episode_key(key[0], key[1]),
                "repo": key[0],
                "pr": key[1],
                "pr_url": urls[0] if urls else "",
                "final_state": _final_state(rows),
                "n_rows": len(rows),
                "rows": [
                    {
                        "ts": r.get("ts"),
                        "action": r.get("action"),
                        "outcome": r.get("outcome"),
                        "ci": r.get("ci"),
                        "merge_state": r.get("merge_state"),
                        "detail": r.get("detail"),
                        "head_sha": r.get("head_sha"),
                        "known_failures_hash": r.get("known_failures_hash"),
                    }
                    for r in rows
                ],
                "worker_runs": wruns,
            }
        )
    meta = {
        "salt": SALT,
        "split_ratio_visible": SPLIT_RATIO,
        "n_shepherd_rows": len(shepherd),
        "n_worker_rows": len(workers),
        "n_episodes": len(episodes),
    }
    return episodes, meta


def _bucket(episode_key: str) -> int:
    digest = hashlib.sha256(f"{SALT}|{episode_key}".encode("utf-8")).hexdigest()
    return int(digest[:16], 16) / float(1 << 64)


def split(episodes: list[dict]) -> tuple[list[dict], list[dict]]:
    strata: dict[str, list[dict]] = {}
    for ep in episodes:
        strata.setdefault(ep["final_state"], []).append(ep)
    visible, heldout = [], []
    for state in sorted(strata):
        group = sorted(strata[state], key=lambda e: e["key"])
        for ep in group:
            (visible if _bucket(ep["key"]) < SPLIT_RATIO else heldout).append(ep)
    return visible, heldout


def write_split(path: str, episodes: list[dict], meta: dict) -> None:
    payload = {"meta": meta, "episodes": episodes}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)
        fh.write("\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--check",
        action="store_true",
        help="recompute the split and compare it with the files on disk",
    )
    args = ap.parse_args(argv)

    if not os.path.isdir(INPUTS):
        print(
            "inputs/ is gone: the raw ledger copies are read-only input data and are "
            "deleted before the spike lands (the derived frozen run set "
            "visible.json / heldout.json stays). The split rule and the salt are "
            "documented in this file; re-running the split needs the ledgers back."
        )
        return 2

    episodes, meta = build_episodes()
    visible, heldout = split(episodes)
    meta = dict(meta)
    meta["n_visible"] = len(visible)
    meta["n_heldout"] = len(heldout)
    meta["strata"] = {
        state: {
            "visible": sum(1 for e in visible if e["final_state"] == state),
            "heldout": sum(1 for e in heldout if e["final_state"] == state),
        }
        for state in sorted({e["final_state"] for e in episodes})
    }
    vpath = os.path.join(HERE, "visible.json")
    hpath = os.path.join(HERE, "heldout.json")

    if args.check:
        ok = True
        for path, eps in ((vpath, visible), (hpath, heldout)):
            if not os.path.exists(path):
                print(f"MISSING {path}")
                ok = False
                continue
            with open(path, encoding="utf-8") as fh:
                on_disk = json.load(fh)
            same = on_disk.get("episodes") == eps
            print(f"{'OK  ' if same else 'DIFF'} {os.path.basename(path)} ({len(eps)} episodes)")
            ok = ok and same
        return 0 if ok else 1

    write_split(vpath, visible, meta)
    write_split(hpath, heldout, meta)
    print(json.dumps(meta, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
