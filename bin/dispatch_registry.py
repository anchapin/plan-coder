#!/usr/bin/env python3
"""Persistent idempotency registry for worker dispatches (Omega
keepers Phase 1, issue #235, Part A; design in
spikes/omega-232-phase0/REPORT.md section 3).

The failure this closes, twice in three days in December 2026: a
second report PR for the same (repo, issue, phase) was dispatched,
registered, and merged while the original report PR sat open awaiting
the operator's verdict (PR #215 merged over open PR #213 for issue
#211; PR #220 merged over the KILL in PR #212 for issue #210). Every
guard against it was prompt text. This module makes the guard
mechanical: one append-only registry, `dispatch_ledger.jsonl` in the
state dir, keyed by unit `<repo>#<issue>:<phase>` (repo is the short
name; an owner/repo slug is normalised to it), with three event
types:

    dispatched   a run was launched for the unit
    pr_opened    a report PR exists for the unit (carries the
                 report's verdict when it is a Phase 0 report)
    disposed     the unit, or one named PR, reached a terminal
                 disposition (merged, closed_unmerged,
                 held_for_alex, reconciled)

A unit is LIVE while it has an undisposed pr_opened PR or an
unmatched dispatched event, and VERDICT LOCKED while an undisposed
PR carries a verdict. The claim does not expire while a report PR is
open or a verdict is pending, however long the operator takes; that
wider scope is the whole design (a run-scoped lease would have
prevented neither December incident, Phase 0 section 3.1). Expiry is
a reconciliation row, written only through `expire`, which refuses
unless the caller asserts there is no live worker, no open report
PR, and no pending verdict, and the registry itself shows no live PR
or undisposed verdict.

Three mechanical checks, one per place the December failures passed
through:

    check            dispatch: exit 1 when the unit is live or
                     verdict locked, so a second dispatch is held.
    register-check   registration: exit 1 when another live PR
                     already holds the unit; the PR is a duplicate
                     hold for the operator, not a fresh result. On
                     success it records the pr_opened event.
    merge-check      shepherd merge: exit 1 when another live PR
                     holds the unit, so a duplicate report is held
                     for the operator instead of merging on CI.

Backfill covers the hole the Phase 0 report found in the worker
ledger (the original #210/#211 runs left no rows): `backfill-scan`
lists a repo's open PRs via gh, derives each unit from its branch,
and records a pr_opened row (route "backfill") for any unit with no
registry rows, so a route that skipped the registry still ends up
covered. Verdicts found by the scan are a heuristic read of the PR
title and body, marked by the route; a wrong one is corrected by a
later disposed row, never by editing history. The registry is
append-only, so recovery is replay: if the file is lost, rebuild it
with backfill-scan plus the worker ledger's pr_opened rows.

Usage:
    python3 bin/dispatch_registry.py record --repo <repo>
        --issue <n> --phase <phase0|phase1|build>
        --event dispatched|pr_opened|disposed
        [--run-id <id>] [--route supervisor|main-agent|manual|backfill]
        [--branch <branch>] [--pr <n>] [--verdict <text>]
        [--disposition <text>] [--supersedes <pr>] [--registry PATH]
    python3 bin/dispatch_registry.py check --repo <repo> --issue <n>
        --phase <phase> [--registry PATH] [--json]
    python3 bin/dispatch_registry.py register-check --repo <repo>
        (--issue <n> --phase <phase> | --branch <branch>) --pr <n>
        [--verdict <text>] [--run-id <id>] [--registry PATH] [--json]
    python3 bin/dispatch_registry.py merge-check --repo <repo>
        (--issue <n> --phase <phase> | --branch <branch>) --pr <n>
        [--registry PATH] [--json]
    python3 bin/dispatch_registry.py status --repo <repo>
        --issue <n> --phase <phase> [--registry PATH] [--json]
    python3 bin/dispatch_registry.py backfill --repo <repo>
        --pr <n> --branch <branch> [--verdict <text>]
        [--registry PATH] [--json]
    python3 bin/dispatch_registry.py backfill-scan --repo <slug>
        [--registry PATH] [--json]
    python3 bin/dispatch_registry.py expire --repo <repo>
        --issue <n> --phase <phase> --no-live-worker --no-open-pr
        --no-pending-verdict [--registry PATH] [--json]

--registry defaults to dispatch_ledger.jsonl in the deployment
config's state dir (same search order as trace_summary.py).
Exit 0 = clear / recorded; exit 1 = held by a live claim; exit 2 =
usage or IO error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trace_summary import default_ledger_path

PHASES = ("phase0", "phase1", "build")
EVENTS = ("dispatched", "pr_opened", "disposed")
BRANCH_RE = re.compile(r"(?:^|/)(?:worker|spike|feat|fix)/(\d+)-")
VERDICT_WORDS = ("KILL", "PROCEED", "No-go", "No-Go", "NO-GO")


def short_repo(repo: str) -> str:
    return str(repo or "").split("/")[-1]


def unit_key(repo: str, issue, phase: str) -> str:
    return f"{short_repo(repo)}#{int(issue)}:{phase}"


def derive_from_branch(branch: str) -> tuple[int, str] | None:
    """(issue, phase) from a worker/spike branch name, or None.

    Phase comes from the slug (phase0 / phase1), defaulting to
    build; the convention is the branch names the harness already
    uses (worker/<issue>-<slug>, spike/<issue>-<slug>).
    """
    match = BRANCH_RE.search(str(branch or ""))
    if not match:
        return None
    slug = str(branch).lower()
    if "phase0" in slug:
        phase = "phase0"
    elif "phase1" in slug:
        phase = "phase1"
    else:
        phase = "build"
    return int(match.group(1)), phase


def scan_verdict(text: str) -> str | None:
    """Heuristic verdict read for backfill: a 'verdict' line wins,
    else the first verdict word in the text. Marked as heuristic by
    the backfill route on the row that carries it."""
    for line in str(text or "").splitlines():
        if "verdict" in line.lower():
            for word in VERDICT_WORDS:
                if word in line:
                    return word.upper() if word.isupper() else word
    for word in VERDICT_WORDS:
        if word in str(text or ""):
            return word.upper() if word.isupper() else word
    return None


def default_registry_path() -> str | None:
    worker = default_ledger_path()
    if not worker:
        return None
    return os.path.join(os.path.dirname(worker), "dispatch_ledger.jsonl")


def append_event(registry_path: str, row: dict) -> dict:
    row = {"ts": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
           **row}
    os.makedirs(os.path.dirname(os.path.abspath(registry_path)),
                exist_ok=True)
    with open(registry_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return row


def read_events(registry_path: str) -> list[dict]:
    if not os.path.exists(registry_path):
        return []
    rows = []
    with open(registry_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def unit_state(events: list[dict], unit: str) -> dict:
    """Replay one unit's events into its current claim state."""
    prs: dict[int, dict] = {}
    unmatched_dispatches: list[str | None] = []
    seen = 0
    for row in events:
        if row.get("unit") != unit:
            continue
        seen += 1
        event = row.get("event")
        if event == "dispatched":
            unmatched_dispatches.append(row.get("run_id"))
        elif event == "pr_opened":
            pr = row.get("pr")
            if pr is not None:
                prs[int(pr)] = {"pr": int(pr),
                                "verdict": row.get("verdict"),
                                "disposed": None,
                                "ts": row.get("ts")}
            run_id = row.get("run_id")
            if run_id in unmatched_dispatches:
                unmatched_dispatches.remove(run_id)
            elif unmatched_dispatches:
                unmatched_dispatches.pop(0)
        elif event == "disposed":
            pr = row.get("pr")
            if pr is not None and int(pr) in prs:
                prs[int(pr)]["disposed"] = row.get("disposition") or "disposed"
            elif pr is None:
                for entry in prs.values():
                    if entry["disposed"] is None:
                        entry["disposed"] = (row.get("disposition")
                                             or "disposed")
                unmatched_dispatches = []
    live_prs = [entry for entry in prs.values()
                if entry["disposed"] is None]
    pending_verdicts = [entry for entry in live_prs if entry["verdict"]]
    if pending_verdicts:
        status = "verdict_locked"
    elif live_prs or unmatched_dispatches:
        status = "live"
    else:
        status = "clear"
    return {
        "unit": unit, "status": status, "events": seen,
        "live_prs": live_prs,
        "pending_verdicts": pending_verdicts,
        "unmatched_dispatches": len(unmatched_dispatches),
        "all_prs": sorted(prs.values(), key=lambda e: e["pr"]),
    }


def dispatch_check(state: dict) -> dict:
    blocked = state["status"] != "clear"
    reason = ""
    if state["pending_verdicts"]:
        first = state["pending_verdicts"][0]
        reason = (f"PR #{first['pr']} carries an undisposed verdict "
                  f"({first['verdict']}) for {state['unit']}")
    elif state["live_prs"]:
        first = state["live_prs"][0]
        reason = f"PR #{first['pr']} is live for {state['unit']}"
    elif state["unmatched_dispatches"]:
        reason = (f"a dispatch for {state['unit']} has no PR yet "
                  "(live worker or abandoned dispatch; reconcile "
                  "before re-dispatching)")
    return {"unit": state["unit"], "status": state["status"],
            "blocked": blocked, "reason": reason}


def registration_check(state: dict, pr: int) -> dict:
    others = [e for e in state["live_prs"] if e["pr"] != int(pr)]
    duplicate = bool(others)
    reason = ""
    if duplicate:
        first = others[0]
        reason = (f"PR #{first['pr']} already holds {state['unit']}"
                  + (f" with verdict {first['verdict']}"
                     if first["verdict"] else "")
                  + f"; PR #{pr} is a duplicate, held for the operator")
    already = any(e["pr"] == int(pr) for e in state["all_prs"])
    return {"unit": state["unit"], "status": state["status"],
            "pr": int(pr), "duplicate": duplicate,
            "already_recorded": already, "reason": reason,
            "held_by": others[0]["pr"] if duplicate else None}


def merge_check(state: dict, pr: int) -> dict:
    others = [e for e in state["live_prs"] if e["pr"] != int(pr)]
    hold = bool(others)
    reason = ""
    if hold:
        first = others[0]
        reason = (f"PR #{first['pr']} is live for {state['unit']}"
                  + (f" with an undisposed verdict ({first['verdict']})"
                     if first["verdict"] else "")
                  + f"; PR #{pr} is held for the operator, not merged")
    return {"unit": state["unit"], "status": state["status"],
            "pr": int(pr), "hold": hold, "reason": reason,
            "held_by": others[0]["pr"] if hold else None}


def backfill(events: list[dict], repo: str, pr: int, branch: str,
             verdict: str | None = None) -> dict | None:
    """The registry row an open PR with no rows needs, or None.

    Returns None when the branch does not parse or the unit already
    has events (backfill never adds a second claim to a known unit).
    """
    derived = derive_from_branch(branch)
    if derived is None:
        return None
    issue, phase = derived
    unit = unit_key(repo, issue, phase)
    if any(row.get("unit") == unit for row in events):
        return None
    row = {"unit": unit, "repo": short_repo(repo), "issue": issue,
           "phase": phase, "event": "pr_opened", "pr": int(pr),
           "branch": branch, "route": "backfill"}
    if verdict:
        row["verdict"] = verdict
    return row


def backfill_scan(registry_path: str, repo_slug: str,
                  prs: list[dict]) -> list[dict]:
    """Record live claims for open PRs whose unit has no rows.

    `prs` is gh pr list output (number, headRefName, title, body,
    url). Returns the rows appended.
    """
    events = read_events(registry_path)
    appended = []
    for pr in prs:
        text = f"{pr.get('title') or ''}\n{pr.get('body') or ''}"
        row = backfill(events, repo_slug, int(pr["number"]),
                       pr.get("headRefName") or "",
                       verdict=scan_verdict(text))
        if row is None:
            continue
        appended.append(append_event(registry_path, row))
        events.append(appended[-1])
    return appended


def gh_open_prs(repo_slug: str) -> list[dict]:
    out = subprocess.run(
        ["gh", "pr", "list", "--repo", repo_slug, "--state", "open",
         "--limit", "100", "--json",
         "number,headRefName,title,body,url"],
        capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def _resolve_unit(args) -> tuple[str, int, str]:
    if getattr(args, "branch", None):
        derived = derive_from_branch(args.branch)
        if derived is None:
            raise ValueError(
                f"cannot derive issue/phase from branch {args.branch!r}")
        issue, phase = derived
        return unit_key(args.repo, issue, phase), issue, phase
    return (unit_key(args.repo, args.issue, args.phase),
            int(args.issue), args.phase)


def _print_result(result: dict, as_json: bool, ok_text: str,
                  held_text: str, held: bool) -> None:
    if as_json:
        print(json.dumps(result, indent=1))
    elif held:
        print(f"HELD: {held_text}")
    else:
        print(ok_text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, branch_ok=False):
        p.add_argument("--repo", required=True)
        p.add_argument("--issue", type=int,
                       required=not branch_ok)
        p.add_argument("--phase", choices=PHASES,
                       required=not branch_ok)
        if branch_ok:
            p.add_argument("--branch", default=None,
                           help="derive issue/phase from this branch "
                                "instead of --issue/--phase")
        p.add_argument("--registry", default=None)
        p.add_argument("--json", action="store_true")

    p_rec = sub.add_parser("record", help="append one registry event")
    common(p_rec)
    p_rec.add_argument("--event", required=True, choices=EVENTS)
    p_rec.add_argument("--run-id", default=None)
    p_rec.add_argument("--route", default=None)
    p_rec.add_argument("--branch", default=None)
    p_rec.add_argument("--pr", type=int, default=None)
    p_rec.add_argument("--verdict", default=None)
    p_rec.add_argument("--disposition", default=None)
    p_rec.add_argument("--supersedes", type=int, default=None)

    p_chk = sub.add_parser("check", help="dispatch check for a unit")
    common(p_chk)

    p_reg = sub.add_parser("register-check",
                           help="registration check; records pr_opened "
                                "on success")
    common(p_reg, branch_ok=True)
    p_reg.add_argument("--pr", required=True, type=int)
    p_reg.add_argument("--verdict", default=None)
    p_reg.add_argument("--run-id", default=None)

    p_mrg = sub.add_parser("merge-check",
                           help="shepherd merge check for one PR")
    common(p_mrg, branch_ok=True)
    p_mrg.add_argument("--pr", required=True, type=int)

    p_sta = sub.add_parser("status", help="replay one unit's state")
    common(p_sta)

    p_back = sub.add_parser("backfill",
                            help="record one open PR with no registry "
                                 "rows as a live claim")
    p_back.add_argument("--repo", required=True)
    p_back.add_argument("--pr", required=True, type=int)
    p_back.add_argument("--branch", required=True)
    p_back.add_argument("--verdict", default=None)
    p_back.add_argument("--registry", default=None)
    p_back.add_argument("--json", action="store_true")

    p_scan = sub.add_parser("backfill-scan",
                            help="backfill every open PR (via gh) "
                                 "whose unit has no registry rows")
    p_scan.add_argument("--repo", required=True,
                        help="owner/repo slug for the gh call")
    p_scan.add_argument("--registry", default=None)
    p_scan.add_argument("--json", action="store_true")

    p_exp = sub.add_parser("expire",
                           help="reconcile an abandoned claim as "
                                "disposed; refuses unless the caller "
                                "asserts no live worker, no open PR, "
                                "and no pending verdict")
    common(p_exp)
    p_exp.add_argument("--no-live-worker", action="store_true")
    p_exp.add_argument("--no-open-pr", action="store_true")
    p_exp.add_argument("--no-pending-verdict", action="store_true")

    args = ap.parse_args(argv)
    path = args.registry or default_registry_path()
    if not path:
        print("dispatch_registry: no registry path (no deployment "
              "config)", file=sys.stderr)
        return 2

    try:
        if args.cmd == "record":
            unit = unit_key(args.repo, args.issue, args.phase)
            row = {"unit": unit, "repo": short_repo(args.repo),
                   "issue": int(args.issue), "phase": args.phase,
                   "event": args.event}
            for key, value in (("run_id", args.run_id),
                               ("route", args.route),
                               ("branch", args.branch),
                               ("pr", args.pr),
                               ("verdict", args.verdict),
                               ("disposition", args.disposition),
                               ("supersedes", args.supersedes)):
                if value is not None:
                    row[key] = value
            row = append_event(path, row)
            if args.json:
                print(json.dumps(row, indent=1))
            else:
                print(f"RECORDED: {unit} {args.event} -> {path}")
            return 0

        if args.cmd == "backfill":
            events = read_events(path)
            row = backfill(events, args.repo, args.pr, args.branch,
                           verdict=args.verdict)
            if row is None:
                print(f"SKIP: unit for PR #{args.pr} already has "
                      "registry rows, or the branch does not parse")
                return 0
            row = append_event(path, row)
            if args.json:
                print(json.dumps(row, indent=1))
            else:
                print(f"BACKFILLED: {row['unit']} PR #{args.pr} "
                      f"recorded live -> {path}")
            return 0

        if args.cmd == "backfill-scan":
            appended = backfill_scan(path, args.repo, gh_open_prs(args.repo))
            if args.json:
                print(json.dumps({"backfilled": appended}, indent=1))
            else:
                for row in appended:
                    print(f"BACKFILLED: {row['unit']} PR #{row['pr']}")
                print(f"backfill-scan: {len(appended)} unit(s) recorded")
            return 0

        unit, issue, phase = _resolve_unit(args)
        events = read_events(path)
        state = unit_state(events, unit)

        if args.cmd == "status":
            if args.json:
                print(json.dumps(state, indent=1))
            else:
                print(f"{unit}: {state['status']} "
                      f"({state['events']} event(s), "
                      f"{len(state['live_prs'])} live PR(s), "
                      f"{state['unmatched_dispatches']} unmatched "
                      "dispatch(es))")
                for entry in state["all_prs"]:
                    print(f"  PR #{entry['pr']}: "
                          f"verdict={entry['verdict'] or '-'} "
                          f"disposed={entry['disposed'] or '-'}")
            return 0

        if args.cmd == "check":
            result = dispatch_check(state)
            _print_result(
                result, args.json,
                f"OK: {unit} is clear",
                result["reason"], result["blocked"])
            return 1 if result["blocked"] else 0

        if args.cmd == "register-check":
            result = registration_check(state, args.pr)
            if not result["duplicate"] and not result["already_recorded"]:
                row = {"unit": unit, "repo": short_repo(args.repo),
                       "issue": issue, "phase": phase,
                       "event": "pr_opened", "pr": int(args.pr),
                       "route": "supervisor"}
                if args.verdict:
                    row["verdict"] = args.verdict
                if args.run_id:
                    row["run_id"] = args.run_id
                if getattr(args, "branch", None):
                    row["branch"] = args.branch
                append_event(path, row)
                result["recorded"] = True
            _print_result(
                result, args.json,
                f"OK: PR #{args.pr} registered for {unit}",
                result["reason"], result["duplicate"])
            return 1 if result["duplicate"] else 0

        if args.cmd == "merge-check":
            result = merge_check(state, args.pr)
            _print_result(
                result, args.json,
                f"OK: PR #{args.pr} may merge for {unit}",
                result["reason"], result["hold"])
            return 1 if result["hold"] else 0

        if args.cmd == "expire":
            missing = [name for name, ok in (
                ("--no-live-worker", args.no_live_worker),
                ("--no-open-pr", args.no_open_pr),
                ("--no-pending-verdict", args.no_pending_verdict))
                if not ok]
            if missing:
                print("dispatch_registry: expire requires the caller "
                      "to assert " + ", ".join(missing) +
                      "; the claim is NOT expired", file=sys.stderr)
                return 2
            if state["live_prs"] or state["pending_verdicts"]:
                print(f"dispatch_registry: REFUSED: {unit} still has "
                      "a live PR or an undisposed verdict in the "
                      "registry", file=sys.stderr)
                return 1
            row = append_event(path, {
                "unit": unit, "repo": short_repo(args.repo),
                "issue": issue, "phase": phase, "event": "disposed",
                "disposition": "reconciled_expired",
                "route": "reconciliation"})
            if args.json:
                print(json.dumps(row, indent=1))
            else:
                print(f"EXPIRED: {unit} reconciled as disposed "
                      f"-> {path}")
            return 0
    except ValueError as exc:
        print(f"dispatch_registry: {exc}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as exc:
        print(f"dispatch_registry: gh failed: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
