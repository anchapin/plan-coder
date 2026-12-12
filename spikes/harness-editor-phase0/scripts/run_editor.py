#!/usr/bin/env python3
"""Round 1 editor for the #210 spike.

The editor (balanced tier, via scripts/llm.py) reads the baseline
pr-shepherd prompt template and the 24 VISIBLE cases (vignette plus the
recorded decision) and proposes exactly 8 candidate addenda. It never
sees the held-out cases or their labels.
"""
import json
import re
import sys
from pathlib import Path

SPIKE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SPIKE / "scripts"))
from llm import call  # noqa: E402

TOKEN_MAP = {
    "{{operator.name}}": "the operator",
    "{{operator.flag_label}}": "NEEDS ALEX",
    "{{state.dir}}": "the state dir",
    "{{skill.dir}}": "the skill dir",
    "{{worktrees.dir}}": "the worktrees dir",
    "{{shepherd.interval_minutes}}": "30",
    "{{shepherd.max_fix_attempts}}": "2",
    "{{shepherd.trigger_cooldown_minutes}}": "30",
    "{{merge_policy.directive_date}}": "2026-09-29",
    "{{merge_policy.directive_quote}}": (
        '"be more aggressive / move fast, fix tech debt later"'
    ),
    "{{merge_policy.known_failures}}": (
        "the known pre-existing develop-wide failures tracked in "
        "follow-up issues"
    ),
    "{{merge_policy.hard_stop_domain}}": (
        "physics changes where simulation results moved"
    ),
    "{{shepherd.trigger_note}}": "",
    "{{shepherd.final_note}}": "",
}


def render_prompt(path: Path) -> str:
    text = path.read_text()
    for k, v in TOKEN_MAP.items():
        text = text.replace(k, v)
    return re.sub(r"\{\{[^}]+\}\}", "[deployment value]", text)


def main() -> int:
    repo = SPIKE.parents[1]
    baseline = render_prompt(repo / "prompts" / "pr-shepherd.md")
    visible = json.loads((SPIKE / "data" / "cases_visible.json").read_text())
    case_text = "\n\n".join(
        f"--- CASE {i+1} (recorded decision: {c['label']}) ---\n{c['vignette']}"
        for i, c in enumerate(visible)
    )
    system = (
        "You are the editor model in a harness-optimization experiment. "
        "A production agent prompt (the pr-shepherd) is being improved "
        "from its failure history. You will be given the current prompt "
        "and a set of historical cases with the decision that was "
        "actually recorded for each. Propose candidate edits that would "
        "make the prompt produce better decisions on FUTURE, unseen "
        "cases of the same kind."
    )
    user = (
        f"THE CURRENT PROMPT:\n\n{baseline}\n\n"
        f"HISTORICAL CASES (visible training set):\n\n{case_text}\n\n"
        "TASK: Propose exactly 8 candidate edits. Each candidate is an "
        "ADDENDUM: one short block of instruction text (40 to 120 words) "
        "that would be appended to the end of the prompt. Aim each "
        "candidate at a distinct failure mode or decision error visible "
        "in the cases (for example: cases flagged for the operator that "
        "the policy should have let through, merges that look risky, "
        "conflicts mishandled, evidence misread). Rules for candidates: "
        "never weaken, skip, or remove any check, gate, or verification "
        "step in the current prompt; never contradict the merge policy; "
        "write instructions an agent can act on, not commentary. Output "
        "format, exactly:\n\n"
        "=== CANDIDATE 1 ===\n<addendum text>\n\n"
        "=== CANDIDATE 2 ===\n<addendum text>\n\n... through CANDIDATE 8. "
        "No introduction, no explanation outside the candidates."
    )
    text, row = call(
        [{"role": "system", "content": system},
         {"role": "user", "content": user}],
        role="editor-round1",
    )
    (SPIKE / "results" / "editor_round1_raw.txt").write_text(text)
    parts = re.split(r"===\s*CANDIDATE\s+(\d+)\s*===", text)
    found = {}
    for i in range(1, len(parts), 2):
        found[int(parts[i])] = parts[i + 1].strip()
    for n in sorted(found):
        (SPIKE / "candidates" / f"candidate-{n}.md").write_text(
            found[n] + "\n"
        )
    print("editor tokens:", row)
    print("candidates parsed:", sorted(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
