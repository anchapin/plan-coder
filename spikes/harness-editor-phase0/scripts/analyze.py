#!/usr/bin/env python3
"""Summarize scores_raw.jsonl into measurements for the #210 report.

Metrics per variant/rep: accuracy against the held-out labels, balanced
accuracy (mean per-class recall), and per-class recall. Noise band from
the 3 baseline repetitions: range and standard deviation of accuracy.
"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

SPIKE = Path(__file__).resolve().parent.parent
CLASSES = ["MERGE", "FLAG", "CONFLICT"]


def metrics(rows, labels):
    n = len(rows)
    correct = sum(1 for r in rows if r["predicted"] == labels[r["case_id"]])
    recalls = {}
    for cls in CLASSES:
        sel = [r for r in rows if labels[r["case_id"]] == cls]
        recalls[cls] = (
            sum(1 for r in sel if r["predicted"] == cls) / len(sel)
            if sel else None
        )
    bal = sum(v for v in recalls.values() if v is not None) / len(
        [v for v in recalls.values() if v is not None]
    )
    return {
        "n": n,
        "accuracy": round(correct / n, 4) if n else 0,
        "balanced_accuracy": round(bal, 4),
        "recall": {k: (round(v, 4) if v is not None else None)
                   for k, v in recalls.items()},
        "unparsed": sum(1 for r in rows if r["predicted"] == "UNPARSED"),
    }


def main() -> int:
    labels = json.loads((SPIKE / "data" / "labels_heldout.json").read_text())
    raw = [json.loads(l) for l in
           (SPIKE / "results" / "scores_raw.jsonl").read_text().splitlines()]
    extra_path = SPIKE / "results" / "scores_extra.jsonl"
    if extra_path.exists():
        raw += [json.loads(l) for l in
                extra_path.read_text().splitlines() if l.strip()]
    groups = defaultdict(list)
    for r in raw:
        groups[(r["variant"], r["rep"])].append(r)
    summary = {}
    for (variant, rep), rows in sorted(groups.items()):
        summary[f"{variant}#{rep}"] = metrics(rows, labels)
    base_accs = [v["accuracy"] for k, v in summary.items()
                 if k.startswith("baseline#")]
    noise = {
        "baseline_reps": len(base_accs),
        "baseline_accuracy_mean": round(statistics.mean(base_accs), 4),
        "baseline_accuracy_range": round(max(base_accs) - min(base_accs), 4),
        "baseline_accuracy_sd": round(statistics.pstdev(base_accs), 4)
        if len(base_accs) > 1 else 0,
    }
    cand = {k: v for k, v in summary.items() if k.startswith("candidate-")}
    best = max(cand.items(), key=lambda kv: kv[1]["accuracy"]) if cand else None
    out = {
        "noise": noise,
        "variants": summary,
        "best_candidate": best[0] if best else None,
        "best_candidate_accuracy": best[1]["accuracy"] if best else None,
        "margin_over_baseline_mean": round(
            best[1]["accuracy"] - noise["baseline_accuracy_mean"], 4
        ) if best else None,
        "majority_class_baseline_accuracy": 0.5,  # 12 of 24 held-out are MERGE
    }
    (SPIKE / "results" / "measurements.json").write_text(
        json.dumps(out, indent=1)
    )
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
