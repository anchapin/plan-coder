<think>
We need craft ~2 pages markdown methodology only, exclude experiments/results/eval. Need based paper. Need perhaps title, intro, core idea, pipeline, recipes, shared state, validation, task packaging, maybe evaluator methodology? User says focus methodology only (how it works), exclude experiments results empirical evaluations. The paper includes benchmark construction/evaluation methodology; "exclude experiments, results, empirical evaluations" likely can explain deterministic evaluation methodology, since paper title and method? But task says main ideas, methodology only. We should cover synthesis and verification methodology, perhaps concise evaluator. Avoid benchmark counts/results, model comparisons, expert review (empirical eval), complexity metrics/results, timing/cost. Technical blog audience.

Need intuitive. Approximately 2 pages maybe 1200-1600 words. Include equations perhaps but methodology focus. Need ensure no claims results. We can say framework can. Discuss traceability and hidden/public contract. Explain annotation masking, assembly.

Let's formulate clear headings.

Potential issue paper futuristic nonsense but just transform.

Need maybe mention "ground truth not separately authored". Explain compile recipe/seed.

Structure:
- title
- thesis
- mental model: compiler
- constrained design space
- execution/shared state
- three derivation pipelines
- validation as gate/local regeneration
- task packaging
- deterministic evaluator perhaps section
- why methodology matters summary

Methodology only; evaluator details may be considered evaluation not experiment. Requirements explicitly exclude empirical evaluations, not methodology. Include deterministic scoring because title includes deterministic evaluation and "how it works". But "Focus: Methodology only" likely yes. Keep concise and no experiment numbers.

Use formulas where useful, technical audience. Could describe reconstruction weights, annotation exact fields, assembly axes. However length. Approximately 2 pages. Include deterministic scoring because title includes deterministic evaluation and "how it works". But "Focus: Methodology only" likely yes. Keep concise and no experiment numbers.

Use formulas where useful, technical audience. Could describe reconstruction weights, annotation exact fields, assembly axes. However length. Let's target 1500 words.
</think>
# CAD-from-Code: Building CAD Tasks from Executable Recipes

Creating scalable CAD training and evaluation data is difficult because useful tasks contain several tightly connected artifacts:

- Exact 3D geometry in boundary-representation, or B-Rep, form
- Engineering drawings with dimensions and callouts
- Structured annotation records
- Assembly components, poses, mates, and physical relationships

Traditionally, these artifacts are produced separately. A designer might create the model, an illustrator might prepare the drawing, and another person might annotate or assemble it. That process is expensive and makes it difficult to guarantee that every artifact describes exactly the same design.

**CAD-from-Code** takes a different approach. It treats each task as the output of a small program. A constrained design recipe, a set of resolved parameters, and a random seed act as the program’s source code. Executing that program produces a shared design state from which the geometry, drawings, annotations, assembly relationships, and evaluation assets are all derived.

In other words, CAD-from-Code is less like a dataset scraper and more like a **domain-specific compiler**.

## 1. A recipe is the source of truth

At the center of every generated case is an executable recipe. The recipe selects a task family and declares the parameters that may vary.

For a mechanical part, it might specify:

- One or more constituent solids
- Additive and subtractive features
- Hole counts, positions, and diameters
- Chamfer and fillet dimensions
- The dimensions and placement of each component

For an assembly, the recipe instead defines:

- A component inventory
- Connector types and dimensions
- Shared shaft-bore or hole-pattern parameters
- A graph of possible relationships between components
- Layout parameters such as frame width, height, or number of levels

The parameters are not sampled independently. They are linked by geometric and engineering constraints.

For example, when several solids are combined into one part, the generator must ensure that they overlap enough to form one connected body while leaving enough of each constituent visible to make the design meaningful. Holes and cuts must also respect minimum wall thickness and clearance requirements. In assemblies, connector dimensions determine which components can be connected, while shared fit parameters must be propagated across the entire assembly.

This turns the generator’s search space into a set of **feasible design relationships**, rather than a collection of potentially disconnected or physically meaningless shapes.

Each accepted instance retains:

- The original recipe
- The resolved parameter values
- The random seed
- The generator version

Together, these provide provenance and allow the same instance to be replayed deterministically.

## 2. Execute the recipe into one shared design state

Running a recipe does more than create a mesh or a STEP file. It produces exact B-Rep geometry alongside semantic records describing how that geometry was constructed.

For a single part, these records may include:

- Feature operations
- Dimensions
- Feature locations
- Keep-in regions where material is required
- Keep-out regions where clearance is required

For an assembly, the state includes:

- Part identities in local coordinates
- Connector frames
- A mate graph
- Solved instance poses
- Contacts and interferences
- Remaining degrees of freedom

Assembly poses are propagated deterministically from a grounded component through the mate graph. The generator then checks whether alternative paths through that graph imply the same pose. This provides a consistency check on the assembly solution rather than simply trusting the first placement produced.

The important design choice is that **all public inputs and hidden references originate from this one state**. A drawing is not made independently and then paired with an unrelated model. Instead, the drawing is projected from the same B-Rep that serves as the reference answer.

## 3. Derive task-specific artifacts

Different tasks expose different views of the shared state.

### Drawing-to-STEP reconstruction

For reconstruction tasks, the system generates the complete part and derives:

- A dimensioned engineering drawing
- A reference STEP/B-Rep model
- Topological metadata
- Local keep-in and keep-out interface regions

The drawing provides observations of the target without exposing its answer geometry. The submitted model can therefore be compared against exact structural and spatial information rather than judged from an image alone.

The view-selection system prioritizes overall dimensions and important features, then distributes crowded annotations across drawing sheets. Coverage checks ensure that relevant callouts are not lost during layout.

### Annotation recovery

Annotation tasks begin with a fully annotated drawing. Numeric fields are then selectively masked while nonnumeric information—such as leaders, arrows, symbols, and some optional hint fields—remains visible.

The public input is typically a rasterized version of the masked drawing, while the private answer stores each callout’s:

- Drawing page
- Location
- Annotation kind
- Text
- Ordered numerical fields

The difficulty can be varied without changing the underlying answer. A harder version may expose only the masked image, while easier versions add slot locations or annotation kinds.

This design also supports local verification regions: keep-in-region jigs can be clipped to material that should be present, while keep-out-region jigs represent intended clearance.

### Assembly reconstruction

For assemblies, the generator creates parts in local coordinates, defines connector frames, constructs a mate graph, and solves globally consistent poses.

It then derives:

- Public, unplaced component files
- Assembly drawings
- A bill of materials
- Hidden mate and contact relationships
- A solved assembly STEP file
- Kinematic information such as degrees of freedom

The public bundle tells the solver which components exist and how they are intended to connect. The private bundle retains the final positions and relationships needed for verification.

## 4. Validate construction, then validate derived artifacts

CAD-from-Code uses stage-wise validation rather than a single final check.

### Geometry validation

For parts, geometry checks verify:

- Successful Boolean operations
- The intended number of solids
- B-Rep validity
- Material and clearance conditions
- Connectivity and feature-level constraints

For assemblies, the checks additionally cover:

- Connector compatibility
- Pose consistency through the mate graph
- Interference between components
- Required contacts
- Kinematic constraints

### Artifact validation

Once the geometry has been constructed, the derived outputs are checked against it.

Drawing and annotation checks verify that:

- Required sheets and files exist
- Callouts have valid locations and values
- Annotations are legible and sufficiently distributed
- Exported drawings correspond to the source geometry
- Annotation coverage is complete

These checks prevent a technically valid model from being packaged with a missing dimension, an illegible drawing, or a stale export.

### Local regeneration

When validation fails, the system does not necessarily discard the entire candidate. Instead, it provides feedback that can guide local regeneration of a feature, placement, or drawing artifact.

For example, an invalid hole may be regenerated with a corrected position, while an overcrowded drawing sheet may be relaid out. Changes are propagated to dependent artifacts so that the geometry, reference, and task input remain synchronized.

This feedback loop is a core part of the methodology: constraints guide generation, validation guides repair, and regeneration preserves shared-state consistency.

## 5. Package public and private artifacts

Before release, the generator enforces a strict artifact contract.

For a reconstruction task, the public bundle contains the engineering drawing and instructions. The private bundle contains the reference STEP/B-Rep, topology information, and interface regions.

For annotation recovery, the public bundle contains the model, masked drawing, and any permitted hints. The private bundle contains the complete annotation records and fully annotated drawing.

For assembly reconstruction, the public bundle contains the assembly drawing, bill of materials, instructions, and unplaced local-coordinate parts. The private bundle contains final poses, mates, contacts, degrees of freedom, and the assembled STEP file.

The reference submission is also checked before release. In effect, the hidden answer must pass the same packaging and scorer path expected from a solver’s output. This catches mismatches such as missing files, inconsistent exports, or task contracts that cannot be evaluated.

## 6. Deterministic verification instead of learned judging

The evaluation methodology is designed around geometry kernels and structured ground truth rather than an LLM or vision-language judge.

### Reconstruction

A submitted solid is first checked for validity. The candidate and reference are then aligned with one rigid transformation, without scaling or reflection, so absolute dimensions remain observable.

The reconstruction score combines three axes:

\[
S_{\mathrm{D2S}}
=
v_{\mathrm{D2S}}
\left(
0.4S_{\mathrm{shape}}
+
0.4S_{\mathrm{int}}
+
0.2S_{\mathrm{topo}}
\right)
\]

- **Shape agreement** combines bidirectional surface matching with volume intersection-over-union.
- **Interface agreement** checks keep-in and keep-out regions for material or clearance.
- **Topology agreement** compares connected components, handles or cycles, and enclosed voids.

This lets the evaluator distinguish a globally similar shape with a missing local feature from one that is correct in both global and local terms.

### Annotation recovery

Predicted callouts are matched one-to-one against hidden references by page and location. Optional slot identifiers can resolve the location directly.

Credit depends on recovering the correct numerical content under role-specific rules, such as:

- A tolerance of `0.01 mm` for lengths
- A tolerance of `0.1°` for angles
- Exact matching for integer counts

The denominator includes both required reference fields and additional predicted fields, preventing selective answers from improving the score.

### Assembly reconstruction

Assembly submissions contain both structured JSON and STEP geometry. These are evaluated independently across:

- Component inventory
- Instance placement
- Mate endpoints, types, connector frames, and parameters
- Interference and contact relationships
- Residual degrees of freedom

The STEP submission is decomposed into solids and compared with the hidden assembly independently of the declared JSON. This provides partial credit when one evidence source is valid and the other is not.

## The core idea

The main methodological contribution is not a new CAD modeling operation. It is the use of a **single executable source of truth** for entire engineering tasks.

A recipe defines the feasible design space. Execution creates an exact geometric and semantic state. Task-specific derivations expose observations without revealing answers. Validation gates check both construction and cross-artifact consistency. Packaging then separates public inputs from traceable hidden references.

Because every artifact is generated or checked programmatically, CAD tasks can be replayed, audited, and evaluated deterministically—without relying on subjective learned judges or manually authoring a separate answer for every case.