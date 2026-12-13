<think>We need craft blog ~2 pages, methodology only, no results/empirical. Need convert. Need be faithful, accessible. Include diagnosis perhaps conceptual matched intervention methodology, not results. Exclude experiments/results. Focus how works. Markdown headings. Explain setup, temporal mismatch, retrieval, correction math, attention, algorithm, why temporal roles, efficiency. Avoid claims based on results. Approximately 1000-1400 words maybe 2 pages. We can mention method's design rationale without empirical eval. Need not report results. Also perhaps clarify input source latent clean xsrc0.

Need ensure final forward weight zero. Attention forcing complementary. Retrieval from first generation forward. Background anchor outside mask. We can provide equations.

Let's draft polished. Maybe title. No citations necessary. Mention training-free frozen model.

Need perhaps explain clean prediction equivalent to noise correction. Include proximal objective and derivation intuitive.

No experiments/results. Don't discuss benchmark results. Scope limitations methodological. Include pseudocode perhaps.

Let's formulate.</think>

# ReState: Correcting Diffusion State Instead of Merely Redirecting Attention

Training-free object-removal methods commonly modify a diffusion model’s self-attention so that masked regions cannot attend to the object being removed. This works reasonably well in multi-step samplers, but it can leave object-shaped ghosts when used with distilled models that generate an image in only a few denoising steps.

The reason is temporal: in a short trajectory, the model may form a recognizable object structure during its first forward pass. Attention redirection can then influence later steps, but there may be too few remaining steps to replace that already-committed structure.

**ReState** addresses this by adding a more direct intervention. It retrieves a background proposal from visible regions of the source image and explicitly moves the model’s clean prediction inside the mask toward that proposal. The correction is strongest while noise remains and disappears at the final step, when the model is allowed to synthesize detailed textures.

The key idea can be summarized as:

> Attention forcing tells the model where **not** to look; ReState tells the model what the masked region should begin to resemble.

---

## 1. Diffusion Object Removal in a Few Steps

Given:

- a source image \(x_{\text{src}}\),
- a binary removal mask \(M\),
- a text condition \(c\), and
- a frozen few-step diffusion model with noise schedule
  \[
  \sigma_T > \cdots > \sigma_0 = 0,
  \]

sampling begins with a noised source latent:

\[
z_T = E(x_{\text{src}}) + \sigma_T\epsilon,
\qquad
\epsilon \sim \mathcal N(0,I),
\]

where \(E\) is the latent encoder.

For an \(\epsilon\)-parameterized denoiser, the model predicts a clean latent at each step:

\[
\hat{x}_{0,t}
=
z_t-\sigma_t\epsilon_\theta(z_t,\sigma_t,c;A_t),
\]

where \(A_t\) denotes the attention operation used at step \(t\).

An important property is that modifying \(\hat{x}_{0,t}\) is equivalent to modifying the noise prediction consumed by the sampler. Therefore, ReState can operate in the clean-latent space regardless of the exact model parameterization.

After every sampler transition, the visible region is anchored to the source image:

\[
z_{t-1}
\leftarrow
M\odot z_{t-1}
+
(1-M)\odot\left(E(x_{\text{src}})+\sigma_{t-1}\epsilon\right).
\]

Thus, only the masked region is modified. Everything outside the mask remains tied to the original image.

---

## 2. Why Attention Forcing Can Be Too Late

Typical training-free removal methods use **object-excluding attention**. In each self-attention layer, they prevent queries from reading keys associated with masked object pixels. A hard implementation adds an attention bias:

\[
\Phi(q,s)=
\begin{cases}
-\infty, & s \in \Omega_m,\\
0, & \text{otherwise},
\end{cases}
\]

where \(\Omega_m\) is the set of masked positions.

This restricts the model’s information sources, but it does not specify what should replace the object. The model may have already inferred an object-shaped structure in its clean prediction. Redirecting attention then asks the model to reconsider that structure, which is most effective late in sampling.

ReState assigns a different role to each part of a short trajectory:

1. **Early and intermediate forwards:** inject retrieved background evidence into the masked clean prediction.
2. **Final forward:** let the model synthesize final details without forcing the prediction toward an averaged proposal.
3. **Every forward:** retain object-excluding attention as a complementary constraint.

The two mechanisms are therefore complementary rather than interchangeable. Attention forcing controls **where information may come from**, while direct correction controls **what the masked prediction should move toward**.

---

## 3. Retrieving a Background Proposal

ReState does not attempt to recover the exact hidden background. Instead, it constructs a plausible proposal by matching masked locations to visually similar visible locations.

During the **first generation forward**, the method captures an intermediate feature map:

\[
f \in \mathbb R^{h\times w\times d}.
\]

This is not an auxiliary model pass. The features are collected through a hook while the denoiser computes its first noise prediction, and that same prediction is reused for sampling.

For each masked latent position \(i\), ReState compares its feature with all unmasked positions \(j\):

\[
s_{ij}
=
\frac{f_i^\top f_j}
{\|f_i\|_2\|f_j\|_2}.
\]

Only the top fraction \(r\) of background positions is retained:

\[
N_r(i)
=
\operatorname{TopK}_{j:M_j=0}(s_{ij}),
\qquad
K=\lceil rN_{\text{bg}}\rceil.
\]

In the paper, \(r=0.01\), so only a small collection of likely correspondences is used.

The retained similarities are converted to weights with a softmax:

\[
\pi_{ij}
=
\frac{\exp(s_{ij}/\tau)}
{\sum_{k\in N_r(i)}\exp(s_{ik}/\tau)}.
\]

These weights determine a background evidence vector for position \(i\):

\[
B_i
=
\sum_{j\in N_r(i)}\pi_{ij}x_{\text{src},0,j},
\qquad
i\in\Omega_m.
\]

Here, \(x_{\text{src},0}\) is the encoded clean source latent. Consequently, \(B\) occupies the same latent space as the model’s clean prediction \(\hat{x}_{0,t}\).

This makes \(B\) a **pseudo-target**, not ground truth. It is a weighted average of visible source regions that resemble the masked location according to the diffusion model’s internal features.

---

## 4. Noise-Level-Aware State Correction

ReState moves the masked clean prediction toward \(B\) using a weight determined by the noise level:

\[
\tilde{x}_{0,t}
=
\hat{x}_{0,t}
+
\omega_t M\odot(B-\hat{x}_{0,t}),
\]

where

\[
\omega_t
=
\frac{\lambda\sigma_{t-1}^2}
{1+\lambda\sigma_{t-1}^2}.
\]

This update has a simple interpretation. At a masked location:

- \(\omega_t=0\) leaves the model prediction unchanged;
- \(\omega_t=1\) would replace it entirely with \(B\);
- intermediate values move the prediction proportionally toward the retrieved evidence.

Because \(\omega_t\) increases with \(\sigma_{t-1}^2\), the correction is stronger when substantial noise remains. At the final transition, \(\sigma_{t-1}=\sigma_0=0\), so:

\[
\omega_1=0.
\]

The final forward therefore receives no direct state correction. It can use object-excluding attention to avoid reintroducing the object while synthesizing the final image details.

### Why This Weight?

The update is the closed-form solution of a proximal objective:

\[
\tilde{x}_{0,t}
=
\arg\min_x
\frac{1}{2\sigma_{t-1}^2}
\|x-\hat{x}_{0,t}\|_2^2
+
\frac{\lambda}{2}
\|M\odot(x-B)\|_2^2.
\]

The first term asks the corrected prediction to remain close to the model’s original output. Its precision increases as the remaining noise decreases.

The second term pulls masked positions toward the retrieved background evidence, with strength controlled by \(\lambda\).

Because the objective separates over latent coordinates, its minimizer has a direct analytical form:

\[
x_i^*
=
\hat{x}_{0,t,i}
+
\frac{\lambda\sigma_{t-1}^2}
{1+\lambda\sigma_{t-1}^2}
(B_i-\hat{x}_{0,t,i})
\]

inside the mask, while positions outside the mask remain unchanged.

No gradients, inner iterations, or extra denoiser evaluations are needed.

---

## 5. Converting the Correction Back into a Denoising Step

Once the clean prediction has been corrected, ReState maps it back to the native network output. For an \(\epsilon\)-parameterized model:

\[
\epsilon_t^+
=
\frac{z_t-\tilde{x}_{0,t}}{\sigma_t}.
\]

The scheduler then advances normally:

\[
z_{t-1}
=
z_t-(\sigma_t-\sigma_{t-1})\epsilon_t^+.
\]

Finally, the visible region is re-anchored to the source latent at the next noise level.

This structure makes ReState relatively independent of the backbone. The intervention always occurs in clean-latent space, and the corrected prediction can be converted back into whichever output type the sampler expects.

---

## 6. The Complete Algorithm

In simplified form, ReState sampling looks like this:

```text
1. Encode the source image and create the initial noised latent.
2. Run the first denoising forward with object-excluding attention.
3. Capture intermediate features and retrieve background evidence B.
4. For every remaining forward:
     a. Predict the clean latent.
     b. Compute the noise-aware correction weight.
     c. Move masked clean predictions toward B.
     d. Convert the corrected prediction back to the model output.
     e. Advance the native sampler.
     f. Anchor the unmasked region to the source.
5. Decode the final latent.
```

Because the retrieval features come from the first generation forward, ReState retains the backbone’s native number of denoiser evaluations.

---

## 7. The Core Design Principle

ReState’s methodology is built around the different temporal roles of the two interventions:

- **Direct correction** supplies concrete background content while the trajectory is still flexible.
- **Attention forcing** prevents the model from reading the original object, especially during final synthesis.
- **The final forward is intentionally uncorrected**, preventing the smoothed, retrieved proposal from becoming a rigid texture copy.

In this sense, ReState is not simply another attention-based removal technique. It changes the content of the predicted state, while using attention exclusion to protect that change from the object during the remaining sampling process. The approach remains training-free, uses a frozen model, and introduces no separate retrieval network or additional denoiser pass.