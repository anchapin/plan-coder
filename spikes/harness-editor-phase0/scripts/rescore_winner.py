#!/usr/bin/env python3
"""Re-score the round-1 winner (candidate-5) twice more, to test whether
its perfect score is stable or a single-run fluctuation."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SPIKE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SPIKE / "scripts"))
from run_editor import render_prompt  # noqa: E402
from score import score_one  # noqa: E402


def main() -> int:
    repo = SPIKE.parents[1]
    baseline = render_prompt(repo / "prompts" / "pr-shepherd.md")
    add = (SPIKE / "candidates" / "candidate-5.md").read_text().strip()
    prompt = baseline + "\n\n" + add
    heldout = json.loads((SPIKE / "data" / "cases_heldout.json").read_text())
    jobs = [("candidate-5", rep, prompt, case)
            for rep in (2, 3) for case in heldout]
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(score_one, jobs))
    out = SPIKE / "results" / "scores_extra.jsonl"
    out.write_text("\n".join(json.dumps(r) for r in results) + "\n")
    print("wrote", out, len(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
