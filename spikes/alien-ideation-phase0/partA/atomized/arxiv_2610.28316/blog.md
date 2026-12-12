<think>
We need produce blog ~2 pages methodology only no experiments/results. Need synthesize. Need be careful future paper claims perhaps no issue. Need headings markdown. Explain intuitive. Exclude empirical eval entirely, avoid mentioning validated results. Focus methodology. Around perhaps 1400-1800 words? 2 pages ~1200. Need cover benchmark creation, evaluation pipeline add/remove/change, scoring. No results. "Experiments" section omitted. Could mention limitations methodological. Ensure no empirical evaluations. Technical audience accessible.

Need explain judge-free nuance VLM used non-scoring ambiguous crops and creation. Equations maybe accessible. Include method only. Could call exact count. Need ensure formulas correct, especially OC remove weird a/NGT can exceed 1 clipped. Change formula f1+f2/NGT clip.

Let's craft title, intro, sections. Approximately 2 pages maybe 1500 words. No empirical claims. Avoid outcome/performance. Methodology includes design choices. No "results reveal". We can say purpose. No benchmarking conclusions.

Let's formulate:
- Problem statement exact numerical edit + conservation.
- Three ingredients benchmark, evaluation protocol, metric.
- Benchmark creation 5 steps.
- difficulty composite.
- eval:
novelty discovery (GT + SAM, matching composite score, Hungarian, threshold, GT completion)
clean image, detectors, ambiguity resolution.
- remove mirror
- change position coupling
- scoring formula and factors.
- why multiplicative.
- design boundaries.
Need explain instance verdicts.

Use "rare ambiguous crop VLM is category verifier, not judge/counter". Mention dataset creation VLM only plausible capacity. Since methodology only okay.

Let's write concise.
</think>
# ABACUS: Verifying Numerical Image Edits Instead of Asking a Model to Judge Them

Image editors can now follow instructions such as “add three boats,” “remove two cars,” or “change four cows into sheep.” Yet producing the requested number of objects is much harder than making the result look convincing.

A scene may look perfectly edited while containing the wrong number of objects. The editor might also reach the requested count by replacing existing objects, altering the background, or inserting extra items. Conventional similarity metrics often miss these failures, while vision-language model judges can be unreliable when counting.

ABACUS takes a different approach: instead of asking a model whether the edit is good, it reconstructs what happened to each object instance. The resulting framework has three components:

1. A benchmark with verified object counts and feasible edit instructions.
2. A judge-free evaluation pipeline that identifies preserved, added, removed, and transformed objects.
3. A score that jointly measures count accuracy, scene consistency, and object conservation.

The central principle is simple:

> Numerical editing should be verified through evidence, not judged through opinion.

## Building a Benchmark with Trustworthy Counts

ABACUS starts with COCO images and COCONut panoptic annotations. Panoptic ground truth provides instance masks and an initial count for every “thing” category in each image.

Those annotations are useful but not assumed to be perfect. A multi-stage creation pipeline checks whether each proposed edit is feasible and establishes a reliable reference count.

### 1. Confirm the original count

For every image-category pair, ABACUS runs two independent detectors, RF-DETR and Co-DETR. A pair is retained only if both detectors find at least as many instances as the panoptic annotations report.

The category region is then removed using classical Navier–Stokes inpainting. Both detectors are run again, and the pair passes only if they now detect zero instances.

This audit establishes two useful facts: the original count is supported by independent detection evidence, and the category can be removed cleanly enough to create a meaningful editing task.

### 2. Check whether an edit is plausible

A vision-language model helps during dataset creation, but it does not establish ground truth or score edits.

For additions, the model checks whether the scene has a plausible location for another object. For example, adding a boat to a mountain landscape might be rejected, while adding a boat to a lake would be kept.

### 3. Estimate how many objects can be added

The same model estimates an upper bound on the number of additional objects that would look natural. It considers the scale of existing objects and the available scene capacity rather than choosing an arbitrary count.

This estimate matters because a request such as “add 15 people” should not be generated for a tiny, nearly full scene.

### 4. Generate the instruction

ABACUS supports three operations:

- **Add:** add \(K\) objects of a category.
- **Remove:** remove \(K\) objects of a category.
- **Change:** transform \(K\) source objects into a target category.

For removal and change, \(K\) is sampled from the known original count. For addition, it comes from the estimated scene capacity. Instructions intentionally stay simple so the task primarily probes counting rather than complex spatial reasoning or attribute binding.

### 5. Verify the sample

Two annotators inspect every sample, with a third person resolving disagreements. They verify that the edit is feasible and that its difficulty label is correct.

Difficulty is computed from three normalized scene properties:

- foreground coverage,
- the number of objects the scene can support,
- the share of foreground occupied by the target category.

Their sum is divided into easy, medium, and hard terciles. This makes “complex scene” a reproducible property rather than an informal judgment.

## Evaluating an Edit: From Pixels to Instance Verdicts

Given a source image, an edited image, and an instruction, ABACUS assigns each relevant instance one of four verdicts:

- **kept**
- **added**
- **removed**
- **transformed**

The add pipeline contains the core machinery. Removal reuses it in reverse, while changing an object combines both branches with an additional spatial check.

## 1. Discover Candidate Instances

ABACUS gathers object instances from two sources:

- the source image’s panoptic ground truth; and
- presence-gated concept segmentation of both source and edited images.

The segmentation stage is gated by a presence score, reducing the chance that a hallucinated region will be treated as an object. Segmenting the source image is essential because the original annotations may have missed objects that later appear to be newly added.

### Matching old objects to edited objects

Preserved objects may move, change shape, or be repainted by the editor. A simple pixel-overlap test therefore cannot reliably identify them.

ABACUS constructs a compatibility score between every source instance and every edited instance using several signals:

- mask intersection-over-union,
- containment, to handle objects that were split or merged,
- relative size,
- Hu-moment shape similarity,
- a distance gate that rejects geometrically implausible matches.

These values form a source-to-edit score matrix. The Hungarian algorithm then finds a globally optimal one-to-one assignment, preventing one source object from being counted as several edited objects.

A pair is accepted only if both its geometric compatibility and the appearance similarity of its overlapping pixels pass fixed thresholds. Matched instances are considered preserved. Unmatched edited candidates are potential additions.

### Repairing incomplete ground truth

An unmatched candidate is not automatically new. ABACUS cross-checks it against the source segmentation. If a confident counterpart exists in the source but was omitted from the panoptic annotations, the candidate is “rescued” and reclassified as an existing object.

Fragments belonging to one object are also merged. This step prevents a pre-existing object from being counted as a new addition merely because the annotation set was incomplete.

## 2. Build a Clean Image

Next, ABACUS removes all matched, preserved objects from the edited image using non-local patch-based inpainting. It then composites the genuine-new regions back onto that clean image.

The result should contain the new content without the clutter of pre-existing objects. This isolation makes detection more reliable, particularly when a new object overlaps an old one or is partially hidden behind it.

The use of classical inpainting matters: the fill is not supposed to invent new semantic content.

## 3. Confirm Candidates with Two Detectors

RF-DETR and Co-DETR independently examine each candidate region. Rather than requiring the detectors to produce exactly the same box, each detector only needs to provide a detection overlapping the segmented candidate. A candidate is confirmed when both agree.

This design tolerates small differences between detector boxes while still filtering single-detector false positives.

The detectors also provide a consensus fallback. If an object was missed by segmentation but is detected consistently by both models, it can still be recovered. Candidates that resolve to the same detection are merged into a single instance.

## 4. Resolve Rare Ambiguities

A small number of candidates remain ambiguous. For these only, the crop is super-resolved, enlarged, and sent to a constrained vision-language model that answers a single question:

> Is this object in the requested category?

The model is not asked to count objects, judge the edit, or decide whether the request was fulfilled. It only confirms the category of an isolated, visually unclear crop. The main counting decisions remain grounded in segmentation, matching, and detector evidence.

## Reusing the Pipeline for Removal

Removal uses the same pipeline with the interpretation of its outputs reversed.

For an instruction to remove \(K\) objects:

- unmatched source instances are the objects actually removed;
- matched source instances are objects that were supposed to disappear but remained;
- newly appearing instances are spurious additions.

The appearance check also helps distinguish genuine removal from fading or partial erasure. A faded object that remains visible still has a match and is not counted as successfully removed.

## Verifying Category Changes

Changing \(K\) objects from one category into another is treated as a coupled removal-and-addition operation.

ABACUS runs:

- the removal pipeline for the source category; and
- the addition pipeline for the target category.

It then matches the positions of removed source instances with the positions of added target instances. A transformation counts only when a source object disappears and its replacement appears in the same location.

This spatial coupling rejects a common shortcut: deleting the original objects somewhere and painting the target category elsewhere. A simple sum of removals and additions would accept that edit, but ABACUS does not.

## A Score That Rewards All Three Requirements

Each edit receives a score in \([0,1]\):

\[
\text{Score} = \text{CF} \times \text{SC} \times \text{OC}
\]

where:

- **CF** measures count fidelity,
- **SC** measures scene consistency,
- **OC** measures original-category conservation.

The multiplicative form is intentionally strict. A model cannot compensate for damaging the scene by producing the right count, nor achieve a high score by preserving the scene while ignoring the instruction.

### Count Fidelity

For an addition request of \(K\) objects, let \(d\) be the number of confirmed new instances:

\[
\text{CF} = \frac{2\min(d,K)}{d+K}
\]

This is the Dice coefficient of the two counts. It equals 1 when \(d=K\), and penalizes over- and under-counting symmetrically.

Removal uses the confirmed removal count. Category change uses the number of verified in-place transformations.

### Original-Category Conservation

For additions, ABACUS checks whether original objects of the same category were preserved:

\[
\text{OC} = 1 - \frac{N_{\text{rem}}}{N_{\text{GT}}}
\]

If existing objects are overwritten to make room for new ones, conservation falls even when the requested number of new objects is present.

For removals, conservation penalizes unwanted new objects. For changes, it penalizes both source objects deleted without a local replacement and target objects painted elsewhere. The value is clipped to \([0,1]\).

### Scene Consistency

To evaluate only the unedited background, ABACUS restores the original pixels over the edited-object masks. It then compares the original and reconstructed backgrounds using two complementary measures:

- **Structural consistency:** dense optical flow detects shifts and warping.
- **Appearance consistency:** multi-scale structural similarity measures changes in color, lighting, and texture.

These are combined with a harmonic mean, so a background cannot receive a high score by preserving color while changing geometry, or by retaining geometry while altering its texture.

## What the Design Enforces

ABACUS turns a loose editing instruction into a set of verifiable object-level questions:

- Did the model create exactly the requested number of objects?
- Did it preserve the original objects that should have remained?
- Did it avoid altering the rest of the scene?
- For a category change, did the transformation happen in place?

This approach does not measure artistic style or whether the most aesthetically suitable instances were selected. Its scope is deliberately narrower: exact numerical compliance and scene conservation.

It also reflects a broader methodological lesson. A vision-language model can be useful in a narrow, non-scoring role, but it should not be asked to arbitrate the very quantity it is known to handle poorly. For numerical image editing, the reliable path is to combine instance segmentation, geometric matching, detector agreement, and explicit conservation checks.