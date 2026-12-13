<think>
We need craft blog ~2 pages markdown, methodology only exclude experiments/results/empirical. Need accurately explain. Need perhaps mention no results. Technical audience. Structure intuitive. Around maybe 1500-2000 words? "2 pages" ~1200-1600. Need focus how works. We can include equations, complexity. Avoid experimental claims. Title. Explain three routes but no results. Include flow matching, mismatch adaptations, sparse topology, progressive inference, training. Ensure terminology.

Need not mention empirical evaluation. We can explain design rationale without results. Exclude results and empirical evaluations. Fine.

Let's draft ~1600 words. Ensure low-to-high direction perhaps clarity: HN queries read LN keys. Full attention LR. HR queries local and text. Parent permutation.

Potential nuance 1K branch queries do not read HR keys, so high branch cannot alter anchor. The mixed sequence includes all but sparse adjacency.

Resolution shift equation formatting. YaRN concise.

Training: frozen 1K and LoRA HR; flow velocity only. Direct and progressive.

Progressive: initial 1K prefix uses frozen editor, clean estimate via velocity, RGB resize, VAE encode, re-noise at high state, then joint remaining. Clarify not external SR final.

Let's formulate no performance metrics/results.
</think>
# FLASH: Editing Images at 2K and 4K Without Dense Attention

High-resolution image editing presents a difficult trade-off. A diffusion editor can operate on a 4K canvas, but dense attention between every target and reference token becomes increasingly expensive as the spatial token count grows. Conversely, editing at 1K and applying super-resolution afterward is more affordable, but the super-resolution model operates outside the original editing trajectory.

FLASH proposes a third design: use a **1K editing branch as a semantic anchor** while a **sparse high-resolution branch reconstructs native detail**. Both branches denoise inside the same Transformer, but they communicate through carefully restricted connections.

The central idea is simple:

> Let the low-resolution branch decide **what to change and where**, while the high-resolution branch decides **how the change looks at full resolution**.

## 1. Starting Point: Flow-Matching Image Editing

The underlying editor is a conditional flow-matching model. Given:

- a source image \(I_R\),
- an editing instruction \(c\),
- and a noisy target latent \(x_t\),

the Transformer predicts a velocity that moves the target toward a clean edited latent.

A target latent \(z_0\) is interpolated with Gaussian noise \(\epsilon\):

\[
x_t = (1-t)z_0 + t\epsilon
\]

The corresponding training target is:

\[
v^\star = \frac{dx_t}{dt} = \epsilon-z_0
\]

The model learns the conditional velocity:

\[
v_\theta(x_t,t;c,z_R)
\]

where \(z_R\) is the encoded source image. During generation, the predicted velocity is integrated from noise toward the final edited latent.

This formulation is already effective at 1K, but extending it directly to 2K or 4K creates two distinct problems:

1. The same nominal timestep may correspond to a different effective noise level at another resolution.
2. The pretrained positional encoding has never seen coordinates extending across such a large spatial grid.

FLASH addresses these mismatches before changing the attention topology.

## 2. Making a Pretrained Editor Resolution-Aware

### Resolution-dependent timestep mapping

The same raw diffusion time \(u\) is mapped differently for the 1K and high-resolution branches:

\[
s(u;\mu)=e^{\mu}u+\left(e^\mu-1\right)u
\]

The shifted value \(s\) determines both the interpolation state

\[
x_s=(1-s)z_0+s\epsilon
\]

and the timestep supplied to the Transformer.

At each step, the branches share the same raw time \(u\), but use different shifts:

\[
s_{L,k}=f(u_k;\mu_L), \qquad s_{H,k}=f(u_k;\mu_H)
\]

This keeps the two resolutions synchronized while allowing the larger grid to retain an appropriate amount of recoverable signal at each stage.

### Spatial YaRN for larger coordinates

Rotary position embeddings, or RoPE, encode spatial position through frequency-dependent rotations. Simply stretching a 1K position grid to 4K changes its phase geometry in ways that can cause semantic drift or repeated local patterns.

FLASH uses **YaRN**, a frequency-aware extension of RoPE. A target-grid coordinate \(i\) is mapped into the pretrained coordinate system as:

\[
p_i=\frac{i}{n}
\]

where \(n\) is the target-to-pretrained scale factor. Each rotary frequency is then modified according to how far its position range must be extrapolated:

\[
\tilde{\omega}_j
=
\omega_j\left[n-(n-1)\gamma_j\right]
\]

High frequencies, which are sensitive to small positional shifts, are extrapolated. Low frequencies are interpolated more aggressively. The transition is controlled by rotation-count thresholds, while non-spatial RoPE axes remain unchanged.

The result is a model that can place tokens on a larger canvas without replacing its pretrained positional system.

## 3. The Sparse Cross-Resolution Transformer

The central architectural component is a mixed-resolution token sequence:

\[
X=[T_{\text{text}},T_{LN},T_{LR},T_{HN},T_{HR}]
\]

Here:

- \(LN\): low-resolution noisy target,
- \(LR\): low-resolution source reference,
- \(HN\): high-resolution noisy target,
- \(HR\): high-resolution source reference.

Although these groups share one Transformer, they do **not** all attend to one another. FLASH defines a directed attention topology with three principal paths.

### Path 1: Full-attention 1K anchor

The low-resolution branch keeps the pretrained editor’s original global attention pattern. Its tokens can attend to text, the low-resolution noisy target, and the low-resolution source reference.

This preserves the model’s established abilities:

- interpreting the instruction,
- determining global layout,
- locating objects,
- and forming the principal edit.

Importantly, the 1K queries do not read high-resolution keys. Information from the high-resolution branch therefore cannot alter the anchor trajectory. The low-resolution edit evolves according to the behavior of the original editor.

### Path 2: Local Halo attention at high resolution

The high-resolution branch cannot attend to every source and target token, so its interaction is restricted to a local **Halo** around each spatial cell.

Suppose the high-resolution grid is \(n\) times larger along each axis than the 1K grid. Each 1K parent cell therefore contains an \(n\times n\) block of high-resolution tokens.

For a parent cell, FLASH expands that block by a Halo width \(h\) on every side. The resulting support contains:

\[
K_H=(n+2h)^2
\]

high-resolution tokens before boundary clipping. The support contains both noisy-target and source-reference tokens, allowing the model to combine:

- the high-resolution state currently being denoised,
- native source textures and boundaries,
- and neighboring context needed for continuity.

The low-resolution support radius \(R\) and high-resolution Halo width are synchronized using:

\[
h=Rn
\]

This makes their physical neighborhood approximately equivalent in the shared coordinate system. For example, with \(R=3\), the Halo width is 6 at 2K and 12 at 4K.

No user-provided edit mask is needed. The Halo is defined entirely by image geometry.

### Path 3: Spatially aligned low-to-high guidance

Local Halo attention provides target-scale context, but it does not know the global edit established by the 1K branch. FLASH closes this gap with an aligned low-to-high pathway.

Each high-resolution position \((y,x)\) is assigned to a low-resolution parent cell:

\[
\pi(y,x)=
\left(
\left\lfloor\frac{y}{n}\right\rfloor,
\left\lfloor\frac{x}{n}\right\rfloor
\right)
\]

A high-resolution noisy-target query reads a small neighborhood of low-resolution noisy-target keys around that parent cell. With Chebyshev radius \(R\), this support contains at most:

\[
K_L=(2R+1)^2
\]

low-resolution keys.

In query-key notation, the pathway is:

\[
\operatorname{Attn}_{LN\rightarrow HN}
\left(Q_{HN},K_{LN},V_{LN}\right)
\]

The high-resolution branch therefore receives the evolving 1K edit in a spatially aligned manner. A detail being synthesized in the upper-right of the 4K canvas can consult the corresponding upper-right region of the 1K trajectory.

High-resolution reference queries do not read the low-resolution reference. Instead, native source detail enters through the local Halo, while the global edit enters through the aligned noisy-target pathway.

## 4. Making Sparse Attention Efficient

A sparse mask alone does not guarantee efficient execution. If implemented conventionally, it may still allocate a dense attention matrix and simply mask unwanted entries.

FLASH therefore reorders high-resolution tokens into **window-major parent-cell groups**. Tokens belonging to the same low-resolution parent cell become contiguous. This preserves the intended topology while exposing regular neighborhoods to a compressed-sparse-row kernel.

The resulting connectivity is approximately:

| Query | Attends to |
|---|---|
| Text | Text, low-res target, low-res reference |
| Low-res target/reference | Text, low-res target, low-res reference |
| High-res target | Text, aligned low-res target neighborhood, local Halo |
| High-res reference | Text, local Halo |

The low-resolution and text rows use ordinary efficient global attention. High-resolution rows use sparse CSR attention, with explicit key-index ranges rather than a full \(S\times S\) mask.

At inference, the inverse permutation restores the canonical token order before decoding.

## 5. Training the High-Resolution Branch

The pretrained 1K editor is merged and frozen. Only the high-resolution branch is adapted, using rank-32 LoRA residuals in the attention and feed-forward projections.

During training:

1. Source and target images are encoded independently at 1K and the target resolution.
2. Independent noise is sampled for each branch.
3. Resolution-specific timestep shifts create paired low- and high-resolution states.
4. The cross-resolution Transformer processes both branches.
5. Flow-matching velocity regression is applied to the high-resolution branch only.

The objective is simply:

\[
\mathcal{L}_{FM}
=
\left\|
v_\theta^H-v_H^\star
\right\|_2^2
\]

No auxiliary cross-resolution consistency loss is required. The frozen low-resolution branch acts as the teacher-like anchor during the forward pass, while the trainable high-resolution parameters learn to use its evolving state.

## 6. Optional Progressive Low-to-High Inference

Direct inference denoises both branches for every step. FLASH also provides a training-free progressive path that avoids high-resolution computation during the earliest, high-noise stages.

Suppose the complete trajectory contains \(N\) steps and the transition occurs after step \(K\).

### Phase 1: Low-resolution prefix

The first \(K\) steps use only the frozen 1K editor. During this phase, the model establishes the global transformation and rough layout without paying the cost of a 2K or 4K update.

### Phase 2: Lift the clean estimate

At the transition, the low-resolution state and its predicted velocity are converted into an approximate clean latent:

\[
\hat{x}_{0,L}^K=x_L^K-s_{L,K}v_{\theta,L}^K
\]

This estimate is decoded into RGB and resized to the target resolution:

\[
\hat{I}_L^K=D_{\text{VAE}}(\hat{x}_{0,L}^K)
\]

\[
\tilde{I}_H^K=R_{\text{RGB}}(\hat{I}_L^K)
\]

It is then re-encoded by the VAE:

\[
\hat{x}_{0,H}^K=E_{\text{VAE}}(\tilde{I}_H^K)
\]

and re-noised to the high-resolution state paired with step \(K\):

\[
x_H^K=(1-s_{H,K})\hat{x}_{0,H}^K+s_{H,K}\epsilon_H
\]

### Phase 3: Joint refinement

The remaining \(N-K\) steps use the full cross-resolution Transformer. The low-resolution branch continues evolving, the high-resolution branch refines the lifted image, and the aligned guidance path keeps them synchronized.

This is not an external super-resolution cascade. The RGB resize only initializes the high-resolution diffusion state. Final refinement still occurs inside the editor and remains conditioned on the instruction, source image, and evolving low-resolution edit.

The transition index \(K\) provides a continuous efficiency control: larger prefixes replace more expensive high-resolution updates with 1K-only updates, while smaller prefixes leave more steps for native-resolution refinement.

## 7. Why This Design Matters

FLASH separates high-resolution editing into three functional roles:

- **The 1K anchor** preserves instruction understanding and global editing behavior.
- **The sparse high-resolution branch** restores native texture, thin boundaries, and local structure.
- **The aligned low-to-high pathway** transfers the evolving edit without requiring dense cross-resolution interaction.

Resolution-aware timesteps and YaRN make the pretrained editor compatible with larger grids. Parent-cell permutations and CSR kernels make the restricted attention topology practical. Progressive inference further avoids spending high-resolution computation before the global edit has taken shape.

The broader lesson is that high-resolution editing does not necessarily require every token to communicate with every other token. A carefully structured hierarchy—global semantics at 1K, local detail at the target resolution, and sparse aligned guidance between them—can preserve the intended editing trajectory while keeping the model computationally tractable.