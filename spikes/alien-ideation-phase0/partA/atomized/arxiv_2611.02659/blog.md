<think>
We need produce blog post ~2 pages methodology only, no results/evals. Need markdown headings. Need carefully cover tasks, environment, scoring formulas, outputs, isolation, workflows, limitations methodology. Avoid leaderboard/results. Approximately maybe 1400-1800 words? Two pages typically 1000-1400. Desired oververbosity 5. We can explain intuitively. Need not mention empirical outcomes. Ensure methodology focus and no experimental results. Could mention benchmark composition as methodology, not results. "100 tasks comprising..." allowed. Exclude results/evaluations. Could title. Need perhaps say this is benchmark methodology.

We should avoid discussion of observed performance. Include equations accessible. The paper formula geometric p formatting error due paper extraction, interpret p= weighted sum. q surface .05, qvol .175, qarea .175, qmom .10, qICP .50. Need state.

Spec score formula likely n >0, max(0,1-f/min(n,10)). If f >= min n 10 zero. For n<10, each failure costs 1/n, not 0.1! Let's parse Eq 3: max(0, 1− f / min(n,10)). For n >= 10 denominator 10, each cost 0.1. For n<10 denominator n, each 1/n. Correct.

Combined harmonic H. If either zero then 0, otherwise harmonic mean. Create-edit nested H. Overall cohort means weighted. Mention exceptions zero. Structural gates.

Native feature history requirement. Different alternative construction allowed but scoring may penalize face decomposition due ICP. Good nuanced methodology.

No experiments/results. Dataset creation perhaps tasks authored by CAD engineers and params. Reference models as comparison. Feature stats are perhaps dataset stats, not experimental results, but user wants approximately 2 pages. Could omit stats to focus methodology.

Need title, intro, headings. Maybe 1300 words.

Let's formulate.
</think>
# How Parametric CAD Bench v3 Evaluates AI-CAD Authoring

Generating CAD code that runs is only the first hurdle. A useful engineering model must also contain the requested dimensions, produce the intended solid, and preserve the editable feature structure expected from native parametric CAD.

Parametric CAD Bench v3 applies this broader standard to three workflows:

- **Text-to-CAD creation:** build a part from a written description and parameter list.
- **Text-to-CAD create-and-edit:** build a base model, then construct a revised model following an edit instruction.
- **Image-to-CAD:** reconstruct a mechanical part from engineering drawings.

The benchmark contains 100 tasks—30 creation tasks, 30 create-and-edit tasks, and 40 drawing-reconstruction tasks—using FreeCAD 1.1.0 as a pinned execution environment.

The central methodological idea is simple: evaluate the saved CAD artifact, not merely the agent’s script or the appearance of a rendered image.

## 1. Requiring Native Parametric Models

The required output is a native FreeCAD document, normally an `.FCStd` file containing a `PartDesign::Body`. Each model must use editable native features and produce exactly one solid.

This contract excludes several superficially valid alternatives:

- A standalone CadQuery program
- An exported STEP or boundary-representation file
- A mesh that resembles the requested part
- A precomputed static shape inserted into the document
- A model with a broken or non-editable feature tree

The distinction matters because native parametric CAD contains more than its final shape. Its sketches, constraints, features, dependencies, and parametric relationships form a model history. Changing an upstream dimension should propagate through that history.

The benchmark does not require agents to reproduce the reference model’s exact feature sequence. For example, one part might reasonably be built with several sketches and pads, while another uses a different arrangement. Evaluation therefore focuses on whether the candidate satisfies the geometry and engineering requirements, rather than whether its internal construction exactly matches the reference.

For create-and-edit tasks, agents must save both:

- `answer_base.FCStd`
- `answer_edit.FCStd`

Both documents are evaluated. The task tests two-stage construction rather than maintenance of an externally authored CAD file.

## 2. Isolating the Agent from the Grader

The benchmark is built on Harbor 0.23.0 and uses task schema version 1.3. Its runtime dependencies are pinned so that changes in FreeCAD or the surrounding tools cannot silently alter task behavior.

The evaluation also separates two environments:

1. **Agent environment:** contains the task instructions, drawings, and FreeCAD installation.
2. **Verifier environment:** contains reference geometry, hidden specifications, and task-specific grading assets.

Reference models and grader files are therefore unavailable to the agent during construction. The verifier operates on submitted artifacts after execution.

This isolation has two purposes. First, it prevents an agent from reading the answer. Second, it ensures that grading uses a controlled program rather than ad hoc visual inspection or an LLM judge.

The task suite, execution configuration, scoring code, agent logs, generated documents, and verifier outputs are versioned and published for inspection.

## 3. Turning a CAD Document into Measurable Evidence

The verifier computes two independent scores:

- **Geometry similarity:** how closely the candidate resembles the reference solid
- **CAD specification consistency:** whether the candidate exposes and satisfies the named engineering requirements

These axes are deliberately separate. A model can have the right overall appearance but incorrect dimensions, or it can contain correctly named dimensions while producing the wrong shape.

### Geometry similarity

The geometric comparison uses several properties of the candidate and reference solids:

- Area for each surface type, such as planar, cylindrical, or conical faces
- Solid volume
- Total surface area
- Normalized principal moments of inertia
- Face-center alignment under iterative closest point, or ICP

The first four signals produce a weighted base score:

\[
p = 0.05q_{\text{surf}} + 0.175q_{\text{vol}} +
    0.175q_{\text{area}} + 0.10q_{\text{mom}}
\]

ICP alignment is then applied as a spatial multiplier:

\[
g = p(0.50 + 0.50q_{\text{ICP}})
\]

This makes shape agreement a necessary part of the geometric score while still allowing partial credit for models that are close but not identical.

The comparisons use error-based tolerances rather than exact equality. For example, volume receives full credit when its relative error is at most 0.1% and no credit when the error reaches 1%. Intermediate errors are interpolated logarithmically. Similar thresholds are used for surface-type areas, total area, and normalized inertia.

Some comparisons also act as **gates**. An oriented bounding box independently measured through Open CASCADE Technology must agree with the reference within 10% across its sorted extents. A candidate is rejected if:

- It does not contain one non-empty `PartDesign::Body`
- The body does not produce exactly one solid
- It uses a baked shape holder instead of allowed native features
- It has more than 5,000 faces
- Its face or vertex count differs from the reference by more than 50% of the larger count

A gate failure overrides the nonzero floor in the spatial multiplier and sets geometric similarity to zero.

One limitation of ICP is worth emphasizing: it aligns face centers, so its outcome depends on how faces are decomposed. Congruent geometry built with a different feature history may not receive a perfect alignment score.

## 4. Checking Engineering Specifications

Geometry similarity alone cannot determine whether a part is dimensionally correct. The benchmark therefore uses held-back task specifications containing named parameters, units, and engineering constraints.

CAD engineers implement the task-specific checks in each task’s `tests/grader/param_check.py` file. Most tasks reuse a workflow-level implementation, while some add specialized checks for unusual geometry.

The checks may measure:

- Overall and local dimensions
- Hole diameters and positions
- Feature thicknesses and depths
- Angular relationships
- Radial and corner values
- Derived quantities
- Relationships between multiple features
- Whether a dimension is associated with the correct part of the model

Where possible, parameters are bound to “witness” geometry on the final model. Other checks inspect native sketch or feature measurements directly. Some tasks add custom bindings for requirements that cannot be handled by a generic measurement.

Suppose the specification contains \(n\) parsed parameters, and \(f\) of them are inconsistent or cannot be found. The default specification score is:

\[
s =
\begin{cases}
0, & n = 0 \\
\max\left(0, 1-\frac{f}{\min(n,10)}\right), & n > 0
\end{cases}
\]

The default relative tolerance is 1%, although individual tasks can define different binding tolerances or measurement logic.

The capped denominator has an important effect: large specifications cannot hide many failures by dilution. Once a task has at least ten parameters, every missing or inconsistent parameter costs 0.1. A candidate with ten serious failures receives zero specification credit even if it has dozens of other correctly measured parameters.

This score does not claim to capture every possible requirement. It measures only the parameters and relationships encoded by the task’s specification and grader.

## 5. Combining Geometry and Specification Scores

The two scores are combined using a harmonic mean:

\[
H(g,s) =
\begin{cases}
0, & g=0 \text{ or } s=0 \\
\frac{2gs}{g+s}, & \text{otherwise}
\end{cases}
\]

The harmonic mean is useful here because it does not let one excellent axis completely compensate for failure on the other. A geometrically impressive model with missing critical dimensions should not score as highly as a balanced solution.

For creation and image-to-CAD tasks:

\[
r = H(g,s)
\]

For create-and-edit tasks, each document is scored independently and then combined:

\[
r_{\text{edit}} =
H\left(
  H(g_{\text{base}},s_{\text{base}}),
  H(g_{\text{target}},s_{\text{target}})
\right)
\]

This nested structure preserves the requirement that both deliverables must succeed. A perfect edited model cannot fully rescue a missing or invalid base model, and vice versa.

It is important to note that the two saved documents do not, by themselves, prove that the edited model reused the base feature history. The workflow tests construction of a base followed by construction of a revised design; it does not directly verify every internal dependency between the two files.

## 6. How the Three Workflows Supply Information

### Text-to-CAD creation

The agent receives a prose description and a parameter list. Descriptions define not only nominal dimensions but also conventions needed to interpret them, such as coordinate axes, sketch orientation, feature relationships, and parameter definitions.

The agent must write a FreeCAD script that saves the required document as a single-body parametric model.

### Text-to-CAD create-and-edit

The input contains a base description, an edit instruction, and target requirements. The agent first constructs the base model, then constructs the edited model while preserving specified parts of the original design.

For example, an edit might add a flange and bolt pattern to an axisymmetric housing while requiring the original body, bore, and rear envelope to remain unchanged. The verifier checks that requirement separately for each saved document.

### Image-to-CAD

The engineering drawing is the only geometry input. No additional prose description or key-parameter list is supplied.

Drawings may combine orthographic, sectional, and isometric views. The agent must reconcile dimensions, visible features, hidden geometry, and cross-view relationships, then create an editable single-solid FreeCAD model.

## 7. Reporting the Benchmark

Each task produces a continuous reward between zero and one rather than a binary pass/fail value. Overall and workflow percentages are calculated from the mean task rewards, with cohort weights of 30% for creation, 30% for create-and-edit, and 40% for image-to-CAD.

Final execution exceptions contribute zero. The benchmark also reports the fraction of tasks receiving a reward of exactly 1.0 as an operational perfect-task measure. This remains distinct from Pass@1-style binary success.

## Methodological Takeaway

Parametric CAD Bench v3 treats CAD authoring as a three-part problem:

1. **Construct a valid native model** with editable features and one resulting solid.
2. **Match the intended geometry** using multiple shape-level measurements and structural gates.
3. **Satisfy the engineering specification** by exposing the correct dimensions, placements, and relationships.

That combination provides a more demanding and inspectable evaluation than checking whether generated code executes. It also makes clear why a visually convincing render or an exported solid is not enough: the benchmark evaluates the CAD artifact as an engineering object, with its geometry, dimensions, and modeling structure all contributing to the final reward.