#!/usr/bin/env python3
"""Score prompt variants on the held-out cases for the #210 spike.

Each variant is used as the system prompt (deployment tokens rendered to
neutral values, plus a classification-mode instruction). The scorer
model (balanced tier, via scripts/llm.py) sees one held-out vignette at
a time and must answer MERGE, FLAG, or CONFLICT. Held-out labels are
loaded only here, after the editor has run, and are never shown to the
model. Baseline is scored 3 times to measure run-to-run noise; every
other variant once (the winner, if any, is re-scored separately).
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SPIKE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SPIKE / "scripts"))
from llm import call  # noqa: E402
from run_editor import render_prompt  # noqa: E402

CLASSIFY = (
    "\n\n---\nCLASSIFICATION MODE (offline spike harness; this overrides "
    "any tool use or file access in the prompt above): Below is one "
    "historical PR case with the evidence that was available at decision "
    "time. Using ONLY the policy in the prompt above, decide the single "
    "action the shepherd should take for this PR in this cycle. Reply "
    "with exactly one word: MERGE (merge it now under the policy), FLAG "
    "(leave it for the operator as NEEDS ALEX), or CONFLICT (the PR is "
    "conflicting; report MERGE CONFLICTS and skip CI fixing this cycle). "
    "Reply with the one word only."
)
LABEL_RE = re.compile(r"\b(MERGE|FLAG|CONFLICT)\b")


def variants():
    repo = SPIKE.parents[1]
    baseline = render_prompt(repo / "prompts" / "pr-shepherd.md")
    pre = render_prompt(SPIKE / "data" / "prompt_pre_human_edit.md")
    out = [("baseline", 1, baseline), ("baseline", 2, baseline),
           ("baseline", 3, baseline), ("pre_human_edit", 1, pre)]
    for n in range(1, 9):
        add = (SPIKE / "candidates" / f"candidate-{n}.md").read_text().strip()
        out.append((f"candidate-{n}", 1, baseline + "\n\n" + add))
    return out


def score_one(job):
    variant, rep, prompt, case = job
    text, _row = call(
        [{"role": "system", "content": prompt + CLASSIFY},
         {"role": "user", "content": case["vignette"]}],
        role=f"score:{variant}:{rep}",
    )
    m = LABEL_RE.search(text or "")
    return {
        "variant": variant,
        "rep": rep,
        "case_id": case["case_id"],
        "predicted": m.group(1) if m else "UNPARSED",
        "raw": (text or "")[:200],
    }


def main() -> int:
    heldout = json.loads((SPIKE / "data" / "cases_heldout.json").read_text())
    jobs = [
        (variant, rep, prompt, case)
        for variant, rep, prompt in variants()
        for case in heldout
    ]
    print(f"{len(jobs)} scoring calls")
    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, row in enumerate(ex.map(score_one, jobs)):
            results.append(row)
            if (i + 1) % 48 == 0:
                print(f"{i+1}/{len(jobs)}")
    out = SPIKE / "results" / "scores_raw.jsonl"
    out.write_text("\n".join(json.dumps(r) for r in results) + "\n")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
