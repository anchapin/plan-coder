<think>Let me write a technical blog post synthesizing the three atoms into a unified methodology.

Core unified idea: a training-free pipeline that merges multiple specialized capabilities into one model, where each capability includes both a task behavior and a style transformation; disentangled latent space via orthogonal projection and masking; merged with task-vector surgery; optimized with adaptive stochastic optimizer with momentum/clipping.

Wait — need to be careful: constraint says use only info from super-atoms. So the atoms: (1) style transfer with disentangled latent representations, orthogonal projection, lexical masking, dual-loss; (2) training-free merging with task vectors, magnitude masking, sign consensus, orthogonal rescaling; (3) stochastic optimization with momentum, adaptive variance, clipping, curvature approximations.

A coherent methodology: "Compose-and-Control" — build a single model with multi-capability via task-vector surgery, where the content/style separation is done in latent space of the merged model; then fine-tune (or train) with dual loss using the robust optimizer.

But atom 2 is training-free merging; atom 3 is about training. These can interact: the optimizer is used in the phase where style adapters are trained while the merged backbone is frozen (so merged knowledge isn't destroyed), or the merged weights are used as initialization and then trained with adaptive optimizer to avoid interference. Also mention: the optimizer's momentum/variance scaling decouples step size from gradient magnitude, mirroring how merging rescales task vectors to occupy nearly orthogonal subspaces — i.e., the same "orthogonality/decorrelation" principle in weight space and update space.

Let me construct a methodology:

Problem: Organizations want one model that does many things (multiple specialized tasks) and can shift output style on demand, without parallel data, without multi-task joint training cost, and without catastrophic interference / oscillation.

Approach in three stages:
Stage A: Capability acquisition — fine-tune each specialized expert on its own objective (style-shifting, task-specific). Extract task vectors = fine-tuned − base weights.
Stage B: Training-free fusion via parameter surgery: magnitude masking of low-magnitude redundant params, sign consensus among conflicting updates, orthogonal rescaling of task vectors. 
Stage C: Controllable generation with disentangled latent representation: encoder produces latent code; split into content subspace and style subspace; orthogonal projection removes style components from content code; lexical masking hides style-bearing tokens; dual loss (content reconstruction + style classification/adversarial) trains the separation; decoder regenerates in target style, conditioned on injected style vector.

Then optimizer: adaptive optimizer with momentum buffers, second-moment variance tracking, gradient clipping, curvature approximation — used to train the style-control modules (and any subsequent joint training) so that the merged model is not disturbed and stable.

Interaction narrative:
- Orthogonality theme across all three: latent space orthogonal projection (atom 1), task vector near-orthogonal rescaling (atom 2), and curvature-conditioned preconditioning that damps steep directions (atom 3).
- Decoupling theme: content vs style in latent space ↔ task vectors isolating knowledge so merging doesn't cancel.
- Momentum as temporal smoothing ≈ merging multiple updates: reduce noise/interference.

The dual loss balances content reconstruction vs style shifting: content fidelity + style target, weighting to avoid style loss destroying content.

Also explain why training-free merging is used: avoid gradient conflicts of multi-objective joint training, avoid parallel data requirement; merging then style-control training only touches small adapter params (so merged knowledge preserved) — freezing merged backbone means optimizer's safeguards prevent catastrophic forgetting.

Also the style system works without direct parallel training data: because style is transferred by manipulating latent code and lexical masking, style labels/small sets suffice.

Let me also add details on mechanisms concretely:

Latent disentanglement: encoder E → z. Content code z_c = P z where P is an orthogonal projection matrix onto content subspace; style code z_s = (I − P) z. Orthogonal projection guarantees P z ⟂ (I−P)z, so shifting style direction doesn't move content coordinates. Lexical masking: mask/mask-span style-bearing tokens (function words, tone cues) before encoding or in decoder input, so style cues aren't carried into the content channel. Dual loss: L = L_content (reconstruct original from z_c) + λ L_style (predict/verify target style from z_s or generated output). Generation: shift z_s by a learned/derived offset toward target style, decode.

Merging: Δθ_i = θ_i − θ_base. Mask: |Δθ| below threshold → zero (redundant low-magnitude params). Sign consensus: for parameters where signs conflict across task vectors, take sign of summed/majority update and keep only agreeing components. Orthogonal rescaling: rescale Δθ_i so ||Δθ_i|| and inner products with other task vectors are reduced → near-orthogonal task subspaces. Merge: θ_merged = θ_base + Σ α_i Δθ_i (post-processed).

Optimizer: m_t = βm_{t-1} + (1−β) g_t; v_t = ρ v_{t-1} + (1−ρ) g_t²; update scaled by m̂/(√v̂+ε), plus clipping of ||g_t||, plus curvature approximation (e.g., low-rank estimate of Hessian) that damps steep high-curvature directions — step size decoupled from instantaneous gradient magnitude, momentum filters sampling noise, accelerates flat regions.

Also mention gradient clipping helps because merged model's multi-objective updates can produce larger conflicting gradients; and since the backbone is frozen during stage C, only adapters update, keeping interference low.

Key mechanisms section with subsections. Why it works section: 4 reasons — algebra of isolation, orthogonality as common principle, noise filtering, no parallel data / no joint training cost.

Constraint: don't invent specific method names. So I can name the methodology generically... The requirement says "Do not invent specific method names" — probably refers to citing existing methods (like CLIP, etc.). I'll give the framework a descriptive title like "Merged-and-Modulated" hmm. Safer: "A Unified Pipeline: Surgical Merging with Disentangled Style Control" — descriptive, not a claimed method name of an existing paper. I'll phrase as "the framework" rather than a proper name. Title: "One Model, Many Styles: Training-Free Capability Merging with Disentangled Style Control and Adaptive Optimization". Fine.

Length ~2 pages, ~1200-1500 words. Markdown.

Write it.</think>

# One Model, Many Styles: Surgical Capability Merging with Disentangled Style Control

## The problem

Modern language systems are asked to do two things at once. They must carry *multiple* specialized competencies — sentiment analysis, summarization, domain adaptation, task-specific reasoning — and they must *shift* the surface form of their output, changing tone, emotion, or formality while leaving every fact intact.

The obvious solutions each fail in a different way. Multi-objective joint training is expensive: every task competes for the same gradient budget, updates interfere, and conflicting objectives produce oscillatory, unstable training. Parallel corpora for style-shifted versions of each task are usually unavailable. And naive weight averaging of separately fine-tuned experts silently destroys capabilities, because the two experts' updates partially cancel: one model's push toward "formal" directly opposes another's push toward "concise."

We want a single model that holds all capabilities, can be re-styled on demand, and was never trained on the cross-product of tasks × styles. The methodology below does this by combining three ideas into one pipeline: **surgical weight-space merging** for capability accumulation, **latent-space disentanglement** for controllable style, and **curvature-aware stochastic optimization** for stable training of the control layer. The thread running through all three is *isolation by orthogonality* — separating things that should not interfere, in latent space, in parameter space, and in update space.

## The approach, step by step

### Step 1 — Acquire isolated experts

Start from a shared base model θ₀ and fine-tune one specialist per capability, each on its own single-objective data. Crucially, the specialists are trained independently, so no gradient ever has to reconcile two objectives at once. This is what makes the pipeline cheap: the expensive work is embarrassingly parallel and un-contested.

Each expert contributes a **task vector**

Δθᵢ = θᵢ − θ₀,

the directional difference between its fine-tuned and base weights. Because θ₀ is common, the difference is small and structured: it contains only what the specialist learned, not a re-encoding of general language ability.

### Step 2 — Merge surgically, not by averaging

The merged model is θ_base + Σ αᵢ Δθᵢ, but the task vectors are not merged in their raw form. Plain summation suffers **parameter interference**: where two specialists moved the same weight in opposite directions, the updates cancel, and where they moved it in the same direction with unrelated purposes, they compound into noise. Averaging produces a model that is nominally multi-capability and practically degraded.

Three algebraic interventions repair this:

**Magnitude masking.** Within each task vector, entries whose magnitude falls below a threshold are treated as redundant — noise acquired during fine-tuning rather than learned signal — and are zeroed out. Only the load-bearing parameter changes survive into the merge.

**Sign consensus.** Where task vectors disagree on the sign of a coordinate, the conflicting components are not summed. Instead, agreement is enforced: only coordinates on which the relevant updates agree (or where a majority consensus exists) are retained, and conflicting entries are dropped or resolved to the consensus sign. This converts "averaging" into "agreement filtering," so that opposing objectives stop annihilating one another.

**Orthogonal rescaling.** Finally, each surviving task vector is rescaled so that the set of task vectors occupies nearly mutually orthogonal subspaces — inner products between distinct task directions are driven toward zero while preserving each vector's own functional content. Near-orthogonal task subspaces cannot cancel each other, so each specialist's behavior survives the merge intact.

The result is a single architecture that is simultaneously a competent version of every expert, obtained with **no gradient computation at all**: this is a training-free fusion.

### Step 3 — Build the style-control layer on the merged model

Capability is not the same as control. The merged model can *do* many things, but we still need to steer *how* it says them. To do that without parallel style-shifted data, we separate representation itself.

An encoder maps text to a latent code z. Instead of using z directly, we decompose it:

- **Content code**: z_c = P z, where P is an **orthogonal projection** onto a learned content subspace.
- **Style code**: z_s = (I − P) z, the complementary component.

Because P and (I − P) are orthogonal projectors, z_c ⟂ z_s by construction. This is the same orthogonality principle used in Step 2, now in representation space: a shift applied to the style coordinates mathematically cannot move the content coordinates. Changing tone cannot perturb facts, because the facts live in a subspace the style vector does not touch.

**Lexical masking** complements the geometric separation. Style-bearing surface tokens — interjections, hedges, intensifiers, function-word patterns that carry register — are masked before encoding, or their contribution suppressed, so they do not leak into the content channel. What remains in z_c is propositional content; what remains in z_s is the stylistic residue.

The separation is trained with a **dual loss**: a content-reconstruction term (decode from z_c and reconstruct the original meaning) plus a style term (the generated output must exhibit the target register, and/or z_s must be predictive of style while being uninformative about content). The two terms are weighted so that style aggressiveness cannot be bought by sacrificing factual fidelity — the balance point is the whole point of the design.

**Generation** then becomes a three-step operation: encode, shift the style component toward the requested target (learned style embeddings or a directional offset in style space), decode. The content component is passed through untouched, so the output says the same thing in the new voice.

### Step 4 — Train the control layer with a geometry-aware optimizer

Step 3 is the only stage that requires gradient descent, and it is where the third mechanism enters. The merged backbone from Step 2 is **frozen** during style-control training; only the projection, the masking behavior, and the style embeddings are updated. Freezing matters because it means the carefully negotiated parameter-space coexistence from Step 2 cannot be eroded by a new objective — and it shrinks the trainable surface to a small, well-conditioned one.

On that small surface, plain SGD is still a poor choice. The loss is non-convex and heterogeneous: some directions are steep and high-curvature, others are flat and slow, and the minibatch gradients are noisy because text data is sampled stochastically. A single learning rate must compromise between the two geometries and ends up either jittering in sharp valleys or crawling across flat ones.

Our optimizer combines:

- **Momentum buffers**, which temporally smooth gradients and let a consistent direction accumulate through noisy minibatches, filtering stochastic sampling noise rather than chasing it.
- **Adaptive variance tracking** (a running second-moment estimate of gradient scale), which normalizes per-coordinate step sizes so that rarely-updated coordinates are not systematically under-stepped.
- **Gradient clipping**, which bounds the influence of any single anomalous minibatch — important precisely because a merged model has many objectives' worth of structure packed into its weights and is more prone to producing occasional large conflicting gradients.
- **Curvature approximations**, which estimate local steepness and pre-damp updates along high-curvature directions.

The key property is that the **effective step size is decoupled from the instantaneous gradient magnitude**. Because the update is rescaled by historical gradient statistics and structural estimates rather than by the raw current signal, steep high-curvature directions get damped, oscillations are suppressed, and flat regions still receive large, well-directed steps. Training converges stably even though the landscape is neither convex nor isotropic.

## Why the pieces fit together

**One principle, three spaces.** Orthogonality is the design invariant. In representation space it guarantees that style edits cannot alter content. In parameter space it guarantees that merged task vectors coexist rather than cancel. In update space, curvature-aware preconditioning and momentum restore the same effective separation between directions that should move independently and directions that should move together.

**Isolation before optimization.** The order of the pipeline is deliberate. Merging first means no objective ever had to be jointly optimized, which is exactly the multi-objective gradient conflict we wanted to avoid. Freezing the merged model means the style objective cannot retroactively damage the merged capabilities. The optimizer's safeguards exist because even the small control layer sits on top of a model whose loss geometry is complicated — the merge has given us a multi-capability model, and the optimizer is what keeps subsequent training from being its undoing.

**No parallel data required.** Style control comes from *geometry plus masking*, not from having seen (content, target-style) pairs. The style direction in latent space can be estimated from a modest amount of style-labeled text, and the projection ensures that whatever the direction does, it does not to the facts. Capability comes from merging, not from joint training. The two data-hungry burdens of the naive approach are each handled by the mechanism that can handle them.

**What the final system gives.** A single model that performs every specialist's task, and can be re-styled at inference time — shifting tone, emotion, or formality — while preserving factual integrity and grammatical fluency. It was assembled without a single multi-objective gradient step, without parallel style-shifted corpora, and without the computational cost of training one model per capability. The pieces are complementary by construction: merging solves the capability-accumulation problem, disentanglement solves the control problem, and adaptive optimization keeps the training of the control layer stable on top of the merged result.