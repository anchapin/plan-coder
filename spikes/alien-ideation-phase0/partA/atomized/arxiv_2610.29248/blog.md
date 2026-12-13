<think>We need produce blog 2 pages methodology only no experiments/results. Need be accurate accessible. Need maybe around 1300-1800 words. Explain starting Chord field, consistency score, optimization, solution, intuition, pipeline, limitations maybe methodological scope. Markdown headings. Exclude empirical claims. Don't mention experiments/results. Could mention example hypothetical but perhaps "imagine". Need ensure equation formatting. About 2 pages maybe 1500 words. Let's craft. No citations required, perhaps title.

Need carefully explain formula Eq1 coefficients perhaps t/(t+δ), δ/(t+δ), weird t. Use notation. Method only. Include pseudocode. Mention cleanup unchanged.

Potential issue source condition setup: source-to-target proxy. Explain.

Let's formulate clearly.

Need not include experiment settings/hyperparameter specifics? Methodology perhaps defaults can mention parameters role but likely not fixed values due exclude empirical evaluations. Could mention user-defined µ κ. Avoid empirical.

Let's deliver about 1800 words.</think>

# ER-Chord: How to Redistribute One-Step Image-Editing Energy Reliably

One-step generative models can edit an image with a single neural-network evaluation, making real-time editing possible. The challenge is spatial: the edit should affect the requested object while leaving the rest of the scene intact.

ChordEdit improves one-step editing by combining control fields estimated at two nearby noise levels. This temporal averaging makes the update more stable, but it treats every spatial location with the same mixing rule. In other words, the model does not ask whether the two endpoint estimates agree equally well across the image.

ER-Chord adds that missing step. It uses agreement between the endpoint estimates as a local reliability signal, then redistributes the editing field’s total energy toward locations where the estimates are more consistent.

The key idea is simple:

> Keep the same total amount of editing, keep each local editing direction unchanged, but allocate that editing strength more intelligently across the image.

## Starting from a Temporally Stabilized Control Field

Let \(R(x_\tau,t)\) denote the source-to-target proxy field evaluated at noise time \(t\). ChordEdit estimates this field at two nearby endpoints:

\[
R_{t-\delta}=R(x_\tau,t-\delta), \qquad R_t=R(x_\tau,t).
\]

It then combines them into a temporally stabilized control field:

\[
u_C(p)
=
\frac{t}{t+\delta}R_{t-\delta}(p)
+
\frac{\delta}{t+\delta}R_t(p),
\]

where \(p\) is a spatial location in the latent grid.

At every location, \(u_C(p)\) provides:

- a **direction**: the kind of change the transport field wants to make;
- a **magnitude**: how strongly that change should be applied.

The coefficients are shared across the image. This makes the field temporally stable, but it leaves spatial magnitude allocation largely implicit. A location where both endpoint estimates agree is handled in the same basic way as one where they disagree sharply.

ER-Chord treats this spatial magnitude allocation as a separate design problem. It retains the directions in \(u_C\) and asks how their magnitudes should be reorganized.

## Measuring Local Reliability

The first step is to compare the two endpoint fields at each spatial location.

Define the original Chord signal strength as

\[
s_p=\lVert u_C(p)\rVert_2
\]

and the endpoint disagreement as

\[
d_p=\lVert R_t(p)-R_{t-\delta}(p)\rVert_2.
\]

A large disagreement does not always mean that a location is unreliable in an absolute sense. For example, an absolute discrepancy of \(0.1\) may be substantial when the local control signal is \(0.2\), but small when the signal is \(2.0\). ER-Chord therefore normalizes disagreement relative to the local signal.

The local consistency score is

\[
c_p
=
\operatorname{clip}_{[0,1]}
\left(
\frac{s_p}
{\max\{s_p+\kappa d_p,\epsilon_c\}}
\right),
\]

where:

- \(\kappa\) controls how sensitive the score is to disagreement;
- \(\epsilon_c\) prevents division by zero.

The interpretation is straightforward:

- \(c_p\approx1\): the endpoint estimates agree strongly;
- \(c_p\approx0\): their disagreement is large relative to the local control signal.

This score measures **control-field reliability**, not semantic correctness. It does not explicitly predict a mask such as “the chair should be edited” and “the wall should not.” It only asks whether the transport estimates are stable at a particular location.

## Formulating the Redistribution

The desired redistribution should satisfy three constraints:

1. Stay close to the original Chord field.
2. Penalize placing control energy at locations with low consistency.
3. Preserve the field’s total energy exactly.

The third property is essential. Without it, source preservation could improve simply by weakening the entire edit. ER-Chord instead forces energy removed from one area to be reallocated elsewhere.

Let the original total control energy be

\[
E_C=\lVert u_C\rVert_F^2.
\]

The redistributed field \(u\) is selected by solving

\[
u_{\mathrm{ER}}
\in
\arg\min_u
\frac{1}{2}
\sum_{p\in\Omega}
\lVert u(p)-u_C(p)\rVert_2^2
+
\frac{\mu^2}{2}
\sum_{p\in\Omega}
(1-c_p)^2\lVert u(p)\rVert_2^2
\]

subject to

\[
\lVert u\rVert_F^2=E_C,
\qquad
0\leq\mu<1.
\]

The first term encourages the new field to remain close to the original transport field.

The second term assigns a larger penalty to control energy at locations with low endpoint consistency. When \(c_p=1\), that location has no inconsistency penalty. When \(c_p=0\), its control energy receives the full penalty.

The equality constraint is what makes this an **equal-energy** redistribution. The optimization cannot simply shrink the whole update. Any reduction in one region must be compensated by an increase in another.

## Why the Optimization Has a Simple Solution

Although the objective appears to couple every spatial location through one global constraint, its solution has a particularly useful structure.

Define the local penalty coefficient

\[
a_p=1+\mu(1-c_p)^2.
\]

Locations with low consistency have larger \(a_p\), meaning that placing control energy there is more expensive.

The unique solution is

\[
u_{\mathrm{ER}}(p)
=
\frac{u_C(p)}
{a_p+\eta^\star},
\]

where \(\eta^\star\) is one shared scalar. It is found by solving

\[
\sum_{p\in\Omega}
\frac{\lVert u_C(p)\rVert_2^2}
{(a_p+\eta)^2}
=
E_C.
\]

Because \(a_p+\eta^\star>0\), every multiplier is positive. Thus, ER-Chord never reverses or rotates a local control direction. It only rescales it:

\[
u_{\mathrm{ER}}(p)=m_pu_C(p),
\qquad
m_p=\frac{1}{a_p+\eta^\star}.
\]

The shared scalar \(\eta^\star\) coordinates all locations so that the total energy remains unchanged.

### Finding the Shared Scalar

Define

\[
\phi(\eta)
=
\sum_{p\in\Omega}
\frac{\lVert u_C(p)\rVert_2^2}
{(a_p+\eta)^2}
-
E_C.
\]

Over the interval \([-\mu,0]\), this function is continuous and strictly decreasing:

- at \(\eta=0\), the penalized field generally contains less than or equal to the required energy;
- at \(\eta=-\mu\), it contains at least the required energy.

Consequently, a unique root exists. It can be found with one-dimensional bisection.

For a latent tensor of size \(C\times H\times W\), \(K\) bisection iterations require approximately

\[
O(KCHW)
\]

additional computation. The procedure consists only of channel reductions and element-wise arithmetic. It reuses endpoint fields that have already been computed, so it requires no additional denoiser evaluations, training, inversion trajectory, or backpropagation.

## What the Multipliers Mean

The local multiplier \(m_p\) reveals the intended behavior:

- If two locations have equal consistency, they receive equal relative multiplicative adjustments.
- If \(c_p>c_q\), then \(m_p>m_q\) for \(\mu>0\).
- Highly consistent locations can receive an amplification.
- Low-consistency locations can receive attenuation.

However, this is not a simple pointwise rule that always suppresses one region and amplifies another. All locations are coupled through the energy constraint.

For example, it is possible for most reliable locations to receive multipliers below one. That would happen if the original Chord field already concentrated sufficient energy there. The shared scalar then compensates for the change elsewhere.

The original spatial energy share at location \(p\) is

\[
\pi_p^C=\frac{\lVert u_C(p)\rVert_2^2}{E_C}.
\]

After redistribution, it becomes

\[
\pi_p^{\mathrm{ER}}=m_p^2\pi_p^C.
\]

Thus, the method changes the spatial distribution of editing energy while preserving its total amount.

A useful special case is \(\mu=0\). In that case, no spatial reliability penalty is applied, and the solution reduces exactly to the original Chord field.

## End-to-End Workflow

For each source image, ER-Chord can be summarized as follows:

1. **Encode the source image** into the latent representation used by the generative model.
2. **Construct source-to-target proxy fields** at two nearby noise levels, \(t-\delta\) and \(t\).
3. **Temporally aggregate the endpoint fields** into the original Chord control field \(u_C\).
4. **Compute local signal magnitudes and endpoint disagreement** at every latent location.
5. **Convert disagreement into consistency scores** \(c_p\).
6. **Form local penalty coefficients** \(a_p=1+\mu(1-c_p)^2\).
7. **Find the shared scalar \(\eta^\star\)** by bisection so that total control energy is preserved.
8. **Apply spatial multipliers** to obtain \(u_{\mathrm{ER}}\).
9. **Perform the standard one-step latent update** using the redistributed field.
10. **Apply the existing target-conditioned cleanup stage**, if enabled.

Conceptually, the pipeline is:

```text
source image
    ↓
two nearby endpoint fields
    ↓
temporal Chord aggregation
    ↓
local endpoint-consistency scores
    ↓
equal-energy scalar solve
    ↓
spatially rescaled control field
    ↓
one-step latent edit
    ↓
optional cleanup
    ↓
edited image
```

## Why This Is Different from Mask-Based Editing

ER-Chord is sometimes described as reliability-guided localization, but it does not explicitly determine an editable region.

Conventional mask-based methods answer:

> “Where should the edit be allowed to occur?”

ER-Chord instead answers:

> “Given the directions already produced by the transport field, where should the available editing energy be placed?”

This distinction preserves the underlying Chord field’s local semantics. ER-Chord cannot repair an incorrect direction; it only changes the strength with which that direction is applied.

That makes the method complementary to mechanisms that alter directions or manipulate model features. Its role is narrower: reliable, energy-preserving spatial rescaling.

## The Core Idea in One Sentence

ER-Chord turns temporal endpoint agreement into a spatial reliability map, uses that map to rescale an existing one-step control field, and solves one shared scalar equation to keep the field’s total editing energy exactly constant.