<think>
We need craft blog 2 pages methodology only, no experiments/results/empirical evaluations. Need markdown headings. Need be accurate intuitive. We can mention paper framing, not results. Exclude comparisons perhaps no benchmarks. Approximately 2 pages maybe 1400-1800 words? Desired likely around 1200-1600. Explain equations but accessible. Need not discuss experiments. Focus method. Title. Include core idea, pipeline, SCT, dual scales, PreciseMask, composition, why works, limitations perhaps methodology. Explicitly no empirical claims. Don't say results. Need perhaps avoid implementation values? Methodological params can be included but perhaps unnecessary. Main framework.

We should make it accessible technical blog. Explain inversion-free/training-free. Terms. Need preserve distinction source/target branches, attention. The final composition proximal refinement uses extra target-only eval. We can explain.

Let's formulate with equations rendered. Maybe 1500 words. Two pages markdown approximate.

No experiments/results. "The paper's central observation" conceptual. Use bullets summary.

Need perhaps mention model's native parameterization agnostic.

Let's draft polished.
</think>
# PreciseEdit: Strong Semantic Changes Without Unstable Editing

One-step image-editing models are fast enough for interactive tools: a user can upload an image, type an instruction, and receive an edited result almost immediately. But compressing an entire edit into a single update creates a difficult tradeoff.

A weak update preserves the source image but may fail to make the requested semantic change. A strong update can transform the target region convincingly, yet it may also disturb the background, damage object boundaries, or introduce structural artifacts.

**PreciseEdit** addresses this tradeoff with a simple principle:

> Build a strong update toward the target concept, but release it only where it is spatially appropriate and directionally reliable.

The method is training-free and inversion-free, and it can be applied to existing fast text-to-image models. Its pipeline has three main components:

1. **Strong Conditional Transport (SCT)** produces a sufficiently powerful semantic update.
2. **Cross-scale directional agreement** suppresses update directions that appear unreliable.
3. **PreciseMask** identifies where the update should be applied.

A dual-noise-scale strategy connects these components: a higher-noise scale supplies strong transport, while a lower-noise scale provides spatial and directional guidance.

---

## 1. Start from a Shared Latent Anchor

The source image is first encoded into the latent space of a frozen VAE:

\[
x = E(I_{\text{src}})
\]

The latent \(x\) acts as the editing anchor. Rather than reconstructing a separate trajectory through the source image, the method constructs noisy versions of this anchor and compares what the model predicts under two prompts:

- \(P_{\text{src}}\): the source or background-preserving prompt.
- \(P_{\text{tar}}\): the prompt containing the requested edit.

For a chosen timestep \(t\), the anchor is noised as

\[
z_t^{(r)} = \alpha_t x + \sigma_t \epsilon^{(r)},
\qquad
\epsilon^{(r)} \sim \mathcal{N}(0,I)
\]

The same noise samples are used for both prompt branches and, when multiple noise scales are considered, across those scales as well. This creates paired predictions, reducing differences caused purely by random sampling.

Each branch produces a native model prediction, which is converted into a clean-latent estimate:

\[
\hat{\mu}_c(t,x)
=
\frac{1}{n}
\sum_{r=1}^{n}
C_t\left(z_t^{(r)}, F_\theta(z_t^{(r)},t,P_c)\right)
\]

Here, \(C_t\) is the scheduler-specific conversion used by the backbone. For example, an epsilon-prediction diffusion model uses one conversion, while a flow or velocity model uses its corresponding formulation. This makes the overall editing strategy independent of the backbone’s native parameterization.

---

## 2. Build a Transport Field That Can Actually Reach the Target

The simplest conditional update is the difference between the two predictions:

\[
R_{\text{naive}} = \hat{\mu}_{\text{tar}} - \hat{\mu}_{\text{src}}
\]

This residual captures how the target prompt changes the model’s prediction relative to the source prompt. However, it is only a difference between two predictions. It does not explicitly describe the displacement from the current anchor \(x\) toward the target-conditioned prediction.

That distinction matters in one-step editing. Multi-step methods can gradually correct an initially weak or inaccurate direction. A one-step method has no later opportunity to do so.

### Add Anchor-Relative Target Attraction

To make the transport explicitly target-directed, PreciseEdit adds:

\[
a(t,x) = k\left(\hat{\mu}_{\text{tar}}(t,x)-x\right)
\]

This term points directly from the current latent anchor toward the target-conditioned clean latent. Its magnitude automatically reflects how far the anchor is from the target prediction. If the two already coincide, the attraction vanishes.

Combining the conditional contrast with this attraction gives **Strong Conditional Transport**:

\[
u_{\text{SCT}}(t,x)
=
R_{\text{naive}}(t,x)
+
a(t,x)
\]

SCT therefore preserves the source-to-target semantic contrast while adding an explicit attraction toward the target. It is stronger than simply multiplying the naive residual by a constant, because its additional component depends on both the current anchor and the target-conditioned prediction.

---

## 3. Use Two Noise Scales for Two Different Jobs

PreciseEdit evaluates SCT at two normalized noise scales:

\[
t_h > t_l
\]

Their responsibilities are deliberately separated.

### Higher noise: primary semantic transport

The higher-noise field,

\[
u_{\text{SCT}}^h = u_{\text{SCT}}(t_h,x)
\]

is the transport that drives the edit. Higher noise allows the model to make larger semantic changes, making this field suitable for the actual update.

### Lower noise: reliability reference

The lower-noise field,

\[
u_{\text{SCT}}^l = u_{\text{SCT}}(t_l,x)
\]

does not directly drive the edit. Instead, it acts as a reference for deciding which directions in the primary transport are trustworthy.

This is the paper’s **dual-noise-scale role decomposition**: one scale proposes a strong transformation, while the other helps validate it.

---

## 4. Suppress Unreliable Transport Directions

Even a strong transport field can contain contradictory directions in some regions. Because the edit happens in one step, an incorrect direction cannot be corrected later.

PreciseEdit compares the directions of the two SCT fields using cosine similarity:

\[
\gamma
=
\max\left\{0,\,
\cos\left(u_{\text{SCT}}^h,u_{\text{SCT}}^l\right)
\right\}
\]

The value \(\gamma\) ranges from zero to one:

- \(\gamma \approx 1\): the two scales agree on the direction, so the transport is retained.
- \(\gamma \approx 0\): the scales disagree, so that direction is suppressed.

The directionally modulated transport becomes:

\[
\gamma u_{\text{SCT}}^h
\]

This creates a selective form of stabilization. Instead of weakening the entire field, PreciseEdit suppresses only locations where the lower-noise reference contradicts the primary update.

---

## 5. Decide *Where* to Apply the Update

Directional agreement tells us whether a transport direction is plausible, but not whether it belongs in the requested region. A background edit, an object replacement, and a global style change all require different spatial extents.

PreciseEdit estimates this extent with **PreciseMask**, built from attention maps already produced during the U-Net evaluations. It does not require a separate segmentation model or an additional U-Net pass.

The construction has three stages.

### 5.1 Extract Semantic Support from Cross-Attention

For each prompt branch, the method identifies the words that represent the semantic subject of the edit. These can come from provided blend words or, when unavailable, from differences between the source and target token sequences.

The corresponding token positions are selected in cross-attention. For each selected layer, attention maps for tokens belonging to the same support word are summed, averaged across attention heads, and interpolated to a common patch grid. Averaging across selected layers produces a branch-specific seed map:

\[
m_{0,c}
\]

This map indicates where the model associates the relevant words with the image.

The full prompt still conditions the U-Net. Only the selected token positions are aggregated as spatial evidence.

### 5.2 Refine the Seeds Along Visual Structures

Cross-attention responses can be diffuse or incomplete. PreciseEdit therefore uses self-attention as a graph connecting image patches that belong to the same visual structure.

The selected self-attention affinities are aggregated into a patch-affinity matrix \(Q_c\). It is symmetrized:

\[
W_c = \frac{1}{2}(Q_c + Q_c^\top)
\]

A degree matrix and combinatorial graph Laplacian are then constructed:

\[
D_c = \operatorname{diag}(W_c\mathbf{1}),
\qquad
L_c = D_c - W_c
\]

The Laplacian encourages connected patches to receive similar edit-support values. In other words, semantic evidence can spread across a coherent object or region instead of remaining isolated in a few noisy patches.

The refinement must not overwrite reliable cross-attention evidence. PreciseEdit therefore assigns each patch a seed-fidelity confidence:

\[
\omega_c(p)
=
\operatorname{sigmoid}
\left(
\kappa[m_{0,c}(p)-b_\omega]
\right)
\]

These confidences become diagonal weights in a matrix \(\Omega_c\). The refined support map is obtained by solving:

\[
(\Omega_c+\lambda L_c)m_c^\star
=
\Omega_c m_{0,c}
\]

The first term anchors patches that already have reliable semantic evidence. The second promotes smoothness across visually related patches.

### 5.3 Combine Both Branches and Adapt the Edit Extent

The source and target supports are normalized and combined patch by patch:

\[
S(p)
=
\max
\left\{
[\operatorname{Norm}(m_{\text{src}}^\star)]_p,
[\operatorname{Norm}(m_{\text{tar}}^\star)]_p
\right\}
\]

Using the maximum allows the mask to include both sides of an edit. For example, object replacement may require evidence for removing the original object and inserting its replacement.

A fixed mask size would not suit every instruction. A local attribute change should remain compact, while a weather or style change may need to extend across the image. PreciseEdit therefore estimates the concentration of the support map using a normalized participation ratio:

\[
e(S)
=
\frac{
\left(\sum_p S(p)\right)^2
}{
N\sum_p S(p)^2+\epsilon_e
}
\]

Small values indicate concentrated support; larger values indicate diffuse support. This concentration is mapped to a target cumulative support mass \(\rho(S)\).

The support scores are sorted, and the smallest set whose cumulative normalized mass reaches \(\rho(S)\) is selected. Its lowest score becomes an adaptive threshold \(\tau\).

Instead of producing a hard binary mask, PreciseEdit converts the threshold into a continuous gate:

\[
M(p)
=
\frac{
\operatorname{sigmoid}((S(p)-\tau)/T)
-
\operatorname{sigmoid}(-\tau/T)
}{
\operatorname{sigmoid}((1-\tau)/T)
-
\operatorname{sigmoid}(-\tau/T)
}
\]

Here, \(T\) controls the softness of the boundary. Values of \(M\) near one identify confident edit regions, while values near zero protect uncertain or non-target areas.

---

## 6. Compose the Final Latent Update

The PreciseMask is resized to the latent resolution and shared across channels. The gated transport produces an intermediate latent:

\[
\tilde{x}
=
x
+
\eta M \odot
\left(
\gamma u_{\text{SCT}}^h
\right)
\]

At this stage, two reliability mechanisms are active:

- \(\gamma\) suppresses unreliable transport directions.
- \(M\) suppresses the update outside reliable edit regions.

The method then applies a target-conditioned proximal refinement to \(\tilde{x}\), producing \(x_{\text{prox}}\). This refinement is similar in spirit to a small cleanup step: it nudges the intermediate latent toward the target-conditioned manifold.

The final latent composites the original and refined versions:

\[
x_{\text{out}}
=
(1-M)\odot x
+
M\odot x_{\text{prox}}
\]

Equivalently,

\[
x_{\text{out}}
=
x
+
\eta\gamma M^2 \odot u_{\text{SCT}}^h
+
M\odot r_{\text{prox}},
\qquad
r_{\text{prox}}=x_{\text{prox}}-\tilde{x}
\]

The quadratic masking of the primary transport is useful. Near an uncertain boundary, where the soft mask is only partially open, strong transport fades more quickly than the proximal refinement. In confident regions, where \(M\approx1\), the semantic update is largely preserved.

Finally, the frozen VAE decoder converts the latent back into an image.

---

## The Core Idea

PreciseEdit does not treat strong semantic transport as inherently dangerous. Instead, it asks two separate questions:

1. **Is this transport direction reliable?**  
   The lower-noise SCT provides a reference through cross-scale directional agreement.

2. **Should this transport act at this location?**  
   Cross-attention and self-attention provide structure-aware spatial support through PreciseMask.

Only transport that passes both checks is strongly applied. This “selective release” strategy is the central methodological contribution: preserve semantic strength where the edit is wanted, and suppress it where it could damage the source.

The result is a modular, model-agnostic editing framework that requires no inversion, no training, and no external segmentation network, while adding spatial and directional control to the otherwise undifferentiated update of a one-step generator.