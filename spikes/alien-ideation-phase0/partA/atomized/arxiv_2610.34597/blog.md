<think>We need write blog ~2 pages, methodology only, no results/evals. Need ensure exclude experiments/results/empirical. We can mention three approaches as methodology? Main focus proposed method. Avoid comparisons and metric eval. Explain intuition, pipeline, dataset, LoRA recipe, training/inference, limitations. 1000ish words perhaps. Markdown headings. Need no claims results. Paper date future irrelevant. Need be faithful. Perhaps title.

Need distinguish mask magenta as prompt cue; differential guidance. FLUX.2 4-step distilled. Dataset 2500 pairs. LoRA rank64 alpha32, 3000 steps lr etc. Training inputs masked RGB and prompt, target empty room. Single A5000 12h can mention methodology/training cost, not result. Inference up to 5 sec perhaps methodology limitation, but that's result-ish. Exclude empirical evaluations; avoid performance claims. Explain no explicit geometry and no persistent representation. Focus how works.

Could contextualize issue but no results. "General-purpose editors can invent plausible..." Paper says. No quantitative comparisons.

Need approximately two pages maybe 1200 words. Technical accessible. Let's craft 1000-1200.

Do not discuss eval metrics at all. No experiments/results. Might mention baselines as alternate conditioning designs? Requirements methodology only. It might be useful explain explicit geometry vs learned cues. But likely not necessary. Could include "How it differs from explicit conditioning". Still methodology. No results.

Ensure no fabricated mechanisms beyond paper. What LoRA learns? Results says task-specific cues. Could phrase hypothesis/design intent: paired supervision teaches mapping. "Rather than feeding depth..." no explicit 3D conditioning. Training target masked. Is masked RGB marked magenta? In FLUX methods yes mask regions magenta. We can say input shown with mask visualization magenta.

Prompt exact perhaps useful. Differential guidance focus on inpainted areas.

Need "LoRA adaptor attached to distilled 4-step model." Training at 768 height, batch 4, EMA decay 0.999.

Maybe architecture caveat: LoRA modifies weights with low-rank updates. Explain.

Let's draft polished.</think>

# Teaching a Prompt-Based Image Editor to Defurnish Rooms Without Changing Their Shape

Removing furniture from a room photograph sounds like a simple generative editing task: mask the furniture, ask an image model to replace it with empty floor or wall, and the result should look realistic.

The difficult part is preserving the room itself.

A generative editor may remove a sofa successfully but also alter the floor boundary, shift a wall, or extend one surface into another. These changes are easy to overlook in an isolated image, yet they can break applications that place virtual objects back into the scene. In AR and MR, even a small geometric error can make an object appear to float above the floor or intersect a wall.

The method in *Finetuning Prompt-Based Image Editor for Geometry-Consistent Room Defurnishing* addresses this problem with a lightweight LoRA adaptation. Rather than adding explicit depth or normal maps, it teaches an existing prompt-based editor how defurnishing should affect room structure.

## The Problem with Prompt-Only Defurnishing

The starting point is FLUX.2[klein], a distilled four-step image editor. Given an RGB image, a furniture mask, and a natural-language instruction, it generates the missing regions.

For defurnishing, the masked pixels are highlighted in magenta, and the model receives an instruction such as:

> Remove all the masked regions and their shadows from this photo, while ensuring that all the unmarked regions remain absolutely unchanged.

This is attractive because it requires almost no specialized inference machinery. The model handles missing content, shadows, and texture synthesis in one unified operation.

However, the model is a general-purpose editor rather than a room-layout solver. It has no direct representation of wall planes, floor boundaries, perspective, or scene depth. Consequently, the instruction to preserve the room must be interpreted implicitly from visual patterns.

The proposed approach addresses this by learning those task-specific structural behaviors from paired examples.

## The Training Signal: Furnished–Empty Room Pairs

The core dataset consists of 2,500 pairs of images:

- A furnished room image
- The corresponding empty-room image

During training, the furnished image is masked and presented to the model. The empty-room image is the target output.

This pairing is important because it defines the exact transformation the model should learn:

1. Identify masked furniture and related shadows.
2. Remove those elements.
3. Reconstruct the floor, wall, and background content behind them.
4. Preserve the room’s visible geometry outside the masked area.

Because the target is an empty version of the same room, the model does not merely learn a generic notion of “empty room.” It learns how to replace furniture with the specific surfaces and structural context visible in each scene.

The authors collected and prepared these pairs in-house, allowing the training examples to focus on the room-defurnishing setting rather than a broad collection of unrelated image edits.

## How LoRA Specializes the Editor

Instead of fully fine-tuning FLUX.2, the method uses a Low-Rank Adaptation, or LoRA. LoRA inserts a small set of trainable matrices into the model while keeping the original weights frozen.

Conceptually, the original model retains its broad generative knowledge, while the LoRA layers learn a specialized correction for defurnishing. The update is low-rank, which means it can represent a targeted behavioral shift without modifying every parameter in the network.

The resulting training setup is:

- **Base model:** FLUX.2[klein]
- **Adapter:** LoRA with rank 64 and alpha 32
- **Training steps:** 3,000
- **Learning rate:** \(1 \times 10^{-4}\)
- **Batch size:** 4
- **Training resolution:** 768-pixel height
- **EMA decay:** 0.999
- **Training hardware:** One NVIDIA A5000
- **Training time:** Approximately 12 hours

Training is implemented with the `ai-toolkit`.

Each training example uses the same type of input available at inference time: a masked RGB image plus a defurnishing prompt. The model learns to generate the empty-room target while treating the unmasked portions of the image as structure that should remain intact.

## Differential Guidance for Localized Editing

The method also enables differential guidance during training. This encourages the model to direct its editing capacity toward the inpainted areas rather than modifying the entire image indiscriminately.

That behavior is useful for defurnishing because the desired operation is localized. Furniture regions need substantial reconstruction, but walls, corners, floor texture, and other unmarked regions should be preserved as closely as possible.

Differential guidance acts as an additional training bias toward this localized behavior. It does not supply an explicit 3D model; instead, it helps the model concentrate its changes on the regions that were actually masked.

## What the Model Can Learn Without Explicit Geometry

The central methodological idea is that some geometric consistency can be learned implicitly from aligned image pairs.

Room geometry appears in visual cues such as:

- Converging wall and floor boundaries
- Consistent room dimensions
- The relationship between floor texture and perspective
- The placement of walls, corners, and openings
- The orientation of surfaces behind furniture

A model trained on many furnished–empty pairs can associate these cues with the appropriate reconstruction behavior. It does not need to receive a depth map or normal map if the paired examples contain enough information to learn how the visible structure should be preserved.

This differs from explicitly geometry-conditioned inpainting. In the explicit approach, depth and normal maps tell the model exactly where surfaces lie. In the LoRA approach, the model must infer the task-specific structural regularities from the image itself.

That makes the method lightweight and relatively easy to integrate: at inference, it remains a conventional prompt-based editor with an attached LoRA adapter.

## Inference Pipeline

The complete inference process is straightforward:

1. Obtain a room image.
2. Generate or manually create a binary mask covering the furniture.
3. Mark the masked pixels in magenta in the input image.
4. Supply the masked image and defurnishing prompt to FLUX.2.
5. Apply the trained LoRA adapter to the distilled four-step model.
6. Generate the empty-room image in four diffusion steps.
7. Composite or preserve the unmasked regions according to the editing setup.

The mask may be provided by a user or generated with an existing segmentation system. No persistent 3D scene representation is required.

Because the underlying model remains distilled to four steps, the LoRA does not introduce a large iterative diffusion workload at inference. This allows the method to function as a relatively compact inpainting module rather than a full geometric reconstruction system.

## Why This Is Useful for XR Pipelines

The method sits between two broader categories of defurnishing:

- **Explicit structural systems** infer walls and floors in 3D, then perform layout-guided inpainting.
- **General-purpose generative editors** use language prompts and image context to synthesize realistic missing content.

The LoRA recipe attempts to combine the strengths of these approaches without adding explicit depth or normal conditioning. It retains the natural interface of a prompt-based editor while teaching it task-specific behavior related to floor boundaries, vanishing lines, room dimensions, and scene layout.

This makes it potentially useful as an inpainting building block inside a larger XR pipeline. A system could first use the adapted model to create an empty-room asset and later add explicit depth awareness, multi-view synchronization, or persistent scene representation.

## Important Boundaries of the Approach

This is an image-only method. Although it encourages geometrically faithful edits within the input image, it does not construct an explicit 3D model of the room. As a result, it does not inherently guarantee consistency across multiple viewpoints or across time.

It also does not solve all structural problems that explicit geometry conditioning can address. Instead, it learns geometric behavior statistically from paired room images. If a scene contains unusual perspective, highly ambiguous boundaries, or missing information outside the mask, the model must infer how to extend the visible structure.

The method is therefore best understood as a lightweight specialization step: adapting a capable prompt-based editor to perform room defurnishing while encouraging it to preserve the structural cues already visible in the photograph.

## Final Thoughts

The main methodological contribution is not a new image-generation architecture. It is a focused training recipe that combines:

- Paired furnished–empty supervision
- Low-rank adaptation of a strong prompt-based editor
- Localized editing through differential guidance
- A simple mask-and-prompt inference interface

By exposing FLUX.2 to thousands of room-specific transformations, the LoRA teaches it that a defurnished room is not simply an aesthetically plausible room. It is the same room, with furniture removed and its visible structure retained.