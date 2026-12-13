# Spike #199 Phase 0 report: Alien-mined coherence x unavailability ideation

Source: Artiles et al., "The Alien Space of Science" (arXiv:2603.01092v3); code
github.com/alejandrohdez00/alien-space-of-science (MIT, commit a55d660), run
unmodified in an isolated sandbox. All LLM calls went through the plan-coder
harness provider layer (agent.py imported as a library, token-plan providers
minimax and zai). No spend, no new accounts or keys, no installs into
plan-coder, public papers only.

## Measurements

### Part A: atomization pilot (50 papers already collected by the research watches)

| Metric | Measured | PROCEED bar | KILL bar | Result |
|---|---|---|---|---|
| Blind-judged strong rate (72-atom sample) | 61.1% (44 strong, 28 medium, 0 weak) | >= 70% | < 50% | between bars |
| Paper-specific paraphrase rate | 4.2% (3 of 72) | <= 20% | > 40% | PROCEED bar met |
| Cross-paper cluster coverage | 62.5% (333 of 533 atoms) | >= 50% | < 30% | PROCEED bar met |

Supporting numbers: 533 final atoms from 50 papers (about 10.7 per paper).
Clustering (bge-large-en-v1.5 embeddings, UMAP + HDBSCAN at the source's
defaults) produced 41 clusters plus 68 noise atoms; 27 clusters draw atoms
from 3 or more distinct papers. The pipeline's own refinement ratings called
76.2% of atoms strong (406 of 533); the blind judge, using the same rubric,
called 61.1% strong on the sample. The self-rating runs about 15 points
hotter than the blind rating.

### Part B: released-sampler diversity test (LLM-research domain)

| Metric | Alien (beta = 0.7) | Baseline (LLM selection) | Bar | Result |
|---|---|---|---|---|
| Mean blind quality (1 to 5) | 3.53 | 4.03 | drop <= 0.3 to PROCEED; drop > 0.5 to KILL | drop = 0.50 |
| Blind pairwise win rate | 26.7% (8 of 30) | 73.3% | >= 45% Alien wins as quality alternative | failed |
| Mean pairwise cosine similarity (lower = more diverse) | 0.7990 | 0.8006 | >= 25% reduction to PROCEED; < 10% gain to KILL | 0.20% reduction |
| Distinct directions (judge grouping) | 1 | 1 | distinct directions up | no difference (judge pass degenerated, see notes) |

Sampler pool: 8,105 unique triplets from 10,000 samples (k = 3, seed 42),
scored by the released coherence and availability models.

The Alien quality distribution is bimodal: mostly 4s and 5s, with five
proposals rated 1 (incoherent). The baseline has one 1 and two 2s. The
unavailability-heavy end of the fused ranking includes triplets whose
reconstructions do not hold together, and the coherence score in the fusion
does not keep them out of the top 30.

### Part C: fusion sanity check (supporting evidence only)

| Comparison | Top-30 overlap | Spearman (full pool) |
|---|---|---|
| beta 0 vs beta 0.7 | 0.00 (0 of 30 shared) | 0.064 |
| beta 0 vs beta 0.4 | 0.00 | 0.807 |
| beta 0.4 vs beta 0.7 | 0.80 | 0.585 |

Bar: PROCEED as supporting evidence if the beta 0.7 top-30 overlaps the
beta 0 top-30 by <= 70%; KILL the fusion claim if overlap > 90%. Measured
overlap is 0%, so the fusion plainly does change what the ranking returns.
Part B shows that, in this domain and against this baseline, the change
does not buy measured diversity and costs quality.

## Verdict

- Part A: BORDERLINE. The strong rate (61.1%) falls between the pre-registered
  KILL line (50%) and PROCEED line (70%); the paraphrase and cross-paper
  metrics both clear their PROCEED bars. Per the issue, a between-bars result
  is Alex's call.
- Part B: KILL. The diversity gain is 0.20% on the embedding metric, far
  under the 10% KILL line, and neither quality measure clears its PROCEED
  bar (0.50 point mean drop, 26.7% pairwise win rate). The quality KILL
  clause (drop > 0.5) is not tripped; the drop is exactly 0.50. The
  diversity clause decides it.
- Part C: PROCEED as supporting evidence only (overlap 0% <= 70%). The
  fusion reorders the ranking completely; it just does not reorder it
  toward a better portfolio here.

Combined reading, following the issue's branch rules: a Phase 1 covering
the two-score ranking is not supported (Part B killed it). If Alex calls
Part A a pass, a Phase 1 could cover only the atomization prompts as an
extraction spec. If Alex calls Part A a kill, the spike is a program-level
KILL. The merge and close decision on this PR and issue #199 is Alex's.

## Method

Part A. Corpus: 50 papers the research watches had already collected. 48
came from the watches' reported (seen) sets with retrievable full text;
2 more (arXiv 2610.39111, 2610.36014) came from the wisard watch's own run
digests to reach 50. The seen sets held 57 unique papers; 9 could not be
retrieved in full text (paywalled Elsevier and Taylor and Francis items,
403s, one MDPI item that 404s everywhere). One paper (arXiv 2611.37262)
was recovered through arXiv HTML after its PDF 404ed. Full provenance in
partA/papers_manifest.json. Each paper ran through the source atomization
pipeline with the prompts verbatim (blog summary, idea extraction,
rating and refinement), balanced tier (MiniMax-M2.7). Deviation from the
source: the blog stage received extracted full text (truncated at 60,000
characters) instead of the PDF as a document input. The atom set follows
the source's own load rule (revised text where present, keep quality
other than weak); one atom carried a null quality rating and was kept by
that rule. Blind judging: 72 atoms, seeded shuffle, provenance stripped,
flagship judge (GLM-5.3, zai-first chain) applying the source rating
rubric plus a paper-specific-paraphrase flag.

Part B. The released sampler ran unmodified (10,000 generations, betas
0, 0.4, 0.7, top-k covering the full pool, CPU). The source's own
two-tower permutation-invariance check passed (0.319565 vs 0.319566).
Alien portfolio: top 30 triplets at beta 0.7. Baseline portfolio: 30
triplets picked by a flagship selector (MiniMax-M3) from the same
273-cluster catalogue using the source LLM_SELECTION_PROMPT verbatim,
15 independent picks plus 15 batch-aware picks (the selector saw its
prior picks and had to choose a distinct direction). Catalogue names
were truncated to 300 characters in the prompt; several super-atom
texts are far longer. All 60 triplets were decoded with the source
RECONSTRUCTION_PROMPT verbatim and the same decoder (balanced tier,
MiniMax-M2.7), so both portfolios pass through the identical
reconstruction step as the source's baseline pack. Judging was blind
(proposals anonymized P01 to P60, key in partB/blind_key.json), flagship
judge (GLM-5.3, zai-first): per-idea quality in batches, 30 pairwise
comparisons with randomized A/B order, and diversity by embedding
similarity plus a judge grouping pass. Judges saw truncated proposal
text (first 4,500 characters for quality, 6,000 for pairs; proposals run
12,000 to 16,000 characters), the same truncation for both portfolios.

Part C. Fusion scores recomputed over the full 8,105-triplet pool from
the z-scores in the sampler dump; overlaps and Spearman correlations
between the beta rankings as tabled above.

## Notes and incidents

- The distinct-direction judge pass degenerated: it grouped each
  portfolio into a single direction, so it discriminates nothing. The
  embedding similarity is the usable diversity number, and on it the
  portfolios are effectively tied (0.7990 vs 0.8006). A 25% diversity
  improvement on either operationalization was never close.
- bge-large cosine similarities on long technical proposals sit near
  0.80 for both portfolios; the metric has a high floor, which cuts
  against finding a 25% reduction for any selector. The pairwise and
  quality results point the same way, so the KILL does not rest on the
  similarity metric alone.
- One baseline selection call died on provider read timeouts mid-run;
  the 19 completed picks were recovered from the run log and the run
  resumed. One judging run was killed by a runtime restart at 52 of 60
  quality ratings; resumable partials were added and the rerun completed
  (quality re-judged in full; the anonymization seed is fixed, so the
  blind codes are identical across runs).
- MiniMax-M2.7 sometimes emits a think block before its JSON; the
  response parser strips think blocks. Two early atomization failures
  traced to a thread race in the harness credential helper's lazy init;
  fixed by pre-warming it in the main thread.

## Token usage (token-plan providers, no per-call spend)

| Provider | Model | Tier | Use | Calls | Tokens |
|---|---|---|---|---|---|
| minimax | MiniMax-M2.7 | balanced | Part A atomization | 170 | 1,459,689 |
| minimax | MiniMax-M2.7 | balanced | Part B reconstruction | 60 | 191,910 |
| minimax | MiniMax-M3 | flagship | Part B baseline selection | 31 | 583,842 |
| zai | GLM-5.3 | flagship | Part A blind judging | 9 | 73,014 |
| zai | GLM-5.3 | flagship | Part B judging (quality, pairs, diversity) | 60 | 307,014 |
| minimax | MiniMax-M2.7 | balanced | smoke and debug | 2 | 5,059 |
| **Total** | | | | **332** | **2,620,528** |

Full per-call log in usage.jsonl.

## Artifacts

- prompts/: the verbatim source prompts used (atomization_prompts.py,
  llm_selection_prompt.txt, reconstruction_prompt.txt).
- partA/: papers_manifest.json (corpus provenance), atomized/ (per-paper
  blog summary, extracted ideas, refined ideas), partA_atoms.json (all
  533 atoms with cluster assignments), partA_clusters.json (clustering
  metrics), partA_blind.json (blind sample and verdicts).
- partB/: triplets.json and baseline_selections.json (both portfolios),
  proposals_raw/ (all 60 reconstructed proposals), blind_key.json,
  judging_results.json (quality, pairwise, diversity, Part C),
  partC.json, quality_partial.json, pairs_partial.json.
- scripts/: the drivers used (fetch_papers.py, recover_papers.py,
  atomize.py, cluster_and_judge.py, partb.py, judge_b.py, llm.py).
- usage.jsonl: per-call provider, model, and token counts.
