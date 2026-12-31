<think>
We need craft ~2 pages markdown, methodology only, no experiments/results/evaluations. Need explain intuitive. Need perhaps title, sections. Must not mention experimental empirical results. Use paper's method. We can say framework. Focus methodology how works. Avoid results language. Need perhaps caveat prompts and architecture.

Need infer source image + underspecified request, K scopes then K plans, same edit model independently. Explain scope fields, where/extent/preservation, not what style. Stage2 specifics. Could include example room cozy / designer. Maybe pseudo-flow. Distinguish spatial exploration and realization, rationale. No experiments/results. About 1200-1500 words perhaps 2 pages. Markdown. Ensure no empirical evaluations. Could mention implementation details: all generation prompts receive image/request; Stage1 K pairwise different scopes; JSON output; Stage2 JSON array. Same image editing model, independently execute. No discussion of results.

Need maybe paper blog title. Let's compose around 1300 words. No citations necessarily. Focus only methodology. "The core idea..." Include "why two stages" without saying results. No metrics or model eval. Could mention scope examples.

Need be cautious abstract results excluded. Avoid phrase achieves. The blog can explain "This separation is useful because..." conceptual.

Let's draft.
</think>
# Grounded Exploration for Open-Ended Image Editing

Open-ended image-editing requests are different from instructions such as “remove the chair” or “make the mug blue.” When someone asks to “make this room cozier,” the request does not identify one correct outcome. It leaves room for several legitimate interpretations: warmer lighting, softer textiles, additional artwork, a rug, or a coordinated redesign of the seating area.

The challenge is to explore those possibilities without drifting away from either the user’s intent or the source image.

A model that repeatedly samples from the same prompt may produce visually different images while still pursuing essentially the same idea—for example, adding several types of plants. Meanwhile, asking explicitly for diverse outputs can push the model toward unrelated changes, altered room geometry, or edits that ignore what is actually visible.

The **grounded exploration framework** addresses this problem by separating the exploration of edit directions from their visual realization.

## The Core Idea: Explore Before You Edit

The framework treats open-ended editing as a two-stage process:

```text
Source image + open-ended request
              ↓
 Stage 1: Identify editable spatial scopes
              ↓
 Stage 2: Turn each scope into a concrete edit plan
              ↓
 Execute each plan independently with an image-editing model
```

The important design choice is the boundary between the stages.

Stage 1 decides **where edits may occur and how far those edits may extend**. Stage 2 decides **what the edits should actually look like**. This prevents the system from making all its high-level decisions at once, when it may either collapse into a familiar interpretation or pursue diversity without sufficient grounding.

## Stage 1: Constructing Image-Grounded Edit Scopes

The first stage produces \(K\) distinct **spatial edit scopes** for the source image and request.

Each scope is a natural-language description containing three components:

1. **Primary editable region**  
   The part of the image that the edit may affect.

2. **Permitted extent of change**  
   How much of the visible scene may be modified within that region.

3. **Preservation boundary**  
   The content, structure, and spatial relationships that must remain unchanged.

For example, given a request to give a room a more designer look, Stage 1 might identify scopes such as:

- Refine the seating area, including the sofa and coffee table, while preserving the walls, windows, and floor plan.
- Update the fireplace surround and its immediate surroundings without changing the room’s architecture.
- Improve the workspace area while preserving the furniture and objects outside it.
- Coordinate changes across the full seating zone, including the sofa, rug, and nearby table, while retaining fixed room geometry.

These are deliberately not yet concrete design proposals. Stage 1 does not select a particular style, color palette, material, decorative object, or treatment.

That restriction is essential. If the scope already says “add a brass floor lamp beside the sofa,” it has skipped over one of the main open decisions in the request. By limiting Stage 1 to **where and extent**, the framework preserves multiple meaningful interpretations until the next stage.

### Making the Scopes Pairwise Different

The scope-generation prompt requires the \(K\) scopes to be pairwise different. Diversity at this stage comes from varying the distribution and amount of editable content rather than from cosmetic changes.

For example, these scopes would not count as meaningfully different:

- Add warm lighting to the seating area.
- Add yellow lighting to the seating area.

They share the same target, intervention, and extent. By contrast, these represent different scopes:

- Restrict the edit to the sofa and coffee table.
- Restrict the edit to the fireplace surround.
- Allow coordinated changes across the entire seating zone.

The framework also instructs the model not to broaden a narrowly targeted request to unrelated regions. Grounded exploration should not become permission to redesign everything simply because the request is somewhat open-ended.

### Output Format

Stage 1 generates the scopes as structured natural-language entries. Conceptually, each entry looks like this:

```text
Editable region: the sofa and adjacent coffee table
Permitted extent: coordinated changes to furniture and nearby decor
Preservation boundary: retain the fireplace, windows, walls,
floor plan, viewpoint, and unrelated objects
```

The output is therefore both semantically meaningful and directly usable by the next stage.

## Stage 2: Turning Scopes into Executable Edit Plans

Stage 2 receives the source image, the original user request, and the collection of spatial scopes. It then generates one concrete **edit plan** for each scope.

A plan specifies:

- Which visible objects or surfaces change
- How they change
- Which materials, treatments, or visual decisions to apply
- How the change remains within the scope’s editable region
- Which unrelated content and scene constraints must be preserved

Continuing the “more designer” example, a fireplace scope might become:

> Refinish the fireplace surround with a clean, pale stone treatment and refine the mantel styling, while preserving the fireplace geometry, surrounding walls, floor, and all furniture outside this region.

A seating-area scope might become:

> Coordinate the sofa upholstery, coffee table finish, and nearby rug into a refined contemporary arrangement, while retaining the room’s architecture, windows, lighting fixtures, and spatial relationships.

These plans remain abstract enough to be executed by an ordinary image-editing model, but concrete enough to constitute actual edit instructions.

### Generating the Plans as a Set

The plans are generated jointly for the complete collection of scopes rather than as unrelated one-off prompts. The generation prompt asks for \(K\) self-contained instruction strings, returned as a JSON array.

Each instruction should:

- Plausibly satisfy the user’s request
- Identify the visible content being changed
- Use an appropriate edit extent
- Preserve source geometry and spatial relationships
- Preserve unrelated content and explicit constraints

The set should differ in its dominant editing direction or composition—not merely in wording or superficial attributes such as color, texture, or accessory choice.

Generating the plans as a coordinated set helps the model avoid producing eight paraphrases of the same edit. Each scope supplies a different spatial constraint, while the shared request keeps the alternatives aligned with the same underlying intent.

## Executing the Plans

The final step is straightforward: each concrete edit plan is passed independently to the same image-editing model.

No special joint-generation process is required at the visual stage. The plans provide the model with explicit decisions about what to change and where, while each output retains the source image as its grounding reference.

The resulting candidate set can therefore contain both:

- **Semantic diversity:** different targets, layouts, functions, or intervention strategies
- **Grounded realizations:** concrete edits that remain compatible with the visible scene and its fixed structure

This division of labor is the framework’s central methodological idea: Stage 1 preserves open-endedness while imposing spatial constraints, and Stage 2 turns those constraints into executable edits.

## Why the Separation Matters

Open-ended image editing requires two kinds of reasoning that can easily be conflated.

First, the system must reason about the **space of permissible variation**: what parts of the scene can reasonably change, how broadly they can change, and what must stay fixed. Second, it must reason about **design realization**: which particular objects, materials, treatments, or arrangements best satisfy the request within that space.

Directly asking an image model for “eight diverse edits” asks it to solve both problems simultaneously. Because both decisions arise from the same generation process, the model may repeatedly choose similar high-level strategies while introducing superficial rendering differences. Explicit diversity pressure can also encourage unsupported structural changes.

Grounded exploration instead makes the first decision in a separate textual stage. The source image acts as the constraint signal, and the request defines the common goal. Stage 1 converts that combination into an explicit scaffold of editable regions and preservation boundaries. Stage 2 can then pursue design variation without having to rediscover the scene constraints from scratch.

In short, the framework does not treat diversity as a property of the final pixels alone. It structures diversity at the level of **feasible editing directions**, then grounds each direction in a concrete, executable instruction.

## A Practical Walkthrough

Suppose the source image shows a minimalist living room and the request is:

> “Ideas to make this space feel warmer.”

A conventional pipeline might produce several versions of the same interpretation: warmer light, beige furniture, and wooden decorations with slight visual changes.

The grounded exploration workflow instead proceeds as follows:

1. **Define spatial scopes:** lighting fixtures, the seating group, wall treatments, and a coordinated seating-zone redesign.
2. **Set preservation boundaries:** keep the window and viewpoint fixed; avoid modifying unrelated structural elements; prevent edits from crossing into neighboring rooms.
3. **Realize each scope:** specify a lighting treatment, textile changes, a restrained wall-art treatment, or coordinated upholstery and decor adjustments.
4. **Render independently:** send each completed instruction to the image-editing model.

The output is not merely a set of differently rendered images. It is a set of distinct, image-compatible answers to the original request.

## Final Takeaway

The framework offers a structured way to handle ambiguity in image editing. Its essential sequence is:

1. **Find grounded regions of variation.**
2. **Define what must remain unchanged.**
3. **Realize each region as a concrete edit.**
4. **Render the edits independently.**

By separating these steps, an image-editing system can remain open to multiple interpretations without becoming unconstrained. It explores the source scene’s feasible solution space rather than relying on randomness or a generic diversity instruction to discover that space implicitly.