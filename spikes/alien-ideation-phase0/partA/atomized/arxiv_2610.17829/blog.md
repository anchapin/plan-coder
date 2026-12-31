<think>
We need craft blog ~2 pages markdown, methodology only, no experiments/results/evaluations. Need be careful paper claims methodology based on analysis, can mention architectural rationale, not empirical results. Need perhaps note equations. Intuitive technical audience. We should not include results. Could mention "paper's analysis finds" that's methodology, avoid empirical evaluation. Approximately 2 pages maybe 1200-1600 words? Desired 5. Let's produce around 1400 words. Focus on how. Explain U-Net vs MM-DiT, quadrants, derivation, implementation steps, generated and real input paths, temporal consistency, constraints/limitations methodological. No experiment details like percentages or bases maybe FLUX/HunyuanVideo are illustrative. The paper uses inversion. Clarify source prompts maybe source generation and target prompt. Equations. Important subtlety Q/K source per time step. Attention quadrants and values.

Need not discuss results. Title. Markdown headings. Let's formulate. Ensure not "experiments/results". Methodological observations okay.

We should perhaps avoid assertion "text-to-vision negligible" as result? It's methodological analysis central. Phrase as design analysis. No metrics, ablations, benchmarks. We can state causal interpretation.

QK Edit:
- source I/V, Psrc, Ptgt.
- MM-DiT concatenated tokens Q/K/V.
- 4 quadrants.
- TT, TV, VT, VV.
- Roles:
TT text relationships
TV text queries attending vision; can leave uncontrolled
VT visual queries attending text; links regions to tokens
VV visual-visual; layout/motion.
- Desired ideal:
VT target = Qsrc_vision Ktarget_text^T
VV target = Qsrc_vision Ksrc_vision^T
But implementation doesn't materialize maps.
- Replace Qtarget_vision and Ktarget_vision with source versions:
Q'=[Qtarget_text,Qsource_vision], K'=[Ktarget_text,Ksource_vision], V' target visual presumably. This modifies 3rd/4th quadrants while 2nd negligible. Need be precise first quadrant maybe source/target text tokens both included? Equation quadrants based concatenated target prompt? They say record source. Third Qvision Ktarget_text. First Qtext Ktext target perhaps. Fine.
- Why replacing Q and K affects both:
Qvision replaced in 3rd and 4th. Kvision replaced influences both Qtext Kvision second and Qvision Kvision fourth. They justify second unimportant.
- Inversion:
For real images/videos, invert to initial noise and record visual Q/K at selected timesteps during inversion. Then target denoise with source Q/K, target text embeddings, target visual V likely generated evolving.
For generated source, generate from Psrc recording Q/K and perhaps then editing target prompt; unclear workflow maybe source generation and target edit. State.
- timestep alignment / T_list.
- first X percent? Since methodology and implementation details includes 30%, 20% but those are empirical settings. Requirement excludes experiments, but methodology can say selected early timesteps; perhaps mention paper applies to early portion, but percentages are settings and could be viewed results. Focus methodology only, probably omit exact percentages or state configurable schedule, paper uses early denoising. But "methodology only" allows implementation. Yet exclude empirical evaluations. Exact percentages are implementation details, okay but perhaps we can say examples report first 30 image / 20 video. But that is method implementation, not results. Still "how it works." We can include.
- video: visual tokens include spatiotemporal, replacing Q/K carries appearance and motion, target prompt modifies semantics.
- implementation pseudocode.
- limitations method-oriented: inversion errors, no masks, base model limitations. They are not experiments/results. Fine.
Need not say "superior" etc.

Let's write polished blog.
</think>
# QK-Edit: How to Control Editing in Multimodal Diffusion Transformers

Text-guided image and video editing requires a delicate balance between two goals:

1. **Follow the new prompt** closely.
2. **Preserve the source content’s structure**, including its layout, appearance, and motion.

Older diffusion editors often exploited the modular design of U-Net models, where text-to-image cross-attention and image-to-image self-attention live in separate layers. That separation makes it relatively easy to control semantic edits in one place while protecting spatial structure in another.

Multimodal Diffusion Transformers, or **MM-DiTs**, remove this convenient separation. Text and visual tokens are processed together through a single Multimodal Self-Attention operation. Unfortunately, this also removes the obvious handles that many existing attention-based editing methods rely on.

**QK-Edit** restores control without retraining the model. Its central idea is surprisingly simple:

> Preserve the source visual queries and keys while allowing the target prompt to determine the values that ultimately shape the edited content.

This works by understanding which parts of multimodal attention actually matter.

## Why U-Net Editing Techniques Do Not Transfer Directly

In a conventional U-Net diffusion model, text conditioning and visual structure are handled by separate mechanisms.

Cross-attention injects the prompt:

\[
\operatorname{CrossAttn}
=
\operatorname{Softmax}
\left(
\frac{Q_{\text{vision}}K_{\text{text}}^\top}{\sqrt d}
\right)
V_{\text{text}}
\]

Self-attention models relationships within the image or video:

\[
\operatorname{SelfAttn}
=
\operatorname{Softmax}
\left(
\frac{Q_{\text{vision}}K_{\text{vision}}^\top}{\sqrt d}
\right)
V_{\text{vision}}
\]

This separation supports many training-free editors. A method can replace cross-attention maps to change what the model depicts, while injecting self-attention maps or features to preserve its original arrangement.

MM-DiTs use a unified operation instead:

\[
\operatorname{MM-SA}
=
\operatorname{Softmax}
\left(
\frac{QK^\top}{\sqrt d}
\right)V
\]

where the text and visual components are concatenated:

\[
Q=[Q_{\text{text}},Q_{\text{vision}}],\quad
K=[K_{\text{text}},K_{\text{vision}}],\quad
V=[V_{\text{text}},V_{\text{vision}}]
\]

Because every token can attend to every other token, text and vision are no longer independently controllable. Text-to-vision and vision-to-text interactions share the same softmax, while vision-to-vision interactions are intertwined with both.

Simply splitting this attention matrix into pieces and applying an older cross-attention or self-attention method does not necessarily preserve that separation.

## Thinking About Multimodal Attention as Four Quadrants

The most useful way to understand MM-SA is to divide its attention matrix according to the modality of the query and key:

| Quadrant | Attention | Interpretation |
|---|---|---|
| 1 | \(Q_{\text{text}}K_{\text{text}}^\top\) | Relationships among text tokens |
| 2 | \(Q_{\text{text}}K_{\text{vision}}^\top\) | Text tokens attending to visual tokens |
| 3 | \(Q_{\text{vision}}K_{\text{text}}^\top\) | Visual regions attending to prompt tokens |
| 4 | \(Q_{\text{vision}}K_{\text{vision}}^\top\) | Relationships among visual tokens |

This view reveals what each pathway contributes.

The first quadrant organizes the prompt internally. The second describes how text tokens look at the visual content, but it has relatively little influence on the final output.

The third quadrant is crucial: it connects visual regions to the words that describe them. It is what allows a particular region to become associated with “tiger” rather than “tulip.”

The fourth quadrant is equally important. It determines affinities between visual tokens, and therefore controls the spatial layout of an image or the motion and appearance relationships in a video.

This leads to a useful division of responsibility:

- The **third quadrant** connects the content to the target prompt.
- The **fourth quadrant** carries the source structure.

A naïve editing method might try to replace these quadrants directly:

\[
Q_{\text{vision}}^{\text{target}}
(K_{\text{text}}^{\text{target}})^\top
\leftarrow
Q_{\text{vision}}^{\text{source}}
(K_{\text{text}}^{\text{target}})^\top
\]

\[
Q_{\text{vision}}^{\text{target}}
(K_{\text{vision}}^{\text{target}})^\top
\leftarrow
Q_{\text{vision}}^{\text{source}}
(K_{\text{vision}}^{\text{source}})^\top
\]

Conceptually, this is the right target: use the new prompt when visual tokens attend to text, but retain the old visual relationships when visual tokens attend to one another.

## Why QK-Edit Replaces Features Instead of Attention Maps

Modern attention implementations often rely on optimized kernels such as FlashAttention. Materializing the full attention matrix and editing selected quadrants directly would therefore be awkward, memory-intensive, and dependent on the implementation.

QK-Edit avoids that problem through a simple observation.

If the second quadrant contributes little to the output, then replacing the visual components of the target queries and keys can serve as a practical substitute for directly editing quadrants three and four.

During target generation, the method constructs:

\[
Q'_{\text{target}}
=
[Q_{\text{text}}^{\text{target}},
 Q_{\text{vision}}^{\text{source}}]
\]

\[
K'_{\text{target}}
=
[K_{\text{text}}^{\text{target}},
 K_{\text{vision}}^{\text{source}}]
\]

The target text remains responsible for the edit, while the source visual queries and keys preserve the source model’s spatial and temporal relationships. The target visual values continue to carry the content being synthesized at the current denoising step.

In implementation terms, the core operation is essentially:

```python
# During source reconstruction or inversion
source_queries[t] = vision_queries
source_keys[t] = vision_keys

# During target denoising
query = cat(target_text_queries, source_queries[t])
key = cat(target_text_keys, source_keys[t])

attention_output = attention(query, key, target_visual_values)
```

The method also supports replacing only the query, only the key, only the values, or other combinations. However, replacing both the visual queries and keys provides the most direct balance between preserving source structure and accepting the new prompt.

## The Two-Stage Workflow

QK-Edit consists of two main stages.

### 1. Record Source Queries and Keys

The source may be generated by the model or reconstructed from a real image or video.

For a generated source, the model first produces the source content from a source prompt. At selected diffusion timesteps, it records:

- the visual queries, \(Q_{\text{vision}}^{\text{source}}\);
- the visual keys, \(K_{\text{vision}}^{\text{source}}\).

For a real image or video, the source is first inverted into the diffusion model’s latent space. During this inversion process, the same visual queries and keys are recorded.

Storing them by timestep is important. The source representation evolves throughout diffusion, so the replacement must use the queries and keys associated with the corresponding stage rather than one fixed tensor.

### 2. Generate the Edited Content

The target generation process uses the new target prompt, but substitutes the recorded source visual queries and keys:

```python
for timestep in target_timesteps:
    if timestep in replacement_schedule:
        query_vision = source_queries[timestep]
        key_vision = source_keys[timestep]
    else:
        query_vision = current_target_query_vision
        key_vision = current_target_key_vision

    query = cat(target_text_query, query_vision)
    key = cat(target_text_key, key_vision)

    target_latent = denoising_step(
        query, key, current_target_values, target_latent
    )
```

The paper applies this manipulation during the early part of inference: approximately the first 30% of steps for images and 20% for videos. Later denoising steps are left unmodified, allowing the model to refine the result using its normal generative process.

This schedule is a practical part of the method rather than a separate learned component: early replacement establishes the structure and edit, while later steps polish the output.

## Why It Extends Naturally to Video

For video diffusion models, visual tokens represent content across both space and time. The vision-to-vision attention quadrant therefore encodes more than the layout of a single frame. It helps connect:

- appearance across frames;
- object identity and position;
- local motion;
- broader temporal trajectories.

Replacing the source visual queries and keys preserves these spatiotemporal relationships. The target prompt can then alter the semantic content—for example, changing an object’s appearance or style—without requiring the model to invent a new motion trajectory from scratch.

Because the same mechanism operates on visual tokens rather than 2D image patches alone, the editing procedure can remain essentially unchanged between images and videos.

## The Key Design Lesson

QK-Edit does not try to reconstruct the modular behavior of a U-Net. Instead, it works with the organization that MM-DiTs actually provide.

Its design follows three principles:

1. **Preserve visual-to-visual attention.**  
   This carries the source’s spatial arrangement and, for videos, its temporal relationships.

2. **Preserve visual-to-text association through the prompt.**  
   The target text is retained so the generated content can reflect the requested semantic change.

3. **Avoid directly materializing attention maps.**  
   Replacing query and key features works with optimized attention kernels and requires only a small modification to the inference pipeline.

The result is a training-free editing method whose core idea can be summarized in one sentence:

> Keep the source’s visual “where and how” while letting the target prompt determine “what.”

This also clarifies the method’s boundaries. Real-video editing still depends on the quality of inversion, and global query-key replacement may modify regions that should have remained unchanged. More explicit spatial controls, such as masks, would require extending the method rather than merely changing its schedule.

Even with those limitations, QK-Edit illustrates a broader principle for working with multimodal diffusion models: instead of forcing them into the architecture of earlier systems, editing methods should identify the internal pathways that separate semantic guidance from structural continuity—and control those pathways directly.