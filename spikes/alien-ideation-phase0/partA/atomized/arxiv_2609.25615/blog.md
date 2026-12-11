<think>
We need produce blog ~2 pages, methodology only, no experiments/results/empirical evaluations. Need derive coherent details. Markdown headings. Need not mention quantitative outcomes. We can discuss architecture. Around 1200-1600 words maybe 2 pages. Need accessible technical blog. Avoid evaluation sections and corpus results. Mention method stages, gate thresholds perhaps useful. Exclude results/evaluations. Could mention output package and Rhino interface. Need be careful not overstate exact equations maybe explain.

Let's draft with title, intro, pipeline overview, stages, gates table, geometry, failure handling/reproducibility, why design matters. No results. Approximately 1400 words.
</think>
# SALI-FP: Turning Floor Plans into Reviewable Geometry

Architectural floor plans are deceptively difficult for automated conversion. A drawing is not simply a collection of walls and rooms: labels, doors, windows, furniture, dimensions, oblique boundaries, and annotations all overlap in the same raster image. Extracting a colored segmentation map is only the first step. To support CAD or BIM preparation, the system must also produce editable objects, reliable coordinates, spatial relationships, and a way to recover when interpretation goes wrong.

**SALI-FP** addresses this problem with an *evidence-gated multimodal pipeline*. Its central idea is simple:

> Let a multimodal model propose semantic changes, but allow deterministic rules to decide whether those changes are supported by the source image.

This separates fluent visual interpretation from the authority to alter a drawing. The result is a reviewable chain from raster floor plan to semantic map, polygon geometry, and downstream modeling data.

## The overall pipeline

Given an input raster \(I\), a fixed semantic class set \(C\), and a configuration \(\Theta\), SALI-FP produces:

- \(S\): an integer-label semantic map;
- \(O\): typed semantic objects and masks;
- \(V\): vector geometry;
- \(G\): retained spatial-relation records;
- \(H\): an execution history;
- \(z\): status flags and failure information.

The workflow has four major parts:

1. **Global semantic parsing** creates an initial candidate.
2. **Multimodal auditing and gated repair** inspect that candidate against the source.
3. **Representation generation** converts colors into objects and polygons.
4. **Source alignment and geometric protection** produce an auditable geometry handoff.

At every stage, the system preserves the last valid state rather than silently continuing with corrupted output.

## 1. Build a global semantic candidate

The first stage sends the complete floor plan to an image-generation model together with a global prompt and the fixed class palette. The palette contains five component types—walls, doors, windows, stairs, and elevators—along with nine named spatial types and a fallback room class.

The generated image, called \(S_0\), preserves the overall drawing context while assigning each relevant region a semantic color. This global pass is intended to establish the plan’s coarse organization before any fine-grained correction.

The result is not yet treated as authoritative. It is an initial candidate that can be audited and selectively revised.

## 2. Audit the candidate against the source

SALI-FP then gives a multimodal audit model two images:

- the original source raster \(I\);
- the current semantic candidate \(S_0\).

Coordinate grids are added to both images so that the model can refer to a specific region rather than commenting on the drawing globally. The audit returns structured proposals. Each proposal contains:

- a bounding box or polygon;
- the current and expected semantic classes;
- source evidence supporting the change;
- a description of the suspected error;
- a proposed repair rationale;
- a confidence score.

This proposal format turns visual reasoning into a reviewable action. Instead of asking the model to output a completely new drawing, SALI-FP asks it to identify and justify a localized edit.

If the audit call fails, the proposal set is treated as empty. The initial candidate remains in use, and the failure is recorded rather than converted into an implicit approval.

## 3. Gate every proposed change

The gate is the defining mechanism in SALI-FP. It applies deterministic tests to each proposal before any repair image is generated.

The checks operate on several forms of evidence:

- **Spatial support:** the proposed region must exist and contain enough pixels of the target class.
- **Class support:** the current image should not already contain the proposed target class in the affected area.
- **Semantic support:** the region should not overlap a different named room.
- **Source-ink support:** structural elements such as doors require corresponding evidence in the original drawing.
- **Confidence:** uncertain suggestions are rejected.
- **Change limits:** a proposed repair or cleanup cannot alter an excessive portion of the image.

The frozen implementation uses rules such as:

| Evidence | Gate behavior |
|---|---|
| Proposal confidence | Reject below `0.80` |
| Target-class area | Require at least `16` target pixels |
| Existing target coverage | Reject at `70%`; construction targets use `15%` |
| Other named-room coverage | Reject at `30%` |
| Blank or fallback support | Require at least `35%` support |
| Source intensity | Require dark source ink for non-door construction |
| Repair image change | Limit to `55%` of the image |
| Cleanup image change | Limit to `35%` |
| Non-white foreground change | Limit to `0.15` |

These are not simply confidence thresholds. Together, they encode the idea that a semantic edit must have **spatial, semantic, and visual justification**.

Accepted proposals become \(A^*\). Rejected proposals disappear from the repair request but remain part of the execution history.

## 4. Redraw locally, then protect the original candidate

If at least one proposal survives the gate, SALI-FP makes one source-conditioned repair call. The image model receives:

- the original floor plan \(I\);
- a repair prompt assembled from the accepted proposals;
- \(S_0\) as the protected comparison state.

The repaired image is not accepted automatically. A second guard compares it with \(S_0\), checking the permitted extent of visual change.

If the comparison passes, the repaired image becomes \(S_1\). Otherwise, the pipeline retains \(S_0\) and records a protected fallback. In other words, the initial semantic interpretation is always a valid recovery point.

This design prevents a common failure mode in generative editing: a locally plausible correction causing broad, uncontrolled changes elsewhere in the drawing.

## 5. Clean the selected image and convert colors to labels

The selected image is sent through a cleanup stage intended to remove artifacts introduced by generation or editing. Cleanup is also protected by image-change limits.

If the remote cleanup call fails or violates those limits, SALI-FP uses `LocalClean`, a deterministic local fallback. It assigns palette colors using a fixed, ordered procedure:

1. Match current and legacy palette colors within a per-channel tolerance.
2. Match colors created by mixtures with white.
3. Apply ordered hue rules to remaining chromatic pixels.
4. Assign all unresolved pixels to background.

The ordered matching is important because generated and edited images can contain anti-aliased edges and tinted colors that do not exactly match the original palette. Converting the image to integer labels before extracting geometry makes downstream processing independent of these RGB variations.

## 6. Extract objects, polygons, and relations

The integer semantic map is then converted into three related layers.

### Semantic objects

Connected regions are extracted as typed objects with class labels and masks. This layer answers questions such as “which pixels belong to the bedroom or corridor?” while remaining linked to the source image.

### Vector geometry

Object masks are converted into polygons, including holes where an object contains enclosed non-object regions. The system distinguishes between:

- **native sparse geometry**, which preserves simplified exterior and hole rings for editable output;
- **auxiliary rendering groups**, which use class-specific smoothing and expansion to improve raster replay.

Keeping these layers separate prevents a visually convenient rendering operation from silently redefining the underlying editable geometry.

### Relation records

The semantic and geometric layers also generate relation records linking identified objects. These are retained as structured metadata rather than silently recomputed after geometry repair. This distinction matters because correcting a polygon can improve its shape without proving that its spatial topology is correct.

## 7. Align geometry to the source drawing

Generated images may introduce small spatial shifts, even when their semantic content is plausible. SALI-FP therefore estimates a source-only alignment using enhanced correlation coefficient registration.

The estimated affine transformation must satisfy several guards:

- it must improve overlap with the source drawing’s line evidence;
- it must retain at least `98%` of predicted foreground;
- scale, rotation, anisotropy, and corner displacement must remain within fixed limits;
- the transformation must remain numerically stable.

The accepted transform is applied consistently to the semantic map, object masks, and vector coordinates. Labels are resampled with nearest-neighbor interpolation so that alignment does not reassign semantic classes.

If registration fails or violates a guard, the identity transform is retained. This is preferable to replacing an uncertain transformation with a plausible but unsupported one.

## 8. Repair invalid geometry cautiously

Some extracted polygons may be malformed or collapsed. SALI-FP can attempt a separate linework-based repair, but acceptance is tightly bounded.

A repaired object must:

- contain valid geometry with positive polygon area;
- differ from the original raster representation by no more than `2%` of the combined before-and-after area;
- preserve the original object identifier.

Accepted repairs, rejected repairs, malformed inputs, and collapsed objects all receive explicit statuses. Nothing is silently deleted. Importantly, relation records are not recomputed after these repairs: a geometrically improved polygon is not assumed to have a corrected semantic relationship.

## Failure handling and recoverable execution

All model calls use a bounded `SafeCall` wrapper. Requests have limited retries, and failures can trigger a stage-level re-request or a complete end-to-end retry. Recovery reuses intact stages instead of restarting blindly.

The execution history records:

- response identifiers;
- attempts and exceptions;
- prompt hashes;
- retained candidate states;
- accepted, rejected, and protected actions;
- failure reasons and fallback paths.

The resume path checks whether a cached result exists, whether it completed successfully, whether its output has the expected size, and whether its generation prompt matches the current request. For evidence-sensitive evaluations, input and code hashes are frozen as well.

This makes the pipeline not just automated, but **auditable**: a reviewer can determine which image was used, which edit was proposed, why it was accepted or rejected, and which state survived a failure.

## The engineering handoff

SALI-FP ultimately exports a connected package rather than a single image:

```text
semantic labels
typed objects and masks
native polygon geometry
retained relation records
execution history
status and failure flags
```

The labeled footprints and openings can be passed to tools such as Rhino for wall, slab, and opening operations. Project-specific information—source coordinates, scale, height, and extrusion rules—then completes the BIM construction workflow.

The key contribution is therefore not simply that a multimodal model can read a floor plan. SALI-FP creates a controlled bridge between **interpretation** and **editing**. Semantic understanding proposes; evidence gates authorize; protected states preserve recoverability; deterministic geometry tools produce the final handoff. For archival digitization and early design-model preparation, that division of responsibility is what turns an AI-generated image into reviewable engineering material.