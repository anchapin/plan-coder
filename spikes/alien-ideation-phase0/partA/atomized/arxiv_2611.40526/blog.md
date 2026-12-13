<think>
We need answer blog post markdown ~2 pages, methodology only, exclude experiments/results/evaluations. Need derive main methodology from paper. Need perhaps 1000-1400 words. Intuitive technical audience. Focus how works. Avoid mentioning empirical results or comparative evaluations. Can mention framework design and metrics definitions, but "Exclude experiments, results, empirical evaluations" Means methodology only, perhaps metrics methodology is allowed but likely explain scoring. "Agentic evaluation" core. Need no reported result claims. Could title. Need be faithful. We can cover motivation, pipeline, tasks, PySW, evaluator, six dimensions, propagation, revisions, metrics perhaps. Around 2 pages maybe 1200 words. We should not cite experiments. Markdown.

Need maybe explain native CAD importance, reconstruct programs, verification checks. Task types. Evaluation workflow. Acceptance checklist. Process rubric. Error propagation. Revision metrics. We can mention "No experiments". Ensure not accidentally results. Use title "Inside PySWBench..." and subtitle.

Need intuitive. Let's formulate with headings. Perhaps 1300-1500. User asked convert research paper. No need cite external.

Let's ensure "methodology only": Avoid saying "shows results", "outperformed". We can say framework designed to. Metrics included. No empirical eval section.

Let's draft ~1500 words maybe 2 pages. Need approachable analogies maybe blueprint inspector. We can state DeepSeek evaluator? Paper methodology says evaluation agent built on DeepSeek-V4.1-Flash. Mention as implementation detail, not evaluation results. Could mention agent-driven.

Need explain workflow figure:
1 native part extraction SLDPRT feature trees, dimensions, dependencies, drawings/edit views.
2 recovery agent reconstructs PySW program with docs
3 execute/rebuild, compare source checks.
Tasks text/drawing same parts; modification.
3 evaluator fixed checklist + evidence tools, records.
4 process six dims
5 propagation
6 revisions.

Metrics: ReqSat, process scores, propagation rate, revision metrics. But user says exclude metrics? Focus methodology, metrics are methodology. Include concise.

"native CAD benchmark" means SolidWorks via COM Python. PySW wraps API. Mention features like sketch, constraints, dimensions, feature tree, analytic geometry, views, logs.

"fixed checklist yet adapt verification to candidate implementation" important nuance. Checklist conditions same, objects/measurements selected candidate-specific.

"same requirements may be met through different construction." Good.

Process dimension details:
Intent, Plan, Contour, Param, Placement, Feature.
Each has applicable binary checks and all pass.
Propagation: direct evidence-supported links, grouping same cause/fix. Conditional rate.
Revision: at most 3 builds? That's task protocol, yes. Requirement satisfaction gain, correction, new error, mixed revision. Don't discuss findings.

Acceptance checklist examples maybe D profile hole etc, but not empirical results. Could illustrate methodology with a generic hole. Since paper has detailed side-key example. A short example is methodology. Keep accessible.

Potential issue "Approximately 2 pages" likely 1000 words. Let's target 1400. Let's count rough. We'll give around 1600? Desired 5. Two pages markdown roughly 1100-1500. Let's make 1350.

No paper results. Do not mention "150" perhaps that's benchmark scale, not results. Methodology can include corpus sizes but task says experiments excluded. Scale perhaps dataset construction. Could mention 150 common mechanical parts and 40 modification tasks—methodological dataset. Yet perhaps these are experiment setup. Better omit or include benchmark content? Focus methodology. Mention three task types without counts.

Let's produce polished.
</think>
# Inside PySWBench: How to Evaluate AI-Generated CAD Beyond Shape Similarity

A CAD model can look almost correct and still be functionally wrong. It may have the right overall silhouette while missing a required chamfer, using the wrong hole diameter, or placing a feature in the wrong location.

Traditional geometric similarity scores struggle to reveal these problems. PySWBench takes a different approach: it evaluates CAD generation inside the native SolidWorks environment, combining generated code, execution records, feature histories, precise measurements, and model views. The goal is not only to decide whether a part satisfies its requirements, but also to identify where the modeling process went wrong.

## The central idea: treat evaluation like engineering inspection

Imagine inspecting a physical part with a digital metrology system. You do not simply compare its silhouette with a reference image. Instead, you select the relevant faces and edges, measure them, inspect the blueprint, check assembly relationships, and record your reasoning.

PySWBench follows that inspection model:

1. Generate a complete CAD program from an instruction or drawing.
2. Execute it in SolidWorks.
3. Check the resulting native model against a fixed list of engineering requirements.
4. Examine the modeling process for upstream mistakes.
5. Trace how those mistakes propagate into later construction steps.

This makes the benchmark sensitive to both the **outcome**—the final geometry—and the **process** used to produce it.

## Building the benchmark from native CAD parts

PySWBench starts with native SolidWorks part files rather than exported meshes or STEP geometry. This matters because native files retain information that final boundary geometry often discards:

- Feature trees and feature dependencies
- Sketch entities and geometric constraints
- Driving and driven dimensions
- Feature parameters and end conditions
- Reference planes, axes, and coordinate systems
- Solids, bodies, faces, and edges
- Rebuild status and execution errors

The benchmark also preserves engineering drawings and edit-mode views of each part.

### Reconstructing executable modeling programs

For every reference part, a recovery agent reads its native construction records and uses PySW API documentation to reconstruct the part as a Python program.

The reconstructed program is then executed in SolidWorks. The rebuilt part is compared with its source through several checks, including:

- Whether SolidWorks rebuilds it successfully
- Whether the expected number of bodies is present
- Whether the bounding box, volume, and surface area agree
- Whether the topology is consistent
- Whether the recovered feature tree and construction records match the original

If these checks disagree, the recovery process revises the program and rebuilds it. The result is not just a collection of CAD files, but a package containing executable programs, native models, drawings, views, and inspection records.

## Three types of CAD tasks

PySWBench organizes CAD generation around three practical workflows.

### Text-to-CAD

The model receives a written specification, PySW API documentation, and must produce a complete program that constructs the part.

### Drawing-to-CAD

The model receives an engineering drawing instead of text. It must recover the part’s structure, dimensions, and relationships from annotated views.

### Within-family modification

The model receives an existing program, views of the part, and an edit instruction. It must return a complete revised program that implements the requested change while preserving everything else.

The modification setup is important because a CAD system must do more than create geometry. It must preserve valid relationships and features when making a localized change.

## PySW: the bridge between agents and SolidWorks

PySW is a Python interface to SolidWorks through its COM API. It exposes both modeling operations and inspection tools.

Modeling tools cover:

- 2D and 3D sketches
- Geometric constraints and dimensions
- Reference geometry
- Extrusions, revolutions, sweeps, lofts, and cuts
- Fillets, chamfers, shells, and other shape modifications
- Patterns, mirrors, booleans, and multi-body operations

Inspection tools expose the information an evaluator needs:

- Feature trees, definitions, and dependencies
- Sketch entities, relations, and dimensions
- Rebuild errors and body faults
- Bounds, volume, surface area, topology, and body counts
- Analytic face and edge geometry
- Distances, diameters, angles, and counts
- Model views, sections, highlights, and edit-state screenshots

This combination is central to the methodology. The generated source code says what the model intended to do, while the native model shows what SolidWorks actually produced.

## Requirement checking with a fixed acceptance checklist

Each task has an explicit acceptance checklist. Conditions are grouped by part region or feature and cover categories such as:

- Overall structure
- Feature and body counts
- Dimensions and tolerances
- Spatial relationships
- Orientations and symmetry
- Connectivity and feature placement
- Requested modifications and properties that must be preserved

The checklist remains fixed across candidates and revisions for the same task and input modality. This keeps acceptance criteria consistent.

However, the actual verification procedure is not completely fixed. Because two parts may satisfy the same requirement through different constructions, the evaluation agent selects candidate-specific objects and measurements.

For example, a requirement such as “a centered, through hole of diameter 5.556 mm” can be checked by locating the relevant cylindrical faces, reading their radii, determining whether they pass through the solid, and inspecting the feature tree to understand how the hole was created.

The agent has access to:

- The generated PySW program
- Execution and rebuild logs
- The native feature tree
- Sketch and constraint records
- Analytic geometry and measurements
- Rendered model and edit-mode views

Each judgment records:

- The objects that were inspected
- The pass-or-fail verdict
- The reason for the verdict
- The evidence supporting it

A scoring script then validates the structure and consistency of these records before calculating aggregate scores.

## How requirement satisfaction is calculated

Requirement satisfaction is based on the proportion of checklist conditions that pass. If a task contains \(K\) conditions and \(c_j\) records the verdict for condition \(j\), the score is:

\[
\text{ReqSat} = \frac{1}{K}\sum_{j=1}^{K} c_j
\]

Each condition is binary: satisfied or violated.

A task that produces no valid CAD output receives no requirement credit. For modification tasks, both the requested edit and the properties designated for preservation enter the same checklist.

This approach differs from relying only on geometric similarity. Two models can receive the same similarity score while one satisfies every engineering condition and the other merely produces a visually plausible shape.

## Diagnosing the modeling process

Requirement verification answers “Does the part work?” PySWBench also asks “How did it fail?” Its process analysis uses six dimensions.

### 1. Intent coverage

Intent coverage checks whether the model’s reasoning and actions account for all requirements in the task. This is an interpretation-level check: if a dimension is missing from the specification, the failure begins before any CAD operation is executed.

### 2. Modeling plan

The plan must provide a construction approach capable of producing the target. A plan can be invalid even before precise values are considered. For example, revolving a full axisymmetric profile may be a poor choice for a non-axisymmetric feature.

### 3. Sketch contour

Contour evaluation checks whether the sketch geometry can create the required shape under the selected operations and placement. Equivalent profiles are accepted; the evaluation focuses on functional suitability rather than a single prescribed sketch.

### 4. Sketch parameters

Parameter evaluation examines:

- Dimensions and units
- Geometric constraints
- Whether values meet requirements
- Whether dimensions and constraints are attached to the correct sketch entities

This dimension catches cases where the code contains the right number but applies it to the wrong geometry.

### 5. Spatial placement

Placement checks the reference planes, axes, positions, orientations, and sides used by sketches and features. It addresses the difference between constructing the right geometry and putting it in the right location.

### 6. Feature construction

Feature construction evaluates the 3D operations themselves, including:

- Operation type
- Parameters
- End conditions
- Target objects
- Boolean and body-combination behavior

Each dimension contains a set of applicable binary checks. A dimension passes only when all applicable checks pass, allowing failures to be localized instead of collapsed into a single generic error category.

## Tracing error propagation

The process framework records direct links between failed dimensions. These links are evidence-based rather than inferred solely from the final shape.

Possible chains include:

- Intent → Parameter
- Intent → Contour
- Plan → Contour
- Plan → Feature
- Contour → Feature
- Parameter → Feature

For example, if a drawing specifies a hexagonal socket but the model plans to produce it with a full revolution, the plan constrains the sketch to an axisymmetric profile. That profile yields a circular wall, which then causes the intended socket feature to be wrong. The resulting chain is:

**Plan → Contour → Feature**

The conditional propagation rate for a source dimension \(k\) and downstream dimension \(l\) is the proportion of outputs that fail \(k\) and contain a direct \(k \rightarrow l\) link:

\[
P_{k\rightarrow l}
=
\frac{|\text{outputs with a direct }k\rightarrow l\text{ link}|}
{|\text{outputs that fail }k|}
\]

An output contributes at most once to each direct link.

The evaluator also groups errors that share a cause or can be resolved by the same correction. This avoids treating every downstream symptom as an independent mistake.

## Evaluating revisions as controlled feedback loops

In agent settings, a generated program can be rebuilt and revised using tool feedback. PySWBench tracks changes across consecutive builds rather than comparing only the first and last versions.

Its revision methodology includes:

- **Requirement satisfaction gain:** change in overall satisfaction
- **Error correction rate:** the fraction of previously unmet conditions that become satisfied
- **New error rate:** the fraction of previously satisfied conditions that become unmet
- **Mixed revision rate:** the fraction of build pairs containing both a correction and a new error

The same transition logic can be applied separately to each process dimension. Only adjacent builds that both produce CAD geometry and receive process verdicts are paired.

This distinction matters because a revision can improve the final model while simultaneously damaging something that previously worked.

## The methodological takeaway

PySWBench treats AI-assisted CAD as more than code generation. It treats it as an auditable engineering workflow.

Its methodology combines four ideas:

1. **Native inspection:** retain feature histories, constraints, dimensions, and geometry.
2. **Explicit acceptance criteria:** evaluate individual engineering conditions, not just overall shape.
3. **Process diagnosis:** separate interpretation, planning, sketching, parameterization, placement, and feature construction.
4. **Evidence-backed propagation:** connect upstream decisions to downstream defects and revision effects.

The result is an evaluation framework that can answer both whether an AI-generated part meets its specification and which modeling decision should be changed next.