#!/usr/bin/env python3
"""Part B blind judging + Part C fusion analysis for spike #199.

Judging is blind: proposals are anonymized (P01..P60, seeded shuffle),
portfolio identity is kept in a separate key file the judge never sees.
- Per-idea quality/coherence: 1-5 scale, flagship judge (zai-first).
- Pairwise: Alien_i vs Baseline_i in anonymized A/B order, judge picks the
  better proposal; gives the blind win rate.
- Diversity: (a) mean pairwise cosine similarity of bge-large embeddings
  within each portfolio; (b) distinct-direction count per portfolio from a
  judge pass over anonymized titles + opening lines.
Part C: recompute fusion rankings over the full sampler pool at
beta = 0, 0.4, 0.7 from the z-scores in the results dump; report top-30
overlaps and Spearman rank correlations.
"""
import json
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import llm  # noqa: E402

WORK = Path(__file__).parent
SRC = Path("/home/hatch/workspace/fixtrees/alien-sandbox/src")
B = WORK / "partB"
SEED = 199


def load_proposals():
    props = []
    for kind in ("alien", "base"):
        for i in range(1, 31):
            p = B / "proposals_raw" / f"{kind}_{i:02d}.md"
            if p.exists():
                props.append({"kind": "alien" if kind == "alien" else "baseline",
                              "idx": i, "text": p.read_text()})
    return props


def title_of(text):
    for line in text.splitlines():
        line = line.strip().lstrip("#").strip()
        if line:
            return line[:120]
    return "(untitled)"


QUALITY_PROMPT = """<task_description>
Blind-rate research proposals. Each proposal describes a research
methodology synthesized from three conceptual building blocks. You do not
know how any proposal was produced. Rate each on quality and coherence.
</task_description>

<scale>
5: a unified, plausible methodology; components interlock; mechanism is
   concrete enough to implement; reads like one research contribution.
4: coherent and plausible with minor gaps or one loosely-fitting component.
3: understandable and partly coherent, but components sit side by side more
   than they interlock, or the mechanism stays vague.
2: mostly a list of techniques; weak connective logic; implausible steps.
1: incoherent, contradictory, or generic filler.
</scale>

<proposals>
{block}
</proposals>

<output_format>
Return ONLY a valid JSON object:
{{"ratings": [{{"id": "P01", "score": 1-5, "rationale": "one sentence"}}]}}
Cover every proposal id, in order. Be critical; 5 is rare.
</output_format>"""

PAIR_PROMPT = """<task_description>
Two research proposals, A and B, each synthesize a methodology from three
conceptual building blocks. Pick the one with higher quality and coherence:
a unified, plausible methodology whose components interlock and whose
mechanism is concrete. Judge only the text in front of you.
</task_description>

<proposal_a>
{a}
</proposal_a>

<proposal_b>
{b}
</proposal_b>

<output_format>
Return ONLY a valid JSON object:
{{"winner": "A" or "B", "rationale": "one sentence"}}
</output_format>"""

DIVERSITY_PROMPT = """<task_description>
Below are {n} short research-proposal summaries from one portfolio, labelled
only by code. Group them by underlying research direction: two proposals
share a direction when their core methodology and target problem are
substantially the same, even if wording differs. Count the distinct
directions and list each with its member codes.
</task_description>

<proposals>
{block}
</proposals>

<output_format>
Return ONLY a valid JSON object:
{{"directions": [{{"name": "short direction name", "members": ["P01"]}}],
  "distinct_count": <number of directions>}}
Every code must appear in exactly one direction.
</output_format>"""


def judge_quality(props):
    partial = B / "quality_partial.json"
    scores = {}
    if partial.exists():
        scores = json.loads(partial.read_text())
        print(f"resuming quality: {len(scores)} already scored", flush=True)
    batch = 4
    for start in range(0, len(props), batch):
        chunk = props[start:start + batch]
        if all(p["code"] in scores for p in chunk):
            continue
        block = "\n\n".join(
            f"[{p['code']}] {p['text'][:4500]}" for p in chunk)
        for attempt in range(3):
            raw = llm.complete(QUALITY_PROMPT.format(block=block),
                               tier="flagship", providers=("zai", "minimax"),
                               tag="B:quality")
            try:
                for v in llm.extract_json(raw)["ratings"]:
                    scores[v["id"]] = v["score"]
                break
            except Exception:  # noqa: BLE001
                if attempt == 2:
                    raise
        partial.write_text(json.dumps(scores))
        print(f"quality judged {start + len(chunk)}/{len(props)}", flush=True)
    return scores


def judge_pairs(pairs):
    partial = B / "pairs_partial.json"
    detail = []
    if partial.exists():
        detail = json.loads(partial.read_text())
        print(f"resuming pairs: {len(detail)} already judged", flush=True)
    wins = {"alien": 0, "baseline": 0}
    for d in detail:
        wins[d["winner"]] += 1
    for a_prop, b_prop, a_kind in pairs[len(detail):]:
        for attempt in range(3):
            try:
                raw = llm.complete(PAIR_PROMPT.format(a=a_prop["text"][:6000],
                                                      b=b_prop["text"][:6000]),
                                   tier="flagship", providers=("zai", "minimax"),
                                   tag="B:pair")
                v = llm.extract_json(raw)
                break
            except Exception:  # noqa: BLE001
                if attempt == 2:
                    raise
                import time
                time.sleep(20)
        winner_kind = a_kind if v["winner"] == "A" else (
            "baseline" if a_kind == "alien" else "alien")
        wins[winner_kind] += 1
        detail.append({"winner": winner_kind,
                       "rationale": v.get("rationale", "")})
        partial.write_text(json.dumps(detail))
        print(f"pair judged: {winner_kind}", flush=True)
    return wins, detail


def diversity(props_by_kind):
    from sentence_transformers import SentenceTransformer
    partial = B / "diversity_partial.json"
    out = {}
    if partial.exists():
        out = json.loads(partial.read_text())
    model = SentenceTransformer("BAAI/bge-large-en-v1.5", device="cpu")
    for kind, props in props_by_kind.items():
        if kind in out:
            print(kind, "cached", flush=True)
            continue
        emb = model.encode([p["text"] for p in props],
                           show_progress_bar=False, normalize_embeddings=True)
        sim = emb @ emb.T
        iu = np.triu_indices(len(props), k=1)
        mean_sim = float(sim[iu].mean())
        block = "\n".join(
            f"[{p['code']}] {title_of(p['text'])} :: "
            f"{' '.join(p['text'].split())[:200]}" for p in props)
        dj = None
        for attempt in range(4):
            try:
                raw = llm.complete(
                    DIVERSITY_PROMPT.format(n=len(props), block=block),
                    tier="flagship", providers=("zai", "minimax"),
                    tag="B:diversity")
                dj = llm.extract_json(raw)
                break
            except Exception:  # noqa: BLE001
                if attempt == 3:
                    raise
                import time
                time.sleep(30)
        out[kind] = {"mean_pairwise_similarity": mean_sim,
                     "distinct_directions": dj["distinct_count"],
                     "directions": dj["directions"]}
        partial.write_text(json.dumps(out))
        print(kind, out[kind]["distinct_directions"], mean_sim, flush=True)
    return out


def part_c():
    res = json.loads((SRC / "results/spike199/k3/beta_0.7/results.json").read_text())
    seqs = res["top_k_sequences"]
    zc = np.array([s["z_coherence"] for s in seqs])
    za = np.array([s["z_availability"] for s in seqs])
    keys = [tuple(s["cluster_ids"]) for s in seqs]
    from scipy.stats import spearmanr
    rankings = {}
    for beta in (0.0, 0.4, 0.7):
        fusion = (1 - beta) * zc + beta * za
        order = np.argsort(-fusion, kind="stable")
        rankings[beta] = (order, fusion)

    def top30(beta):
        return set(keys[i] for i in rankings[beta][0][:30])

    out = {"pool_size": len(seqs)}
    for b1, b2 in ((0.0, 0.7), (0.0, 0.4), (0.4, 0.7)):
        t1, t2 = top30(b1), top30(b2)
        out[f"overlap_{b1}_{b2}"] = len(t1 & t2) / 30
        out[f"spearman_{b1}_{b2}"] = float(
            spearmanr(rankings[b1][1], rankings[b2][1]).statistic)
    return out


def main():
    props = load_proposals()
    print(f"{len(props)} proposals loaded")
    rng = random.Random(SEED)
    order = list(range(len(props)))
    rng.shuffle(order)
    for code_i, pi in enumerate(order):
        props[pi]["code"] = f"P{code_i + 1:02d}"
    (B / "blind_key.json").write_text(json.dumps(
        {p["code"]: {"kind": p["kind"], "idx": p["idx"]} for p in props},
        indent=1))

    scores = judge_quality(props)
    for p in props:
        p["score"] = scores.get(p["code"])
    by_kind = {"alien": [p for p in props if p["kind"] == "alien"],
               "baseline": [p for p in props if p["kind"] == "baseline"]}
    quality = {}
    for kind, ps in by_kind.items():
        vals = [p["score"] for p in ps if p["score"] is not None]
        quality[kind] = {"mean": float(np.mean(vals)), "n": len(vals),
                         "scores": vals}
    print(json.dumps(quality, indent=1))

    alien_sorted = sorted(by_kind["alien"], key=lambda p: p["idx"])
    base_sorted = sorted(by_kind["baseline"], key=lambda p: p["idx"])
    pairs = []
    for a, b in zip(alien_sorted, base_sorted):
        if rng.random() < 0.5:
            pairs.append((a, b, "alien"))
        else:
            pairs.append((b, a, "baseline"))
    wins, pair_detail = judge_pairs(pairs)

    div = diversity(by_kind)
    pc = part_c()
    result = {"quality": quality, "pairwise_wins": wins,
              "pairwise_detail": pair_detail, "diversity": div, "partC": pc}
    (B / "judging_results.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({"quality": quality, "wins": wins, "partC": pc},
                     indent=1))


if __name__ == "__main__":
    main()
