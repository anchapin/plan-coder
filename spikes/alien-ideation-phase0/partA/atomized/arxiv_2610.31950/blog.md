<think>We need craft ~2 pages methodology only. Need be careful notation alpha inversion. Need mention no experiments/results. Blog accessible technical. Markdown headings. Approximately maybe 1300-1600 words. Need avoid empirical evaluations, results. Explain central problem, inputs, architecture, training, inference. Clarify one adapter training single region but multi inference.

Need perhaps note paper future date irrelevant. Don't mention results. Main insight. Technical but accessible. Equations selectively.

Let's draft about 1400 words. Ensure methodology only. Title. No experiments/results sections. Focus how. We can state motivations conceptual without claims evaluation. "Why two ingredients needed". Include algorithm overview. Maybe boxes and masks. Explain token partition. Regional LoRA formula. Attention regimes and schedule. Training objective. Multi-region inference. Limitations? Methodology only, perhaps "design consequences." Exclude empirical claims.

Need ensure exact attention details: text stream Tn only itself under disentanglement, Ln Cn etc. Background queries all. Harmonization subject image tokens read all visual tokens, text block? Figure caption says subject image tokens additionally read all visual; instructions remain bound. Training reference neutral instruction and adapted actual, same routing. Velocity detached. Masked normalized L2 over target tokens. Alpha semantics: alpha 1 neutral, 0 nominal, negative stronger/extrapolate. In Regional LoRA coefficient λ equals alpha; thus training at alpha=1 suppression to neutral. At inference 0 nominal adapter contribution? Need conceptual nuance. The adapter is trained to transform nominal edit output to neutral at alpha 1. Then scaling residual by alpha and inference? How nominal achieved alpha 0 perhaps base model? Wait LoRA residual with λ=0 yields base projection, not nominal instruction edit? In standard SliderEdit maybe adapter trained direction and scaling. Paper says α=0 applies nominal edit, α=1 leaves unedited. They call suppression. How if LoRA scaling 0 = frozen projection? Frozen Flux model itself with real instruction predicts edit, so yes base projection plus real instruction = nominal edit. Alpha=1 adapter suppresses instruction difference. Negative extrapolate. At training vadapt uses adapter λ from α=1, matches neutral ref. Great.

At inference controls different signs maybe alpha 0 full base instruction, alpha1 suppress, negative amplify. Regional gate at training alpha 1, but inference alpha other scales residual relative to trained suppression direction? Fine.

Potential issue "one low-rank adapter, one subject at a time". shared adapter. Mention trainable only LoRA.</think>

# LOCI: How to Control Multiple Image Edits Independently

Instruction-based image editors usually struggle with one specific limitation: they can understand **what** to change, but not precisely **where** or **how strongly** to change it.

Imagine an image containing two people. You might want to make one person look older while turning the other into a cartoon character—and ideally control those changes independently. Existing approaches generally separate these capabilities:

- Text-based editing provides a continuous strength control, but language alone cannot reliably distinguish between visually similar subjects.
- Mask- or attention-based editing identifies the correct subject, but usually applies the edit at a single fixed strength.
- Multi-subject systems may edit several regions, but they do not necessarily provide a separate slider for each one.

LOCI, short for **Localized Continuous Control for Multi-Subject Image Editing**, combines three ideas:

1. Explicit spatial annotations identify each subject.
2. A **Regional LoRA** assigns every subject its own continuous edit strength.
3. **Instance-disentangled attention** keeps one subject’s instruction from affecting another.

This post focuses on how the system works.

---

## 1. The Editing Request

LOCI begins with a source image \(I\), one or more regions, and a separate instruction for each region:

\[
\{(e_n, M_n)\}_{n=1}^{N}
\]

Here:

- \(e_n\) describes the desired edit for subject \(n\).
- \(M_n\) is a binary spatial mask identifying that subject.
- Each subject also receives a control value \(\alpha_n\).

The spatial annotation may be supplied as either a segmentation mask or a bounding box. A bounding box is converted into a rectangular mask, while the original box is retained for attention routing. For a mask, LOCI computes its enclosing box automatically.

The control uses an intentionally “suppressive” scale:

- \(\alpha_n = 1\): the edit is suppressed, so the subject remains unchanged.
- \(\alpha_n = 0\): the nominal edit is applied.
- \(\alpha_n < 0\): the edit is extrapolated beyond its nominal strength.

Thus, decreasing \(\alpha_n\) strengthens the edit. Each subject has its own value, allowing LOCI to age one person, alter another, and leave the background alone within a single editing pass.

---

## 2. Organizing the Image into Subject-Specific Token Groups

LOCI is built on the frozen **FLUX.1-Kontext** multimodal diffusion transformer. Its input sequence contains three kinds of tokens:

\[
Z = Z_{\text{text}} \parallel Z_{\text{target}} \parallel Z_{\text{context}}
\]

- **Text tokens** contain the edit instructions.
- **Target tokens** represent the latent image being generated.
- **Context tokens** contain a fixed encoding of the source image.

LOCI reorganizes these tokens into a subject-aware partition.

For subject \(n\), define:

- \(T_n\): tokens encoding its instruction.
- \(L_n\): target-image tokens inside its region.
- \(C_n\): source-context tokens inside its region.

All remaining target and context tokens form background groups \(L_u\) and \(C_u\). Conceptually, the complete sequence is organized as:

\[
T_1, \ldots, T_N,\quad
L_u, L_1, \ldots, L_N,\quad
C_u, C_1, \ldots, C_N
\]

This partition is the foundation for both regional strength control and attention routing. It gives every subject an explicit, separate path through the model.

---

## 3. Regional LoRA: Turning One Slider into Many

LoRA, or Low-Rank Adaptation, adds a small trainable update to a frozen neural-network projection:

\[
y = Wx + \beta \Delta Wx
\]

where:

- \(W\) is the original frozen weight matrix.
- \(\Delta W\) is a low-rank learned update.
- \(\beta\) is a scalar coefficient controlling the update.

The usefulness of LoRA here is its linearity. Setting \(\beta=0\) removes the adapter’s contribution, while setting it to 1 applies the learned residual in full.

However, a conventional LoRA uses the same coefficient for every token. LOCI replaces that scalar with a vector:

\[
\lambda \in \mathbb{R}^{|Z|}
\]

Each token receives its own coefficient:

\[
y_j = Wx_j + \lambda_j \Delta Wx_j
\]

### Projecting masks onto the token grid

Image masks live in pixel space, while the transformer operates on latent tokens. LOCI projects each mask onto the token grid using:

\[
G_n(j) = \max_{p \in c(j)} M_n(p)
\]

Here, \(c(j)\) is the set of source pixels represented by token \(j\). The gate is active if any pixel in the token’s cell belongs to the subject’s mask. Taking the maximum preserves thin structures, although it can slightly enlarge a boundary by one token.

The token coefficient is then assigned as follows:

- Instruction tokens \(T_n\) receive \(\alpha_n\).
- Target and context tokens inside subject \(n\)’s region receive \(\alpha_n\).
- Background tokens receive zero.
- If projected regions overlap, the token receives the largest active \(\alpha_n\), corresponding to the least aggressive edit among the overlapping subjects.

This means one Regional LoRA can modulate three connected token groups at once:

1. The instruction associated with a subject.
2. The latent region being generated.
3. The corresponding source-image context.

The LoRA matrices remain shared. Only the spatial scaling vector changes.

---

## 4. Why Attention Routing Is Also Necessary

Regional LoRA controls **where the adapter writes**, but it does not fully control **where the written effect can travel**.

Transformer attention allows one token to influence many others. An edit written into one subject’s region could therefore spread into neighboring regions or the background.

LOCI therefore uses **Instance-Disentangled Attention**, or IDAttn. It modifies the attention softmax with an additive mask:

\[
\operatorname{Attention}(Q,K,V,\Omega)
=
\operatorname{softmax}
\left(
\frac{QK^\top}{\sqrt d}+\Omega
\right)V
\]

Entries of \(\Omega\) are either \(0\), allowing attention, or \(-\infty\), blocking it.

LOCI uses two complementary attention regimes.

### Disentanglement regime

In this regime, the tokens of subject \(n\)—its instruction \(T_n\), target region \(L_n\), and context region \(C_n\)—may attend only to one another.

This prevents:

- Subject 1 from reading Subject 2’s instruction.
- Subject 1’s target tokens from borrowing features directly from Subject 2.
- A subject instruction from affecting unrelated regions.

Background queries remain more flexible: they may read target and context tokens needed to preserve the wider scene.

### Harmonization regime

Completely separating regions can also remove information needed for visual consistency, such as shared lighting, shadows, and background context.

In the harmonization regime, a subject’s image tokens may read all visual target and context tokens. Its **instruction token remains bound to its own subject**, so widening visual access does not mix instructions.

LOCI applies:

- Harmonization in the outer transformer blocks.
- Disentanglement in the middle blocks.

The same attention schedule is used during training and inference.

Together, the two components address different failure modes:

- **Regional LoRA** provides graded, subject-specific strength.
- **IDAttn** prevents that edit from being carried to other subjects.

---

## 5. Training a Shared Adapter Without Edited Training Images

LOCI does not require paired images showing the desired edit. Instead, it uses the frozen editor as its own supervisor.

For a training example containing:

- A source image \(I\).
- An instruction \(e\).
- A region \(M\),

the frozen editor is run in two ways:

1. With the real instruction \(e\), producing the nominal edited velocity.
2. With a neutral instruction—essentially “keep the image the same”—producing a reference velocity.

The goal is to train the adapter so that, at \(\alpha=1\), it suppresses the difference caused by the real instruction. The neutral prediction becomes the target.

### Matching training and inference routing

Both passes use the same:

- Source encoding.
- Noised target latent.
- Sampled noise level.
- Region mask.
- Token layout.
- IDAttn schedule.

Only the instruction conditioning and adapter state differ.

This routing-matched design is important. If the reference prediction used unrestricted attention while the adapted prediction used IDAttn, the adapter would learn to perform two tasks simultaneously:

1. Suppress the instruction’s effect.
2. Compensate for the difference between ordinary and disentangled attention.

Those two effects would then be rescaled together at inference. Using the same routing isolates the edit-suppression behavior.

### Masked training objective

The loss is applied only to target tokens inside the annotated region. For masked target tokens \(m_j\), it compares the adapted and reference velocity predictions:

\[
\mathcal{L}
=
\frac{
\sum_j m_j
\left\|
v_{\text{adapt},j}-v_{\text{ref},j}
\right\|_2^2
}{
\sum_j m_j
}
\]

Only the LoRA parameters are updated; the underlying editor remains frozen.

---

## 6. Multi-Subject Inference

Although the adapter is trained on one subject at a time, inference can instantiate controls for any number of subjects.

For each subject \(n\), LOCI:

1. Places its instruction in a dedicated text block \(T_n\).
2. Computes the token-space gate \(G_n\).
3. Assigns \(\alpha_n\) to its instruction and regional image tokens.
4. Applies the shared LoRA using the assembled token-wise vector \(\lambda\).
5. Routes attention according to the same disentanglement and harmonization schedule used in training.

All controls are applied throughout the denoising trajectory, so the edit strengths can differ in magnitude and sign. One subject can remain neutral while another receives a moderate edit, and a third can be pushed beyond the nominal instruction strength.

Because instruction blocks remain isolated by IDAttn, adding a new subject does not require retraining the adapter for that particular subject count.

---

## The Core Idea

LOCI’s central insight is that continuous regional editing requires more than inserting a numeric control into a prompt.

A usable slider must satisfy two conditions:

1. Its effect must remain inside the designated region.
2. Changing one region’s slider must not substantially alter another region.

Regional LoRA supplies the continuous scaling mechanism, while instance-disentangled attention supplies spatial isolation. Training the adapter under that same attention routing ensures that the learned edit directions are local rather than spatially entangled.

The result is a unified editing interface: specify each subject with a region and instruction, assign it an independent strength, and generate all requested edits in one pass.