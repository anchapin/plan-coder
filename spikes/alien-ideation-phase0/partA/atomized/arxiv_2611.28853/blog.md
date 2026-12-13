<think>
We need craft blog ~2 pages methodology only exclude experiments/results/empirical evaluations. Need markdown. Need explain benchmark methodology intuitive. No results. Approximately maybe 1200-1600 words? 2 pages ~1000-1400. Focus how it works. Avoid mention model eval outcomes. Can mention dataset counts perhaps methodology. Explain lossy print, task levels, understanding binding, benchmark construction, deterministic scorer, fault injection perhaps that's evaluation methodology but okay? Requirement exclude experiments/results/empirical evaluations. Benchmark scoring methodology is core. Fault injection verification maybe methodology. Avoid performance claims and results tables. Need perhaps title and sections.

Need be faithful and not mention "best model" etc. Let's formulate around CivilCADBench as benchmark.

Need maybe state source DWG -> flatten -> DXF ground truth -> raster PDF input; mapping layers to nine. Understanding construction via binding points, options, tiers, probes, expert review. Agent workflow. Scoring details with F1, alignment, weights, design/shared metrics. Design task specifics.

Could include equations lightly but accessible. We need distinguish methodology from outcomes. Approximately 2 pages. Let's aim 1400 words.
</think>
# Beyond the Blueprint: How CivilCADBench Turns Engineering Drawings into an AI Benchmark

Civil engineering drawings are usually experienced as printed pages: plans, sections, reinforcement details, dimensions, tables, and annotations spread across dozens of sheets. But the printed page is only a projection of the editable CAD file behind it.

That distinction matters. A print can look correct while the underlying file is poorly organized—for example, reinforcement lines might be placed on the structure-outline layer. The page would still print correctly, but engineers would struggle to select, hide, or modify individual categories of information.

CivilCADBench is designed to test whether multimodal language models can work with engineering drawings at this file level. Rather than asking only whether a model can read a drawing, it tests three increasingly demanding capabilities:

1. **Understanding** what values on a page mean.
2. **Reconstructing** the editable file behind a printed drawing.
3. **Designing** a revised drawing under new parameters.

The central methodology is to begin with real engineering source files, create printed inputs from those files, and compare model-generated artifacts with the designers’ original CAD files.

## The core challenge: printing is a lossy operation

A drawing file can be represented as a collection of entities. Every entity has:

- Geometry, such as a line, arc, or hatch;
- A type, such as text, line, or dimension;
- A layer that gives it engineering meaning;
- For text and dimensions, an associated value.

A drawing set contains multiple pages, and those pages are coordinated. The same structural member may appear in a plan, a section, and a reinforcement schedule, with values that must remain consistent across all three.

The paper models the relationship between a file and its print as a many-to-one projection:

\[
\text{File} \rightarrow \text{Pixels}
\]

Plotting removes information. It may turn a dimension entity into visible lines and text, while discarding the entity’s original layer. The printed number also becomes detached from the design parameter that generated it.

CivilCADBench treats this information loss as the basis for its task ladder:

- Understanding recovers the meaning that remains visible.
- Reconstruction attempts to invert the plot and recover the hidden file structure.
- Design attempts to recover and apply the rules that connect parameters to drawing values.

## Building reconstruction inputs from real CAD files

The reconstruction and design tasks begin with designers’ original DWG files from real bridge and tunnel projects. The benchmark contains more than 250,000 CAD entities across 232 construction pages.

### From DWG to ground-truth DXF

Each paper-space layout is flattened into one A3 drawing page. During this process, blocks are bound, text encodings are normalized, and the title block is removed. The result is saved as DXF, an open text-based CAD format that software agents can read and write.

This DXF is the **ground truth**: the editable structure that the model is expected to reconstruct.

### From DXF to printed input

The same file is also plotted as a monochrome, office-style print and rasterized into a PDF at 200 dpi. The PDF contains no vector geometry or selectable text layer. In other words, the model sees exactly what a person would see on paper, rather than receiving hidden CAD metadata.

The print preserves some entity-level properties, such as line weight and line type, but not layer membership. This is intentional: inferring which engineering role each visible object plays is part of the reconstruction problem.

### Standardizing layer names

Engineering offices name layers according to their own conventions. To make outputs comparable, source layers are mapped through project-specific rules into nine functional categories:

1. Structure outline
2. Reinforcement
3. Hidden lines
4. Centre lines
5. Hatch
6. Dimensions
7. Text
8. Symbols
9. Tables

The agent receives the same nine layer names. It must infer whether a line represents an outline, reinforcing bar, hidden edge, or another object type from what the drawing depicts.

## The three reconstruction and design levels

### L1: Rebuild a single page

The model receives one monochrome PDF page and instructions defining the coordinate convention, available layers, and expected file format. It then works in a sandbox with Python and the `ezdxf` library, writes an `output.dxf` file, and can render a preview for inspection.

This task tests basic image-to-CAD conversion: recovering visible geometry, text, dimensions, and functional layers from a single rasterized drawing.

### L2: Rebuild an entire drawing set

L2 provides all pages from a project drawing set, typically five to fourteen pages. The model must return one DXF file per page.

The important addition is coordination. A dimension or member value repeated across several sheets must remain identical in the reconstructed files. A set is therefore not simply a collection of independent page reconstructions; it is a coordinated collection that must remain internally consistent.

### L3: Design a page under new parameters

L3 moves from copying a file to modifying its design logic. The model receives:

- A reference page as both raster and DXF;
- Raster versions of the other pages in the set;
- New design parameters.

For example, a task might require a slab to widen from 325 to 350 centimeters while other conditions remain unchanged.

The target page is withheld. The model must determine which values are affected by the parameter change—such as member counts, bar lengths, schedule entries, or totals—and recompute them correctly.

To keep the task well-defined, unreferenced blocks are removed from the reference DXF. The benchmark then compares the withheld page with its sibling to identify which values should change and which should remain fixed.

## Understanding as “binding”

The understanding track focuses on a concept the paper calls **binding**: connecting a printed value to the object or convention it describes.

A number on an engineering drawing is not useful in isolation. It might identify:

- The endpoint of a dimension line;
- An elevation datum;
- A section or view reference;
- A numbered schedule entry;
- The scope of a counting task;
- A matching element across multiple views.

The benchmark creates questions around these binding points. Each question has six options, with one to four correct answers, and is scored by exact match.

Every incorrect option corresponds to a specific, named misbinding. For example, a distractor might use the value from a similar-looking member, select the wrong view, or apply the wrong counting scope. This makes an incorrect answer diagnostic rather than arbitrary.

### Three levels of evidence search

Understanding tasks also vary in how much of the drawing set a model must navigate:

- **Single-Sheet:** Everything needed appears on one page.
- **Few-Sheet:** The relevant pages are supplied, along with visually similar decoy pages.
- **Full-Set:** The model must search an approximately 30-page unit to locate the evidence itself.

The last two tiers use an agentic interface with tools for viewing complete pages or zoomed regions and performing calculations. The separation between Few-Sheet and Full-Set is useful methodologically: it distinguishes understanding a supplied sheet from finding the right sheet in a larger project.

### Read probes and bind probes

Multi-sheet questions include short-answer probes:

- A **read probe** names an object and asks for a value.
- A **bind probe** identifies an object indirectly, using a property found on another sheet.

Together, these probes form a solution path for the main question. They allow the evaluation to distinguish between two failure modes: failing to read a required fact and failing to combine correctly read facts into an answer.

## Building and checking the questions

Question construction uses a multi-stage review process:

1. An LLM agent drafts an item from a binding point.
2. A compiler rejects items whose wording leaks a correct answer.
3. A separate LLM agent checks the item against the drawing.
4. Three civil engineering experts review every item.

The experts verify that the stem is unambiguous, that correct options follow from the drawing, that incorrect options are contradicted by it, and that no answer depends on undocumented assumptions. Disagreements are discussed and items are revised or removed.

Correct-answer letters are also balanced to avoid position bias.

## How reconstruction outputs are scored

The benchmark uses a deterministic file-to-file scorer rather than an LLM or human judge.

### Geometric comparison

Curves are sampled at 0.25 mm intervals. Output files are aligned with the ground truth by scale and translation, then compared as point sets. A geometric F1 score uses a 1 mm tolerance.

This approach allows similar entity types to be compared without requiring the model to reproduce the original file’s exact object representation.

### Layer-aware comparison

A second F1 score requires matched geometry to be assigned to the correct functional layer. This is what distinguishes a visually accurate redraw from a properly organized CAD file.

### Text and dimensions

Text and dimension labels are matched by:

- Spatial proximity within 6 mm;
- String similarity of at least 0.8;
- Identical numerical values.

A text entity may match a dimension label, and vice versa, because some source files represent dimensions as separate lines and text rather than as unified dimension objects.

### Combined page score

The final page score is a weighted mean:

| Component | Weight |
|---|---:|
| Geometry | 25% |
| Layer-aware geometry | 30% |
| Layer assignment | 10% |
| Text | 20% |
| Dimensions | 15% |

Layer-related components receive the largest combined weight because layers are what turn a rendered drawing into a useful editable file. If a component is absent from the ground truth, its weight is removed from the average.

Two additional measures handle the harder task levels:

- **Shared-value recall** for L2 checks whether values repeated across pages are also repeated consistently in the reconstruction.
- **Design recall** for L3 checks whether values affected by the new parameters are correctly updated.

## Making the scorer trustworthy

Before evaluation, the benchmark injects controlled faults into source files to confirm that the scorer responds appropriately. It tests missing lines, text, and dimensions; changed numerical digits; displaced entities; whole-page shifts; and layer-only errors.

Layer-only faults are particularly important because they leave the printed pixels unchanged. If the scorer failed to penalize such errors, it would effectively judge only the appearance of a drawing rather than its editable quality.

## Why this methodology matters

CivilCADBench treats engineering drawing work as a file-centered task. Its methodology recognizes that a successful CAD agent must do more than recognize lines or extract numbers.

It must:

- Bind printed values to the objects they describe;
- Recover geometry as editable entities;
- Infer semantic layers that printing removes;
- Maintain consistency across coordinated sheets;
- Recompute dependent values when design parameters change.

By pairing every printed input with its original CAD file, the benchmark also avoids manual annotation of ideal outputs. The designer’s source file serves directly as ground truth, creating a reproducible testbed for evaluating multimodal models on realistic civil-engineering drafting workflows.