<think>
We need produce ~2 page blog methodology only, markdown, no experiments/results/evaluations. Need intuitive technical blog. Need be accurate. We should avoid discussing results. Can mention limitations/design motivations, methodology. Need maybe 1000-1400 words. Include equations maybe approachable.

Need ensure not include dataset construction? That's perhaps methodology but maybe library construction relevant. Requirements exclude experiments/results/empirical evaluations. Dataset methodology possibly can mention templates sources, but probably omit dataset details to focus model. Explain two branches.

Let's draft with title, overview, problem, template fitting, encoding, background, foreground autoregressive, attention, backprojection, training, why it works, perhaps 3D extension. No empirical claims. Avoid "state-of-the-art" etc. "results show". Include assumptions: canonical templates, transformation 2D translation rotation anisotropic scale. Detail selection dynamic matching.

Maybe equations. Explain panoptic mapping.

Length approx 2 pages maybe ~1400 words.
</think>
# TempFit: Spotting CAD Symbols by Fitting Templates Instead of Drawing Them Piece by Piece

A CAD drawing may look like a collection of lines, arcs, and symbols—but designing it is usually not a stroke-by-stroke process. Instead, engineers select familiar components from a library, position them, scale them, and rotate them to form a floor plan or industrial layout.

TempFit brings this **“retrieve-and-transform”** idea directly to panoptic symbol spotting. Rather than predicting labels for individual graphical primitives and trying to group them afterward, the method detects each foreground object as an aligned instance of a canonical template.

This changes the nature of the prediction: a detected chair, door, or machine is no longer an arbitrary collection of nearby lines. It is always a complete, geometrically valid template.

## Why ordinary segmentation struggles with CAD symbols

Panoptic symbol spotting has two related jobs:

- **Foreground spotting:** identifying countable objects such as furniture, doors, windows, or industrial equipment.
- **Background parsing:** identifying continuous regions such as walls and floors.

A conventional approach treats every graphical primitive independently. A graph network or transformer assigns a semantic label to each line or arc, and a heuristic then groups labeled primitives into object instances.

This strategy has a structural weakness: **nothing explicitly requires the primitives assigned to one instance to form a connected, coherent object.**

For example, a chair consists of several lines and arcs with a specific spatial relationship. A segmentation model might:

- absorb a distant wall segment into the chair instance;
- split the chair into multiple predictions;
- combine nearby symbols into one oversized instance.

The issue is not merely the class label. It is the geometry of the entire object.

## The template-fitting formulation

TempFit models each foreground instance as

\[
o_i=(c_i,t_i,\theta_i,s_i),
\]

where:

- \(c_i\) identifies a template from a predefined library;
- \(t_i\) is its 2D translation;
- \(\theta_i\) is its rotation;
- \(s_i\) is its anisotropic scale.

In other words, every predicted object is described by **what canonical shape it is** and **how that shape has been transformed**.

This guarantees structural coherence by construction. If the selected template is a chair with a seat, back, and four legs, the predicted chair has that topology regardless of how cluttered the original drawing is.

The complete panoptic output is generated as a conditional process:

\[
P(O\mid E,T)
=
P(O_{\mathrm{bg}}\mid E,T)
\prod_{i=1}^{N}
P(o_i\mid E,T,o_{<i}).
\]

Here, \(E\) is the input drawing, \(T\) is the template library, and \(O_{\mathrm{bg}}\) and \(O_{\mathrm{fg}}\) represent background regions and foreground instances.

The key architectural choices are therefore:

1. Background regions are predicted in parallel.
2. Foreground instances are generated autoregressively.
3. Template geometry is supplied explicitly rather than memorized inside the network.

## Representing drawings and templates

TempFit uses a line-based representation. All graphical primitives—both from the scene and from the templates—are discretized into line segments.

Each segment receives geometric features such as:

- length;
- direction;
- midpoint;
- the centroid of its original primitive.

The drawing and template library pass through the same Point Transformer backbone. This shared encoder gives the model a common geometric language for comparing a scene symbol with a canonical template.

For the drawing, line features are pooled into one token per original primitive. These tokens form the scene representation \(T_{\mathrm{draw}}\).

For each template, its line tokens are mean-pooled into a single geometric token. The complete library therefore becomes

\[
T_{\mathrm{tpl}}\in\mathbb{R}^{|T|\times d},
\]

an explicit memory containing one learned descriptor per template.

This choice is important. A small collection of shapes, such as cubes or cylinders, can be encoded implicitly in network weights. CAD symbol libraries are much larger and more structurally complex. By treating templates as input, TempFit can reason over a large or extensible vocabulary rather than requiring the network to memorize every prototype.

## Background parsing: one token per category

Background objects such as walls and floors do not need sequential generation. Each category requires only one mask, and there is no meaningful dependency between one background mask and the next.

TempFit therefore assigns each background category a dedicated learnable token. A token is permanently associated with one semantic class, such as “wall” or “floor.”

Each token attends to the drawing representation and produces:

- an **existence score**, indicating whether the category appears;
- a **binary mask**, indicating which primitives belong to it.

The mask is predicted from interactions between the drawing tokens and the category token. For background category \(j\), it has the form

\[
m_j=\sigma\left(
\operatorname{MLP}_{\mathrm{draw}}(T_{\mathrm{draw}})
\operatorname{MLP}_{\mathrm{mask}}(h_j^{bg})^\top
\right).
\]

Unlike category-agnostic DETR queries, these tokens never need to exchange identities through matching. Their semantics are stable throughout training.

Predicting the background first also provides useful context for foreground fitting. Knowing where walls and open floor areas lie helps the model interpret ambiguous strokes later in the scene.

## Foreground fitting: retrieve, then transform

Foreground symbols are generated one instance at a time. Each new instance can attend to:

- the full encoded drawing;
- the template library;
- the background tokens;
- all previously generated foreground instances.

The generation of an instance is divided into two conceptual stages:

\[
P(o_i\mid H_i)
=
P(c_i\mid H_i)
P(t_i,\theta_i,s_i\mid c_i,H_i),
\]

where \(H_i\) contains the scene, template memory, background layout, and previous instances.

### 1. Retrieve a template

The model does not use a fixed classifier over template IDs. Instead, it performs dynamic matching.

The current instance embedding is normalized and compared with every normalized template token using cosine similarity:

\[
P(c_i\mid f_{\mathrm{cls}},T_{\mathrm{tpl}})
=
\operatorname{Softmax}
\left(
f_{\mathrm{cls}}T_{\mathrm{tpl}}^\top
\right).
\]

The highest-scoring template is selected.

Crucially, the selected template token is not discarded after classification. It is injected back into the decoding sequence, giving the pose-prediction stage a direct geometric prior for the object it must place.

### 2. Predict the transformation

Using the retrieved template as context, the model predicts translation, rotation, and scale.

Each continuous attribute is discretized into a fixed set of uniform bins. The model predicts a categorical distribution over those bins. Translation, rotation, and scale are generated sequentially, so each attribute can depend on those already predicted.

A final stop token indicates that no more foreground instances remain.

## Prefix attention unifies the two branches

The transformer sequence has three parts:

\[
[T_{\mathrm{tpl}},T_{\mathrm{bg}},T_{\mathrm{inst}}].
\]

The template and background tokens form a contextual prefix. They attend bidirectionally to one another. Foreground instance tokens use causal attention among themselves, allowing each new symbol to depend on previously generated symbols, while every instance can attend to the entire prefix.

This arrangement implements the intended workflow directly:

- template tokens provide geometric knowledge;
- background tokens provide scene layout;
- instance tokens generate the foreground objects.

Unlike a staged “detect, then fit” pipeline, retrieval and pose prediction happen within the same end-to-end model. There is no intermediate bounding-box proposal whose errors must be inherited by a separate fitting stage.

## From fitted templates to primitive-level output

The network ultimately produces background masks and foreground template poses. These must still be mapped back to the original primitives.

High-confidence primitives covered by background masks receive their corresponding background labels.

For each foreground instance, TempFit constructs a local candidate set from unassigned primitives inside an inflated oriented bounding box. Every candidate primitive is compared with the fitted template using a geometric alignment cost:

\[
E(e_k,o_i)
=
\lambda_{\mathrm{ang}}E_{\mathrm{ang}}
+
\lambda_{\mathrm{dist}}E_{\mathrm{dist}}
+
\lambda_{\mathrm{sub}}E_{\mathrm{sub}}.
\]

The terms penalize:

1. **Orientation mismatch** with the nearest template element;
2. **Perpendicular distance** from the template geometry;
3. **Projection overshoot**, which prevents a long or misplaced primitive from being absorbed into the wrong instance.

When several fitted instances compete for a primitive, the one with the lowest alignment cost receives it. The result is a complete panoptic mapping in which every primitive has a semantic category and, for foreground objects, an instance identity.

## Training the model

The training objective combines supervision from several parts of the pipeline:

- **Template classification:** hierarchy-aware cross-entropy, treating confusion between visually similar template categories differently from confusion between unrelated categories.
- **Transformation prediction:** cross-entropy over the discretized translation, rotation, and scale bins.
- **Continuous transformation refinement:** Huber loss on values obtained by averaging the discrete predictions.
- **Background existence:** binary cross-entropy.
- **Background masks:** a combination of binary cross-entropy and Dice loss.
- **Geometric reconstruction:** Chamfer distance between sampled points on the transformed template and the ground-truth instance.
- **Sequence termination:** supervision of the stop-token probability.

Together, these losses teach the model not just *which* template is present, but also *where it is, how it is oriented, and how it is scaled*.

## The central idea

TempFit’s contribution is less about introducing a new kind of primitive feature and more about changing the prediction space.

Instead of asking:

> Which primitives belong to this object?

it asks:

> Which canonical template is present, and what transformation places it here?

That formulation turns object structure into an architectural constraint. It aligns the computational task with the way CAD drawings are authored, while the explicit geometric memory and autoregressive decoder allow retrieval and placement to be learned together.