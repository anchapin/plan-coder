<think>
We need craft ~2 pages blog, methodology only, exclude experiments/results/empirical eval. Need no results claims. Need markdown. Focus data, architecture, pretraining, SFT, RL, TraceFusion. Could mention benchmark/eval excluded entirely. Intuitive technical audience. Approximately maybe 1200-1600 words. Need accurately state methodology. Paper date future irrelevant. Need perhaps title. Explain flow.

Need ensure no empirical evaluation language. "designed to" okay. No experiments/results. Also mention associated effects beyond mask.

Let's compose with headings. Include equation region weighted perhaps accessible. Data is methodology, relevant. SFT data and RL data perhaps briefly. Avoid benchmark. Approximately 2 pages maybe 1400 words.
</think>
# LensErase: Teaching a Diffusion Model to Remove Anything

Object removal looks simple at first: mark a region, delete it, and fill the hole. In practice, the task can involve tiny text, translucent watermarks, large foreground objects, or objects that cast shadows and reflections. A useful removal system must do more than paint over the mask—it must reconstruct a plausible scene while leaving everything else untouched.

**LensErase** approaches this as a general-purpose image-editing problem. Given only:

- a source image, and
- a binary mask indicating what the user wants removed,

the model generates a new image with the selected content erased and the missing region reconstructed.

Its methodology combines broad synthetic training data, a pretrained text-to-image diffusion model, mask-aware conditioning, region-focused supervision, reinforcement learning, and a final fidelity-restoration step.

---

## 1. Building Training Data by “Undoing” Controlled Edits

The central training problem is obtaining reliable triples:

\[
(I_{\text{input}}, I_{\text{output}}, M)
\]

where \(I_{\text{input}}\) is the original image to erase, \(I_{\text{output}}\) is the desired cleaned image, and \(M\) identifies the region to remove.

LensErase-100M contains 101.07 million such triples, constructed through several domain-specific pipelines rather than a single generic procedure.

### General objects: insert an object, then learn to remove it

General object-removal data begins with a clean real image. The pipeline asks a generative editing model to insert a scene-compatible object into that image. The modified image becomes the input, while the original clean image becomes the removal target.

This “reverse the edit” strategy is useful because adding an object is generally easier and more reliable than asking an editor to remove one. It also keeps the ground truth in the distribution of real photographs instead of relying on an editor to hallucinate what the background looked like before removal.

Object selection is guided by a hierarchical taxonomy and dynamically balanced to avoid overrepresenting common categories. To create the mask, the system compares the edited and original images using low-frequency DCT differences and DINOv3 feature differences. Their union forms a broad change region, while their overlap provides positive points for SAM 2. Negative points are sampled outside the change region, allowing SAM 2 to segment the inserted object.

### Watermarks: render the exact removal region

For watermarks, the ground-truth mask is known because the watermark is rendered programmatically. A watermark asset or text string is layered onto a clean image with randomized:

- font and color,
- position and scale,
- rotation and opacity,
- stroke style,
- and overall layout.

The watermarked image is the input, the clean image is the target, and the rendered region is the mask. Because the overlay is controlled rather than inferred, this pipeline can cover translucent marks, repeated patterns, diagonal crosses, corner logos, and text watermarks.

### Large objects: controlled foreground compositing

Large masks are difficult to obtain through ordinary object insertion because a generated object may incorrectly occlude or conflict with existing scene elements.

Instead, the pipeline generates a foreground object on a white background, extracts it with BiRefNet, and pastes it into a clean scene. Object detection is used to find areas that avoid existing objects. The generated foreground’s alpha mask becomes the exact erase mask, while the original background becomes the target.

### Visual text: remove verified text and preserve the carrier

For text removal, OCR first locates text regions. An editing model produces a candidate image with the text removed, and OCR is run again to identify text that disappeared. SSIM removes candidates where the OCR result changed without enough structural modification.

Selected regions are then transferred into the original image using Poisson blending, reducing color seams. The original text image is the input, the blended image is the target, and the union of the removed text regions forms the mask.

### Posters: explicit layers and visible pixels

Posters are modeled as structured layers with an explicit z-order. The system samples a canvas, layout, and four to nine elements such as titles, paragraphs, logos, prices, charts, and QR codes. It renders the complete poster, removes a subset of layers, and renders the edited version.

The mask includes only the pixels that were actually visible. If one poster element was partly hidden behind another, its concealed area is not treated as something that should be reconstructed.

---

## 2. Adapting a Text-to-Image Model for Erasure

LensErase is initialized from **Lens**, a pretrained text-to-image diffusion model built around a multimodal diffusion transformer, or MMDiT.

The architecture has two branches:

- the **image branch** processes the noisy latent of the image being generated;
- the **condition branch** processes the source image and erase mask.

Unlike the original model, where the condition branch handles text, LensErase initializes both branches from Lens’s pretrained image branch. The task conditions are visual, so reusing the visual pathway preserves more of the model’s learned image-generation prior.

The source image is kept fully intact in the condition branch, including the selected region. This matters because the visible object can help the model identify associated effects such as shadows and reflections. For translucent watermarks, the overlaid pixels can also contain information about the background beneath them.

---

## 3. Injecting the Mask with Mask-Aware RoPE

The erase mask must tell the model which part of the source image should be removed. A straightforward approach is to concatenate a mask embedding with the image features or feed it as additional tokens.

LensErase instead introduces **Mask-Aware RoPE**, which extends rotary positional encoding from two dimensions to three.

The binary mask is downsampled to the source-token grid with max pooling, producing one binary value \(m_i\) per source token. Each source token receives a positional coordinate:

\[
p_i^{\text{cond}}=(m_i,h_i,w_i)
\]

where \((h_i,w_i)\) is its spatial location. Noisy target tokens use a separate proxy modality coordinate:

\[
p_i^{\text{img}}=(2,h_i,w_i)
\]

This makes the mask part of the source tokens’ positional representation rather than a separate input sequence. As a result, the model receives explicit regional identity without requiring an additional mask-token stream or a separate mask embedding layer.

---

## 4. Training the Model to Focus on the Edited Region

LensErase uses a **region-weighted flow-matching objective** during pretraining.

For a training pair, the target image is encoded into a latent \(z^\star\), while the source image is encoded into \(z_{\text{src}}\). A noisy intermediate latent is constructed as:

\[
z_t=(1-t)z^\star+t\epsilon
\]

The model predicts the velocity needed to move from the noisy latent toward the clean target, conditioned on the source latent and erase mask.

A uniform loss would be dominated by the unchanged background because most pixels in a typical removal image do not need to change. LensErase therefore assigns greater weight to target tokens inside the masked region:

\[
\omega_i=1+(\lambda-1)\widetilde M_i
\]

where \(\widetilde M\) is a dilated mask downsampled to the token grid and \(\lambda=5\). The losses are normalized by the sum of the weights, preventing the overall loss scale from depending strongly on mask size.

Pretraining therefore teaches the model both to generate the cleaned image and to devote most of its modeling capacity to the region that actually needs editing.

---

## 5. Curated Supervised Fine-Tuning

After broad pretraining, LensErase is fine-tuned on 140,000 higher-quality examples using LoRA. The dataset prioritizes high-resolution images and contains:

- 80,000 general-object examples,
- 20,000 watermark examples,
- 20,000 visual-text examples,
- and 20,000 professionally designed poster examples.

Each candidate is screened for mask validity, correct removal, preservation of non-target content, and reconstruction quality. The large-mask subset is not used during this stage because its synthetic composition is primarily intended to expand pretraining coverage.

Supervised fine-tuning retains the same region-weighted flow-matching objective, so high-quality refinement does not remove the model’s emphasis on the masked region.

---

## 6. Reinforcement Learning with an Explicit Erase Contract

Fine-tuned models can still behave inconsistently across random samples: one generation may remove the object cleanly, while another may leave a fragment, retain a shadow, or alter nearby content. LensErase addresses this with reinforcement learning using DiffusionNFT.

The key idea is to define what a successful edit means before generating candidates.

### Building the erase contract

For each source image and mask, a multimodal model examines the image, the mask, and a mask-centered crop. It produces a contract containing three parts:

- **Targets:** entities and visual components whose presence would indicate incomplete removal.
- **Effects:** target-dependent changes, such as shadows or reflections, that should also disappear.
- **Protected objects:** nearby content that must remain unchanged.

The contract is derived from the source rather than from any model output. All stochastic candidates for the same input are therefore evaluated against the same intended edit.

### Scoring generated candidates

For each candidate, the model produces semantic scores for:

1. **Removal** — whether targets and effects are gone.
2. **Reconstruction** — whether the replacement is plausible and contextually consistent.
3. **Preservation** — whether protected and unrelated content remains intact.
4. **Cleanliness** — whether residual fragments, unwanted additions, or artifacts are present.

A deterministic **Outside Fidelity** term measures source-to-candidate similarity in regions expected to remain unchanged.

These components are combined into a weighted base reward. However, the system adds a special removal-aware penalty: every applicable removal subcriterion that receives a zero receives a multiplicative factor of \(0.5\). Thus, strong reconstruction or preservation scores cannot compensate for obvious failure to remove the selected object.

The final reward progressively decreases with the number of removal failures, and the resulting reward signal is used to optimize the policy.

---

## 7. Restoring Fidelity with TraceFusion

Even a well-behaved diffusion model can alter pixels outside the intended edit because of latent decoding and VAE reconstruction. LensErase addresses this with **TraceFusion**, a post-processing step that separates the truly edited region from the rest of the image.

First, it computes pixel-wise residuals between the generated and source images after compensating for reconstruction bias. On the 0–255 intensity scale, pixels above a threshold of 4 become candidate change components. Components containing enough pixels above 10 are retained, which suppresses small or fragmented artifacts.

This residual support is combined with a dilated version of the original mask. Importantly, the detected edit region may extend beyond the mask, allowing associated effects such as shadows and reflections to remain removed.

Because residual differences can be weak in dark regions, the detector is also run after applying the same gamma transform to both images. Extra components from this branch are accepted only when they connect to the main edit support and lie primarily in dark areas.

Finally, the boundary of the edit support is feathered into a continuous blending weight. Generated pixels are retained inside the estimated edit region, while source pixels are restored outside it:

\[
\hat I_{\text{output}}^{\text{TF}}
=
C^{-1}
\left[
\alpha \odot C(\hat I_{\text{output}})
+
(1-\alpha)\odot C(I_{\text{input}})
\right]
\]

where \(C\) converts sRGB values to linear RGB before blending.

---

## Putting It Together

LensErase combines five methodological ideas:

1. **Purpose-built synthetic data** teaches the model to undo controlled edits across objects, watermarks, large regions, text, and layered posters.
2. **A pretrained image-generation backbone** provides the prior needed to reconstruct missing content.
3. **Mask-Aware RoPE** injects edit-region identity directly into source-token positions.
4. **Region-weighted flow matching** concentrates learning on the mask, while reinforcement learning enforces explicit removal, reconstruction, preservation, and cleanliness contracts.
5. **TraceFusion** restores the original image outside the detected effective edit region.

The overall system treats erasure not as masking pixels or filling a static hole, but as a structured generative editing problem: understand the selected entity, infer its dependent effects, reconstruct the scene, and preserve everything else.