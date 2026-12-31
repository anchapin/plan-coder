#!/usr/bin/env python3
"""Part B for spike #199: baseline triplet selection + reconstruction.

Alien portfolio: top-30 triplets at beta=0.7 from the released sampler run
(results/spike199). Baseline portfolio: 30 triplets chosen by a flagship-tier
LLM from the same 273-atom catalogue using the source LLM_SELECTION_PROMPT:
15 independent selections + 15 batch-aware selections (the selector sees
its own prior selections and must pick something distinct). All 60 triplets
are then decoded through the source RECONSTRUCTION_PROMPT, verbatim, with
the same decoder (balanced tier), so both portfolios pass through the same
reconstruction step as in the source baseline pack.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, "/home/hatch/workspace/fixtrees/alien-sandbox/src")
sys.path.insert(0, str(Path(__file__).parent))
from generation.prompts import LLM_SELECTION_PROMPT, RECONSTRUCTION_PROMPT  # noqa: E402
import llm  # noqa: E402

WORK = Path(__file__).parent
SRC = Path("/home/hatch/workspace/fixtrees/alien-sandbox/src")
OUT = WORK / "partB"
OUT.mkdir(exist_ok=True)
NAME_TRUNC = 300  # chars per atom name in the selection catalogue


def load_catalogue():
    d = json.loads((SRC / "papers" / "clusters_80.json").read_text())
    return {int(k): v["name"] for k, v in d["clusters"].items()}


def catalogue_text(cat):
    lines = []
    for cid in sorted(cat):
        name = cat[cid]
        if len(name) > NAME_TRUNC:
            name = name[:NAME_TRUNC - 3] + "..."
        lines.append(f"[ID: {cid}] {name}")
    return "\n".join(lines)


def format_super_atoms(cat, ids):
    return "\n".join(f"{i}. {cat[c]}" for i, c in enumerate(ids, 1))


def select_one(cat, cat_text, prior, batch_aware):
    prompt = LLM_SELECTION_PROMPT.format(
        n_select=3, super_atoms_list=cat_text)
    if batch_aware and prior:
        listing = "\n".join(
            f"- triplet {sorted(t)}: " +
            " | ".join(cat[c][:80] + "..." for c in sorted(t))
            for t in prior)
        prompt += (
            "\n\n<already_selected>\n"
            "A previous batch already produced the combinations below. "
            "Select a combination that is clearly distinct from every one "
            "of them: different atoms, and a different research direction, "
            "not a variation on the same theme.\n" + listing +
            "\n</already_selected>")
    for attempt in range(3):
        try:
            raw = llm.complete(prompt, tier="flagship",
                               providers=("minimax", "zai"),
                               tag="B:select")
        except RuntimeError:
            if attempt == 2:
                return None
            import time
            time.sleep(30)
            continue
        try:
            ids = llm.extract_json(raw)["selected_ids"]
            ids = [int(i) for i in ids]
            if (len(ids) == 3 and len(set(ids)) == 3
                    and all(i in cat for i in ids)
                    and tuple(sorted(ids)) not in prior):
                return tuple(sorted(ids))
        except Exception:  # noqa: BLE001
            pass
    return None


def reconstruct(cat, ids, label):
    path = OUT / "proposals_raw" / f"{label}.md"
    if path.exists():
        return path.read_text()
    prompt = RECONSTRUCTION_PROMPT.format(
        super_atoms_text=format_super_atoms(cat, list(ids)))
    text = llm.complete(prompt, tier="balanced", tag=f"B:recon:{label}")
    path.parent.mkdir(exist_ok=True)
    path.write_text(text)
    return text


def main():
    cat = load_catalogue()
    cat_text = catalogue_text(cat)
    results = json.loads(
        (SRC / "results/spike199/k3/beta_0.7/results.json").read_text())
    alien = [tuple(s["cluster_ids"]) for s in results["top_k_sequences"][:30]]
    print(f"alien top-30 loaded; pool size {len(results['top_k_sequences'])}")

    sel_file = OUT / "baseline_selections.json"
    partial_file = OUT / "baseline_partial.json"
    if sel_file.exists():
        baseline = [tuple(x) for x in json.loads(sel_file.read_text())]
    else:
        baseline = []
        if partial_file.exists():
            baseline = [tuple(x) for x in
                        json.loads(partial_file.read_text())]
            print(f"resuming baseline from partial: {len(baseline)} picks")
        prior = set(baseline)
        n_plain = min(len(baseline), 15)
        for i in range(n_plain, 15):
            t = select_one(cat, cat_text, prior, batch_aware=False)
            if t:
                baseline.append(t)
                prior.add(t)
                partial_file.write_text(
                    json.dumps([list(x) for x in baseline]))
            print(f"plain selection {i + 1}: {t}", flush=True)
        for i in range(max(len(baseline) - 15, 0), 15):
            t = select_one(cat, cat_text, prior, batch_aware=True)
            if t:
                baseline.append(t)
                prior.add(t)
                partial_file.write_text(
                    json.dumps([list(x) for x in baseline]))
            print(f"batch-aware selection {i + 1}: {t}", flush=True)
        sel_file.write_text(json.dumps([list(t) for t in baseline], indent=1))
    print(f"baseline triplets: {len(baseline)}")

    jobs = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for i, t in enumerate(alien):
            jobs[ex.submit(reconstruct, cat, t, f"alien_{i + 1:02d}")] = \
                ("alien", i, t)
        for i, t in enumerate(baseline):
            jobs[ex.submit(reconstruct, cat, t, f"base_{i + 1:02d}")] = \
                ("baseline", i, t)
        for fut in as_completed(jobs):
            kind, i, t = jobs[fut]
            try:
                txt = fut.result()
                print(f"OK {kind}_{i + 1:02d} ({len(txt)} chars)", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"FAIL {kind}_{i + 1:02d}: {e}", flush=True)
    (OUT / "triplets.json").write_text(json.dumps(
        {"alien": [list(t) for t in alien],
         "baseline": [list(t) for t in baseline]}, indent=1))


if __name__ == "__main__":
    main()
