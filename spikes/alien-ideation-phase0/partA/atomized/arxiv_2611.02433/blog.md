<think>We need produce blog ~2 pages, methodology only, exclude experiments/results/evaluations. Need infer from paper. No need mention empirical findings. Structure: problem, data generation, tasks/protocols, encoders, VLM prompts, complexity probe, LoRA maybe methodology, limitations. Approximately 2 pages maybe 1200-1600 words. Markdown. Ensure no results. Could state design rationale but avoid findings. The source has fictional future models/dates; just faithfully frame.

Need perhaps title. Around 1400 words. Focus how works. Exclude results means no numbers performance. Dataset sizes/methodology numbers are okay? "Experiments, results, empirical evaluations" excludes results but methodology includes dataset composition and splits. We can include 29,925, 10k gallery, etc. Avoid observations like performance. No claims outcome. Could say benchmark is designed to test. Need clarify 2D only, not reconstruct geometry.

Let's draft with headings. Technical blog accessible. Include equations perhaps. Explain cross-modal retrieval scoring.

Need only output post, no preamble perhaps. Use title and intro. Around 1500 words. No references maybe brief project links. Since no result. Include open drafting pipeline. Filtering criteria. Draw/render same native coordinates six views. Hidden line removal OpenCascade, DXF, raster. Metadata. Splits.

VFM descriptor process: 4 backbones perhaps name? Method names are okay but not evaluation. Each image descriptor, 12 per model, mean center per modality, normalize. Similarity. Unknown and known. Max/mean. Gallery 10k. Metrics perhaps methodology but exclude empirical evaluations. Can mention metrics R@k, MRR, median rank. Fine.

VLM tasks: verification, four-way retrieval, complexity probe. Exact prompt perhaps include abbreviated. Chain of thought control, unparseable excluded? Exclude results but methodology. LoRA rank etc maybe methodology. We can describe. The task says methodology only; don't include empirical findings. No conclusion that says results. Instead design takeaway.

Need be careful "the authors..." avoid findings. Let's formulate.</think>

# Blueprint2CAD: Teaching Models to Connect Engineering Drawings with 3D Parts

An engineering drawing and a rendered image of a mechanical part may look nothing alike. The drawing presents sparse lines, hidden edges, dimensions, and orthographic projections. The render presents shaded surfaces from an arbitrary viewpoint. Yet both are supposed to describe the same object.

Blueprint2CAD turns this correspondence problem into a benchmark. Rather than asking a model to reconstruct CAD geometry, it asks a more focused question:

> Given an engineering drawing and a rendered view of a part, do they depict the same mechanical object?

The benchmark covers both embedding-based retrieval and direct reasoning with vision-language models. Its central methodological idea is to construct drawing–render pairs with known camera alignment, making it possible to separate two problems: representing the geometry and determining how views correspond.

## 1. Why Drawing–Render Correspondence Is Difficult

Mechanical parts are often textureless, symmetric, and repetitive. Their identity may depend on small but important features such as holes, pockets, fillets, steps, and chamfers.

A drawing communicates these features indirectly:

- Visible edges appear as solid lines.
- Hidden edges may be dashed.
- Orthographic views compress 3D geometry into 2D projections.
- Dimensions and annotations add information that has no direct visual counterpart in a render.
- The drawing may show the front, top, or side of a part, while the render uses a different camera direction.

The central challenge is therefore not simply “understanding two images.” It is relating two different visual representations of the same 3D object across a change of viewpoint.

Blueprint2CAD deliberately remains a 2D benchmark. It does not attempt to recover a boundary representation or generate CAD code. Instead, it provides a controlled way to study whether visual models understand enough geometry to identify the part depicted by a drawing.

## 2. BlueCAD-30K: Generating Aligned Drawing–Render Pairs

The benchmark’s data layer, **BlueCAD-30K**, starts from 29,925 STEP models in the Zero-to-CAD collection. The source models remain the authoritative 3D geometry; BlueCAD-30K adds the images and metadata needed for drawing–render matching.

### Filtering the CAD models

Before rendering, the models pass through a boundary-representation parser. Models are removed if they have:

- Poor geometry scores or unusually high curved-surface ratios
- Degenerate aspect ratios
- Non-watertight geometry
- Fewer than five faces

The face threshold removes trivial single extrusions while retaining basic features such as stepped blocks, flanged plates, and parts with through-holes.

Each surviving model must be a single solid suitable for projection and rendering. The pipeline is also designed to run on other STEP collections, allowing the same process to be applied to real part libraries.

### Six canonical viewpoints

Every model is projected and rendered from six shared directions:

- Front
- Back
- Left
- Right
- Top
- Bottom

Crucially, the drawing and render use the same coordinate system and camera directions. This “view correspondence holds by construction” design means that a model identifier alone determines which drawing and render represent the same physical view.

The viewpoint labels are therefore reliable ground truth. They support two evaluation modes:

1. **View-agnostic:** the model must search across every possible view pairing.
2. **View-aligned:** the model receives the correct drawing–render viewpoint correspondence.

The second mode is diagnostic rather than directly deployable. It asks what an embedding can do once the camera relationship has been supplied.

### Producing the drawings

Orthographic projection is performed in the model’s native STEP coordinates. OpenCascade performs hidden-line removal, after which the resulting geometry is stored as layered DXF.

Each drawing is then rasterized to a 1024 × 1024 image on a white background. Layered DXF preserves more information than the raster alone, including distinctions between visible geometry, hidden lines, and other drafting elements.

Two drawing variants are generated:

- **Clean drawings:** projected geometry without annotations
- **Dimensioned drawings:** clean drawings with width and height dimensions added to each view

The dimensioned variant represents a controlled form of drawing clutter: annotation lines and measurement text have no geometric counterpart in the rendered image.

### Producing the renders

A shaded render is generated for each of the six viewpoints at the same 1024 × 1024 resolution, using a transparent background. Because the render and drawing originate from the same CAD model and camera rig, their silhouettes and visible structures are geometrically related.

The resulting dataset contains, for each model:

- Six shaded renders
- Six clean orthographic drawings
- Six dimensioned orthographic drawings
- B-rep-derived surface-type metadata

### Metadata and dataset splits

The pipeline extracts geometric signals from each boundary representation, including face counts, surface types, curved edges, freeform-face ratios, inner loops, and related shape properties.

Splits are made by **model identifier**, ensuring that variants of the same model never appear in different splits:

- 27,479 training models
- 1,446 validation models
- 1,000 test models

Negatives used for training are drawn only from the training split. The released gallery contains 10,000 models sampled from the dataset.

This organization prevents near-duplicate leakage while keeping the source geometry, generated images, view labels, metadata, and split assignments available for further research.

## 3. Evaluating Frozen Vision Foundation Models

The first benchmark paradigm uses frozen visual encoders as general-purpose feature extractors. The paper evaluates four models with different pretraining objectives:

- DINOv3
- SigLIP2
- RADIO
- TIPSv2

No task-specific training is performed. This reflects the practical use case in digitization and reconstruction systems, where an existing encoder may need to be reused without additional optimization.

### Embedding construction

Each backbone produces one global descriptor for every drawing and render. Since each model has six views in each modality, it receives twelve descriptors:

\[
\hat{d}_1,\ldots,\hat{d}_6,\qquad
\hat{r}_1,\ldots,\hat{r}_6
\]

where \(d\) denotes a drawing and \(r\) a render.

For each modality, descriptors are mean-centered over the gallery and normalized to unit length. This prevents overall scale or bias in one modality from dominating similarity calculations.

A drawing-to-render match is then evaluated against all models in the 10,000-part gallery. The protocol measures Recall at several ranks, mean reciprocal rank, and median rank.

### View-agnostic matching

When the camera direction is unknown, the system must compare a query against all \(V \times V\) view combinations, where \(V=6\).

Two aggregation strategies are defined:

- **Max:** use the highest similarity across all view pairs.
- **Mean:** average similarity across all view pairs, followed by renormalization.

These methods ask whether the embedding contains a sufficiently consistent description of the part that it remains recognizable even when the visual projection changes.

### View-aligned matching

When viewpoints are known, the system compares only corresponding projections:

\[
s_{\text{aligned}} = \operatorname{agg}_i \hat{d}_i^\top \hat{r}_i
\]

where the aggregation can be a mean or maximum over aligned views.

This setup removes view selection from the retrieval problem. It tests whether a drawing and its corresponding render occupy compatible regions in the same embedding space.

### Per-view analysis

The benchmark also supports adding views incrementally. This makes it possible to distinguish between two sources of information:

- Adding a genuinely different viewing axis
- Adding another view that largely duplicates an existing projection

The analysis therefore supports both individual-view scoring and multi-view fusion rather than treating all six images as an undifferentiated set.

### Silhouette baseline

A non-learned descriptor provides a useful reference point. It uses six filled 16 × 16 silhouette masks, together with aspect ratio, to represent the part.

This baseline is methodologically important because it captures the geometry visible from each camera without learning a visual representation. Comparing learned embeddings with silhouettes helps distinguish between information available from outlines alone and information contributed by pretrained visual features.

## 4. Directly Questioning Vision-Language Models

The second paradigm uses vision-language models without task-specific training. Each model receives two images: an engineering drawing and a shaded render.

### Task 1: Drawing–render verification

The model is asked whether the images depict the same part:

> The two images may show the part from different viewpoints. Do they depict the same part? Answer with exactly one word: Yes or No.

Positive pairs contain a drawing and a render of the same model, usually from different viewpoints. Negative pairs combine a drawing with a render from another model. Some negatives are sampled from the full evaluation set, while others come from the same broad surface-type class, creating both easy and structurally similar alternatives.

The task is evaluated separately for clean and dimensioned drawings.

A chain-of-thought control asks the model to discuss silhouette, proportions, holes, slots, steps, and how the drawing might appear from the render’s viewpoint before giving a final Yes or No answer. Only the final line is scored, and responses that cannot be parsed are counted separately.

### Task 2: Four-way drawing-to-render retrieval

Here, the drawing is paired with four candidate renders labeled A through D. One candidate is correct and the other three are sampled from the evaluation set.

The model must return exactly one letter:

> Which rendered model does the drawing represent? Answer with exactly one letter.

Unlike verification, this task makes the model compare candidates directly. It is therefore a small-gallery analogue of embedding-based retrieval, but the matching operation is performed through language generation rather than similarity search.

### Task 3: Unguided complexity probe

The final task presents all six orthographic views and asks the model to label the part “Simple” or “Complex”:

> Classify the model as Simple or Complex based on its geometry. Answer with exactly one word: Simple or Complex.

No formal criterion is supplied. This is intended as a diagnostic of whether a model’s internal notion of visual complexity aligns with the B-rep-derived distinction between:

- **Prismatic parts**, dominated by planar and cylindrical surfaces
- **Freeform parts**, dominated by B-spline surfaces

The 1,000-model evaluation set contains 500 models from each end of a geometry-complexity score. The score combines freeform-face ratio, face count, non-planar ratio, surface-type entropy, inner loops, curved-edge ratio, and sphericity.

## 5. LoRA Fine-Tuning Setup

The paper also includes a small in-domain adaptation experiment using Qwen3-VL 8B. A rank-16 LoRA adapter is applied to both the language model and vision encoder, producing a 52.5-million-parameter adapter.

The model is trained on 20,000 Task 1 verification pairs drawn from the training split. It then passes through the same evaluation harness as the zero-shot models.

Training pairs are balanced, but most negatives are “silhouette-mined”: a candidate render is treated as a negative when its outline appears similar to the drawing’s outline, even if the underlying models are different. The methodology therefore focuses adaptation on difficult shape-level distinctions rather than only on obviously unrelated parts.

## 6. What the Benchmark Makes Possible

Blueprint2CAD isolates the mechanics of drawing–render matching into three layers:

1. **Data generation:** the same CAD model supplies aligned orthographic drawings and shaded renders from six viewpoints.
2. **Embedding retrieval:** visual features are compared across modalities, with view correspondence either unknown or explicitly provided.
3. **Generative reasoning:** vision-language models answer binary verification, multiple-choice retrieval, and qualitative geometry questions directly.

Because the source geometry and camera labels are released, researchers can develop new methods without reproducing the image-generation process. Possible directions include cross-view alignment, geometry-preserving visual intermediates, CAD-aware encoders, stronger multi-view fusion, and methods that separate visual evidence from language-model response biases.

The benchmark’s most important methodological contribution is its controlled treatment of viewpoint. It does not hide cross-view correspondence inside a single visual embedding or a verbal explanation. Instead, it makes that correspondence measurable—and therefore something future systems can explicitly improve.

**Project:** [Blueprint2CAD on GitHub](https://github.com/alexvalgui/blueprint2cad)