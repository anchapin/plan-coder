#!/usr/bin/env python3
"""Part A measurement for spike #199: clustering yield + blind judging.

Atom set follows the source's load_all_atoms rule: from each paper's
refined_ideas.json take text = revised_idea or idea, keep quality != weak.
Clustering mirrors the source defaults: BAAI/bge-large-en-v1.5 embeddings,
UMAP (5 components, 15 neighbours, min_dist 0, cosine) + HDBSCAN
(min_cluster_size 5, min_samples 3, cluster_selection_method eom).
Blind judging: a shuffled, provenance-stripped sample of >=60 final atoms
is rated by an independent judge (flagship tier, zai-first) using the
source rating rubric, plus a paper-specific-paraphrase flag.
"""
import json
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import llm  # noqa: E402

WORK = Path(__file__).parent
SEED = 199


def load_atoms():
    atoms = []
    for pdir in sorted((WORK / "atomized").iterdir()):
        ref = pdir / "refined_ideas.json"
        if not ref.exists():
            continue
        data = json.loads(ref.read_text())
        for r in data.get("ratings", []):
            text = r.get("revised_idea") or r.get("idea")
            if text and r.get("quality") != "weak":
                atoms.append({
                    "text": text,
                    "paper": pdir.name,
                    "pipeline_quality": r.get("quality"),
                    "original": r.get("idea"),
                    "was_revised": bool(r.get("revised_idea")),
                })
    return atoms


def cluster(atoms):
    from sentence_transformers import SentenceTransformer
    from umap import UMAP
    from sklearn.cluster import HDBSCAN
    model = SentenceTransformer("BAAI/bge-large-en-v1.5", device="cpu")
    emb = model.encode([a["text"] for a in atoms], show_progress_bar=False,
                       normalize_embeddings=True)
    np.save(WORK / "atom_embeddings.npy", emb)
    reduced = UMAP(n_components=5, n_neighbors=15, min_dist=0.0,
                   metric="cosine", random_state=SEED).fit_transform(emb)
    labels = HDBSCAN(min_cluster_size=5, min_samples=3,
                     cluster_selection_method="eom").fit_predict(reduced)
    return labels


JUDGE_PROMPT = """<task_description>
You are blind-rating extracted "atoms of knowledge" from research papers.
You do not know which paper any atom came from. For each atom, rate its
quality as a standalone, transferable insight, and judge whether it is a
paper-specific paraphrase.
</task_description>

<rating_criteria>
**strong**:
- Fully self-contained, understandable without any external context
- Passes the "foreign reader test": a researcher from a different field could understand it
- Includes both mechanism (what) and sufficient context (why it matters)
- No dangling references ("this approach", "the method" without antecedent)
- Method names, if present, are explained rather than assumed
- Likely to cluster meaningfully with related ideas from other domains

**medium**:
- Mostly self-contained but has minor issues (slightly too specific to one
  paper, a term needing more context, or significance not fully clear)

**weak**:
- Significant issues: dangling references, unexplained terms, depends on the
  source paper, method name used as a crutch, or purely procedural
</rating_criteria>

<paraphrase_criterion>
Mark paraphrase=true when the atom merely restates one specific paper's own
contribution in that paper's terms, so that it could not plausibly cluster
with atoms from other papers (for example it is tied to one named system,
one dataset, or one paper's specific experimental setup). Mark false when
the atom states a transferable mechanism or principle, even if it names a
method, as long as the mechanism is explained.
</paraphrase_criterion>

<atoms>
{atoms_block}
</atoms>

<output_format>
Return ONLY a valid JSON object in this exact format:
{{"ratings": [{{"id": "B001", "quality": "strong|medium|weak", "paraphrase": true|false, "rationale": "one sentence"}}]}}
Cover every atom id, in order. Write the rationale before deciding, and be
critical: strong is earned, not default.
</output_format>"""


def blind_judge(atoms, n_sample=72):
    rng = random.Random(SEED)
    idx = list(range(len(atoms)))
    rng.shuffle(idx)
    sample_idx = sorted(idx[:n_sample])
    sample = [atoms[i] for i in sample_idx]
    for j, a in enumerate(sample):
        a["blind_id"] = f"B{j+1:03d}"
    verdicts = {}
    batch = 8
    for start in range(0, len(sample), batch):
        chunk = sample[start:start + batch]
        block = "\n\n".join(f"[{a['blind_id']}] {a['text']}" for a in chunk)
        raw = None
        for attempt in range(3):
            raw = llm.complete(JUDGE_PROMPT.format(atoms_block=block),
                               tier="flagship", providers=("zai", "minimax"),
                               tag=f"A:judge:{start}")
            try:
                parsed = llm.extract_json(raw)["ratings"]
                break
            except Exception:  # noqa: BLE001
                if attempt == 2:
                    raise
        for v in parsed:
            verdicts[v["id"]] = v
        print(f"judged {start + len(chunk)}/{len(sample)}", flush=True)
    return sample, verdicts


def main():
    atoms = load_atoms()
    print(f"{len(atoms)} final atoms from "
          f"{len(set(a['paper'] for a in atoms))} papers")
    labels = cluster(atoms)
    for a, lab in zip(atoms, labels):
        a["cluster"] = int(lab)
    clusters = {}
    for a in atoms:
        if a["cluster"] >= 0:
            clusters.setdefault(a["cluster"], []).append(a)
    cross = {cid: len(set(a["paper"] for a in members)) >= 3
             for cid, members in clusters.items()}
    n_cross_atoms = sum(1 for a in atoms
                        if a["cluster"] >= 0 and cross[a["cluster"]])
    stats = {
        "n_atoms": len(atoms),
        "n_papers": len(set(a["paper"] for a in atoms)),
        "n_clusters": len(clusters),
        "n_noise": sum(1 for a in atoms if a["cluster"] < 0),
        "n_cross_paper_clusters": sum(1 for v in cross.values() if v),
        "atoms_in_cross_paper_clusters": n_cross_atoms,
        "cross_paper_coverage": n_cross_atoms / len(atoms) if atoms else 0,
        "pipeline_quality_counts": {},
        "cluster_sizes": {str(cid): len(m) for cid, m in clusters.items()},
        "cluster_paper_spread": {str(cid): len(set(a["paper"] for a in m))
                                 for cid, m in clusters.items()},
    }
    for a in atoms:
        q = a["pipeline_quality"]
        stats["pipeline_quality_counts"][q] = \
            stats["pipeline_quality_counts"].get(q, 0) + 1
    print(json.dumps(stats, indent=1))

    sample, verdicts = blind_judge(atoms)
    judged = []
    for a in sample:
        v = verdicts.get(a["blind_id"])
        if v:
            judged.append({**a, "blind_quality": v["quality"],
                           "blind_paraphrase": bool(v["paraphrase"]),
                           "blind_rationale": v.get("rationale", "")})
    n = len(judged)
    blind_stats = {
        "n_judged": n,
        "strong": sum(1 for j in judged if j["blind_quality"] == "strong"),
        "medium": sum(1 for j in judged if j["blind_quality"] == "medium"),
        "weak": sum(1 for j in judged if j["blind_quality"] == "weak"),
        "paraphrase": sum(1 for j in judged if j["blind_paraphrase"]),
    }
    blind_stats["frac_strong"] = blind_stats["strong"] / n
    blind_stats["frac_paraphrase"] = blind_stats["paraphrase"] / n
    print(json.dumps(blind_stats, indent=1))

    (WORK / "partA_atoms.json").write_text(json.dumps(atoms, indent=1))
    (WORK / "partA_cluster_stats.json").write_text(json.dumps(stats, indent=1))
    (WORK / "partA_blind.json").write_text(json.dumps(
        {"stats": blind_stats, "judged": judged}, indent=1))


if __name__ == "__main__":
    main()
