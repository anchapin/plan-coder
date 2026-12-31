<think>
We need produce blog approx 2 pages, methodology only, exclude experiments/results/evals. Need markdown. Need synthesize intuitive. Avoid claims results maybe framework motivated without empirical evaluation. Can explain diagnostic ideas perhaps methodology, but no results. Approximately maybe 1200-1500 words. Need title, headings, perhaps diagram pseudo flow. Ensure focus how works. No experiments/results. We can mention paper's central conceptual reframing. Don't include benchmarks or outcome metrics. Mention bounded retries and tool selection, planner, analyzer, grounder, router, parallel generation, verification evidence, listwise VLM, history check, repair, retries. Data engine maybe methodology? User asks main ideas methodology only; data engine perhaps ancillary, could briefly include accepted sessions as training data but "how works" and no results. Around 2 pages. Let's craft clear.
</think>
# EditAgent: Rethinking How AI Agents Edit Images

When an AI image editor makes a mistake, the usual response is to try again: revise the prompt, run the same model again, and ask a vision-language model whether the new result looks better.

EditAgent argues that this loop is too narrow. Retrying the same operation may simply reproduce the same mistake. A more useful response is to **change the editing method** and to **give the judge better evidence** about what actually changed.

The paper frames this through two ideas:

1. **Action space:** What different tools or editing methods can the agent try?
2. **Observation space:** What can the judge inspect when deciding whether an edit succeeded?

Expanding both turns a single-model, trial-and-error editor into a coordinated system that plans, generates alternatives, verifies them, and compares them.

## The Core Workflow

At a high level, EditAgent follows this loop:

```text
User request
     ↓
Plan the edit into dependent steps
     ↓
Analyze the current step and locate its target
     ↓
Route the step to suitable editing methods
     ↓
Generate candidates in parallel from the same source image
     ↓
Attach verification evidence to each candidate
     ↓
Compare all candidates with a VLM judge
     ↓
Accept the best candidate
     ↓
Use it as the source for the next step
     ↓
Check that earlier requirements still hold
```

Each stage has a specific role.

## 1. Break the Request into Steps

A complex instruction may contain several operations that should not be handled by a single prompt. EditAgent therefore begins with a planner that converts the request into an ordered sequence.

For example:

> “Make the candle look freshly extinguished.”

might become:

1. Remove the flame.
2. Add smoke.
3. Adjust the lighting.

The steps are treated as dependent rather than independent. Removing the flame changes the image used for the next operation, and adding smoke may affect the lighting. Once a step is accepted, its output becomes the input to the following step.

This decomposition also lets the system identify what must be preserved. During flame removal, for instance, the wick, candle, table, and wall should remain intact.

## 2. Analyze the Step Before Choosing a Tool

Instead of sending the entire request directly to an image editor, EditAgent uses a step analyzer to identify:

- The intended operation
- The target object or region
- Elements that should remain unchanged
- Appropriate categories of editing methods

A grounder then localizes the target when necessary. A vision-language model proposes a bounding box, and SAM 2.1 converts that box into a mask.

This separation is important. “Remove the flame” is not merely another text prompt: it is a localized operation requiring a target mask and attention to the surrounding candle. “Brighten the image,” by contrast, is a global photometric change where masking is probably unnecessary.

## 3. Expand the Action Space

Most agentic editors rely on one general-purpose model and repeatedly sample from it. EditAgent instead maintains a capability pool containing both general editors and specialized methods.

The pool includes tools for:

- General instruction-based editing
- Masked local editing and recoloring
- Object removal
- Object movement
- Subject scaling through segmentation and compositing
- Global and local photometric adjustments
- Style filters and neural style transfer
- Flips and rotations
- Zoom-in through cropping and super-resolution
- Zoom-out through outpainting

A router examines the analyzed step and selects the methods that can plausibly perform it. Every selected method contributes at least one candidate.

The distinction between **method diversity** and **sample diversity** is central. Sampling one general editor repeatedly explores variations within the same underlying capability. Using a removal specialist, a masked editor, and a general editor explores different ways to realize the request.

A specialized method is not guaranteed to be correct, but it gives the agent a meaningfully different candidate. The later judge decides among those alternatives.

## 4. Generate Alternatives in Parallel

For a given step, all selected methods operate on the **same source image**. They are not chained together, and one method does not begin editing the output of another.

This differs from sequential refinement:

```text
Sequential refinement:
Source → Edit 1 → Refine Edit 1 → Refine again

Parallel search:
Source → Candidate A
      → Candidate B
      → Candidate C
```

Sequential refinement can be attractive because each attempt appears to build on the previous one. In image editing, however, that also means mistakes can accumulate. An incorrectly removed object may be transformed further in the next iteration, or a color shift may spread across the image.

Parallel search keeps every candidate anchored to the same original state. If no candidate is acceptable, EditAgent can revise the instruction or routing and generate another parallel set rather than inheriting earlier errors.

## 5. Build a Verification Record for Every Candidate

The second major innovation is the verification record, or “evidence.” Instead of asking the judge to inspect only the edited image, EditAgent attaches a structured report describing both what can be checked automatically and what still requires visual judgment.

Depending on the edit, this record may include:

- A **change map** showing where pixels differ
- **Before-and-after close-ups** of the edited region
- The target mask
- Measured luminance, contrast, saturation, and clipping
- Color-shift statistics
- Geometric measurements such as tilt, scale, and position
- Outcomes of programmatic checks

The evidence is tailored to the operation. A removal candidate needs close-ups that expose residual blur or incomplete removal. A brightness candidate needs measured luminance, clipping, and color-shift information. A geometric edit needs measurements or visual comparisons of direction and extent.

This approach reflects how a professional retoucher works. Before accepting an image, they might zoom in, toggle layers, inspect measurements, or compare before-and-after views. The VLM receives a compact equivalent of those checks.

The record also separates two kinds of reasoning:

- **Verified facts:** What code can determine directly.
- **Open questions:** What still needs visual judgment.

This prevents the judge from having to infer precise numerical or spatial properties from pixels alone.

## 6. Judge Candidates Comparatively

After evidence is attached, an off-the-shelf vision-language model receives the following in one call:

- The original instruction
- The source image
- Every candidate image
- Every candidate’s verification record

The judge compares the candidates **side by side**, or *listwise*, rather than scoring each one independently.

Pointwise and listwise judging expose the VLM to different information. A pointwise judge sees one edit at a time and must infer whether it is acceptable in isolation. A listwise judge can directly compare alternatives—for example, noticing that one candidate preserves the candle while another alters its color.

The system does not require a specially finetuned reward model for this format. An off-the-shelf VLM can serve as planner, analyzer, grounder, and judge, provided that it receives the candidates and their evidence together.

## 7. Accept, Retry, or Replan

The judge either selects a candidate or reports that none is acceptable. If no candidate succeeds, EditAgent can:

- Revise the instruction for the current step
- Change the method routing
- Generate another set of parallel candidates
- Ask the planner to revise the broader sequence

Retries are bounded rather than open-ended. The implementation described in the paper allows two retries per step and two plan revisions per turn. This keeps the system from falling into an unlimited loop.

An accepted candidate becomes the source image for the next step, and the requirements satisfied by that step are carried forward as part of the edit history.

## 8. Preserve Earlier Edits Across Turns

Step-level judging has an important blind spot: a later edit can silently undo something completed earlier.

Suppose one turn frosts a window and a later turn adds more daylight. The second edit may clear the frost, yet a judge examining only the current step might consider the daylight change successful.

EditAgent therefore performs a history check after each turn. The VLM sees:

- The original image
- Results from earlier turns
- The current image
- The requirements from previous requests

It then checks whether those earlier requirements still hold. If a confident violation is detected, the system launches a repair turn. The repaired image is adopted only if it passes the normal candidate judge.

This creates two complementary levels of preservation:

1. **Within a step:** Evidence helps verify that the intended change was made without damaging unrelated content.
2. **Across turns:** History checks ensure that later operations do not undo earlier ones.

## Why This Is a Different Kind of Agent

EditAgent is not primarily trying to invent a better image generator or train a larger reward model. It acts as an orchestration layer around existing editors.

Its central design choices are:

- **Plan before editing**
- **Choose tools based on the operation**
- **Generate diverse candidates from one source**
- **Attach operation-specific evidence**
- **Compare candidates in a single call**
- **Preserve and repair earlier edits**

The system also produces accepted editing sessions that can be reused as training data for standalone editors. In that role, the agent acts as a data engine: its planner and judge filter trajectories before they become training examples.

## The Bigger Idea

EditAgent’s most transferable lesson is that agent quality is not determined only by the strength of its underlying model. It also depends on **what actions the agent can take** and **what evidence its judge can observe**.

Retrying the same tool with a slightly different prompt is a narrow search. The better strategy is often to explore distinct methods in parallel, inspect each candidate with the right tools, and compare the alternatives in context.

For image editing, that means acting more like a retoucher: choose the appropriate instrument, zoom in, measure what changed, compare the possibilities, and preserve the work already completed.