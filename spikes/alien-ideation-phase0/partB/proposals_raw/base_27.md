<think>
We need craft ~2 pages, only info atoms. Need no invented names/datasets/numbers. Unified methodology. Explain steps, mechanisms interactions, why. Plain markdown. Need perhaps title, problem, approach, key mechanisms, pipeline, why. Ensure atom 2 diagnostic decoupling and blind ablations, evaluation vision indispensability. Atom1 text symbolic intermediary executable vector graphics / graph scripts / schemas. Atom3 matrices scene graphs projections executable blueprints consistency physical feasibility topology editability. Must avoid overclaim details? Can infer.

Let's draft perhaps 1200 words. Need technical blog. Define Geometry-to-Program? Invent method names prohibited specific method names. Can use generic "symbolic grounding pipeline". Don't invent named approach. Discuss parser/scene extraction, representation, reasoning, synthesis, validation, diagnostics/evaluation. But only supplied info. We can describe modular CV tools, text generation, coordinates, scene graph. Structured schemas.

Need distinguish blind text baseline vs real model and ablations. Evaluation benchmark requires visual evidence, perhaps compare full, ablated, blind. Ensure "both evaluation benchmarks and complex reasoning systems strictly require extraction". Could say construct tasks where answer underdetermined without image and score success contingent on evidence.

Physical feasibility from atom. Explicit constraints.

Let's formulate.
</think>
# From Pixels to Programs: A Symbolic Pipeline for Grounded Multimodal Reasoning

## The problem

Multimodal systems often appear to reason about images while actually relying on language priors, memorized world knowledge, or superficial semantic cues. The same weakness appears in visual generation: a model may produce an aesthetically convincing scene whose geometry is inconsistent, physically implausible, impossible to edit, or contradictory across viewpoints.

The underlying issue is a representation gap. Pixels are rich but unstructured; text is abstract and easy for language models to manipulate, but loses precise spatial information. Directly asking a multimodal model to “look” and then reason in free-form natural language leaves no reliable interface through which perception can be checked. Asking it to generate an image directly has the opposite problem: generation is underconstrained by explicit geometry.

A unified approach is to place a deterministic, text-based symbolic layer between perception and reasoning. In this layer, visual information becomes coordinates, graphs, scripts, and schemas. Language models can manipulate these representations because they resemble executable programs, while geometric operations and validators can enforce properties that free-form generation cannot.

## The approach: decouple perception, spatial reasoning, and synthesis

Rather than treating multimodal reasoning as one monolithic operation, decompose it into explicit stages:

1. Extract visual and geometric evidence from the input.
2. Convert that evidence into an inspectable symbolic representation.
3. Perform reasoning over the representation rather than over pixels.
4. Generate new scenes or designs through executable symbolic artifacts.
5. Validate spatial, topological, and cross-view constraints.
6. Diagnose whether the system genuinely used vision.

The central principle is that every downstream decision must be grounded in an intermediate representation with explicit spatial semantics. This creates a traceable chain from observable image content to mathematical structure and, when needed, back to a rendered result.

### 1. Extract grounded evidence

The first stage uses modular computer-vision tools to identify concrete visual elements: objects, parts, boundaries, relations, and geometry. Rather than immediately compressing everything into a textual caption, the extractor preserves spatial quantities such as positions, dimensions, orientations, containment, adjacency, and correspondence.

A caption says that an object exists. A geometric representation says where it is, how large it is, what it touches, and how it changes across views. Captions are useful for semantic indexing, but they are insufficient as the sole basis for spatial reasoning.

The output of this stage should be structured enough to expose errors. If a relation is ambiguous, it can be marked as such rather than silently encoded as fact. This is important because later reasoning is only as grounded as the evidence entering the symbolic layer.

### 2. Compile perception into symbolic geometry

The extracted evidence is then compiled into one or more text-based intermediates:

- Coordinate matrices for explicit numerical geometry.
- Hierarchical scene graphs for objects, parts, attributes, and relations.
- Projection equations or other cross-view mappings for correspondence and consistency.
- Executable vector-graphics programs for shape construction.
- Graph-based scripts for traversal, transformation, and constraint propagation.
- Structured schemas for validated scene descriptions.

These representations serve different but complementary purposes. Coordinate matrices carry numerical precision. Scene graphs expose semantic and topological organization. Projections support multi-view reasoning. Executable programs define constructive procedures and make generated scenes editable.

Because the interface is textual and programmatic, it can be produced or inspected by code-generation systems. More importantly, it is deterministic: once a vector shape or coordinate has been specified, the intended geometry is explicit rather than implicit in a model’s hidden visual representation.

### 3. Reason over the symbolic representation

Spatial reasoning is performed by manipulating the symbolic graph or program. The model can propose transformations, infer relations, modify hierarchy, or compose new structures, but the operations must act on concrete entities and constraints.

For example, changing an object’s position should update its coordinates, edges in the scene graph, affected relations, and any cross-view projections. Altering a scene hierarchy should preserve containment and attachment. Generating a new part should insert it into the graph and update the corresponding executable blueprint.

This division of labor is crucial. High-level intent remains accessible to language-based reasoning, while low-level geometry is governed by explicit operations. The model decides *what should change*; the representation and its execution rules determine *how the change is encoded*.

## Key mechanisms

### Explicit spatial grounding

Symbolic grounding prevents a reasoning step from floating free of the image. Every inferred relation should point to an identified entity or geometric quantity. Unsupported claims have no valid location in the scene graph and can be rejected.

This makes the system’s reasoning inspectable. Instead of asking whether a final answer sounds correct, one can inspect which detected elements support it and which spatial operations connect them. It also supports granular editing: a user or generator can request a change at the level of a component, relation, coordinate, or substructure.

### Modular perception and diagnostic ablation

The pipeline should also be treated as a diagnostic instrument. By removing one component at a time—especially the visual evidence itself—a team can determine whether a result comes from perception or from language shortcuts.

A **blind text-only ablation baseline** receives the task framing and any nonvisual context while lacking the image-derived symbolic representation. Its performance reveals the contribution of linguistic heuristics, internalized world knowledge, and semantic shortcuts. Additional ablations can suppress individual perception modules or symbolic links to localize failures.

The diagnostic goal is not merely to show that the full model performs well. It is to establish **vision indispensability**: the task should not be solvable at its stated accuracy without extracting the relevant visual evidence. Evaluation tasks should therefore require spatial facts that cannot be reliably inferred from generic priors and should make the grounding chain part of correctness checking.

### Constraint-preserving scene synthesis

Generation is routed through the same intermediate layer rather than directly through pixels. An executable blueprint can specify vector geometry, while a scene graph records hierarchy and relationships. Coordinate and projection structures carry numerical and multi-view constraints.

Validation then checks properties that would otherwise be left to visual plausibility alone:

- **Cross-view consistency:** corresponding structures remain compatible under the represented projections.
- **Physical feasibility:** dimensions, placements, and relations obey explicit spatial constraints.
- **Topological integrity:** containment, adjacency, attachment, and hierarchy remain coherent after edits.
- **Component editability:** modifications occur at the intended symbolic level and propagate through the representation.

Only after these checks pass is the symbolic output rendered into a visual form. Rendering is therefore a downstream realization of a known scene specification, not the sole mechanism responsible for inventing one.

## Why the components work together

Each component addresses a weakness of the others.

Pixels provide perceptual richness but do not expose an editable reasoning state. Natural language exposes abstract reasoning but discards exact geometry. Deterministic symbolic representations preserve both semantic organization and computational precision, but they are useful only if their contents are genuinely extracted from vision. Modular perception and blind ablations provide that grounding test.

The complete loop is therefore:

**image → modular visual evidence → symbolic geometry → executable reasoning or generation → constraint validation → rendered result.**

The same scene graph can support inference, cross-view analysis, and construction. The same coordinate system can constrain reasoning and guide rendering. The same validation stage can reject either a faulty inference or an inconsistent generated scene.

This design does not eliminate hallucination by asking a model to “be careful.” Instead, it replaces implicit visual reasoning with an auditable computational contract. Spatial claims must enter through grounded symbolic structures, semantic operations must act on those structures, and generated scenes must remain consistent with executable geometric constraints.

The result is a multimodal pipeline in which vision is not an optional flavor added to language reasoning. It is the mandatory source of concrete evidence, symbolic programs provide the shared interface for reasoning and synthesis, and diagnostic ablations verify that the entire system earns its conclusions from the image rather than from statistical shortcuts.