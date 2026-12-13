<think>
We need craft blog ~2 pages methodology only, no experiments/results. Need clarify likely around 1200-1600 words. Markdown headings. Intuitive technical. Focus method derivation, formulas accessible. Avoid empirical claims. Could mention architecture and complexity operationally, but no measured results. Need not mention benchmark results. Ensure intuitive. Perhaps title.

Need carefully explain VP geometry, residual, tangent, endpoint, transport, correction, final formula, algorithm, limitations assumptions. Approximately 2 pages. Don't include experiments/results. Could state what method does. Include pseudocode. Equations.

Need reconcile signs: zθ = cosθ x0 + sinθ ε, dzθ/dθ = cosθ ε - sinθ x0. They define v theta alpha eps - sigma x0, at clean alpha=1 sigma=0 => eps, but dz/dθ at theta=0 = eps. Thus v is dz/dθ. gt target-source. Eq 12 a_hat=-theta gt seems odd. Wait integrate g and then -θg_t. Maybe perhaps residual convention epsilon target-source and tangent? Eq 9 v=alpha eps - sigma x0. Eq 20 gt=1/alpha(delta eps), dt=-sigma/alpha delta eps, so gt=-dt/sigma. Eq 22 update (theta/sigma - zeta) dt. If a_hat=-theta gt = theta/sigma dt yes. Fine.

Explain correction as projection in a constrained subspace with inequality only upper exposure. Lagrangian multiplier can theoretically be negative due one-sided inequality, but paper asserts zeta≥0 and formula. We follow.

Need mention source reconstruction residual preserved by xsrc + update rather than replacing with target estimate.

No experiments/results. Maybe "What it promises operationally" isn't empirical. Exclude results. Fine.

Let's draft around 1700? 2 pages ~1200. Use accessible analogy.
</think>
# One Evaluation Is Enough: Editing Images Without Traversing a Diffusion Trajectory

Diffusion-based image editors often have to do a lot of work before they can change an image.

A typical pipeline may invert the source image into noise, denoise it under a source prompt to reconstruct the original, and then denoise it again under an editing prompt. Other methods avoid inversion but still evaluate the model at several points along a trajectory, combining their predictions to obtain a stable update.

The paper introduces a stricter alternative:

> Can one shared model evaluation provide both the edit direction and a reliable estimate of its magnitude?

Its answer is **yes**, for variance-preserving one-step diffusion models. The proposed method, **Endpoint-Calibrated Transport (ECT)**, uses one noise level, evaluates the source and target prompts at that same noisy state, and constructs the final latent update in closed form.

No inversion, trajectory integration, iterative optimization, or additional model training is required.

## The core idea: one observation, two pieces of information

Let:

- \(I_{\text{src}}\) be the source image,
- \(c_{\text{src}}\) describe the source image,
- \(c_{\text{tar}}\) describe the desired edit.

A VAE encoder converts the image into a latent vector:

\[
x_{\text{src}}=\mathcal{E}(I_{\text{src}}).
\]

The goal is to produce an edited latent using a single update:

\[
x_{\text{edit}}=x_{\text{src}}+u_t.
\]

The difficult part is constructing \(u_t\).

ECT adds Gaussian noise to the source latent at a selected diffusion time \(t\):

\[
z_t=\alpha_t x_{\text{src}}+\sigma_t\epsilon,
\qquad
\epsilon\sim\mathcal{N}(0,I),
\]

where

\[
\alpha_t^2+\sigma_t^2=1.
\]

It then evaluates the same pretrained denoiser twice—once with the source prompt and once with the target prompt:

\[
\hat{\epsilon}_s=\epsilon_\phi(z_t,t,c_{\text{src}}),
\qquad
\hat{\epsilon}_e=\epsilon_\phi(z_t,t,c_{\text{tar}}).
\]

The two evaluations can be packed into one batch.

Because both predictions use the **same noisy state** \(z_t\), their difference isolates the effect of changing the text condition:

\[
R_t(z_t)=\hat{\epsilon}_e-\hat{\epsilon}_s.
\]

This residual is the editor’s raw semantic signal. ECT’s contribution is to interpret it in two complementary ways:

1. as a local **angular tangent** that can be transported toward the clean endpoint;
2. as a **clean-endpoint displacement** that can calibrate the transported update.

Neither interpretation requires another noise level.

## From a local residual to a finite-horizon transport

A prediction made at a noisy state is local: it describes what the model is doing at one point, not over the entire path to a clean image. Simply multiplying this residual by a large constant can therefore over-edit the image.

ECT handles this using the geometry of variance-preserving diffusion.

### Rewriting the VP path in angular coordinates

Instead of writing the noisy state as

\[
z_t=\alpha_t x_0+\sigma_t\epsilon,
\]

the paper defines an angle

\[
\theta_t=\operatorname{atan2}(\sigma_t,\alpha_t)
\]

and writes the same path as

\[
z_\theta=\cos\theta\,x_0+\sin\theta\,\epsilon.
\]

The clean endpoint is at \(\theta=0\), while the current noisy state is at \(\theta=\theta_t\). The remaining angular interval is therefore known analytically.

Differentiating gives the path tangent:

\[
\frac{dz_\theta}{d\theta}
=
\cos\theta\,\epsilon-\sin\theta\,x_0.
\]

For a model prediction \(\hat{\epsilon}_c\), this produces an estimated clean endpoint and angular tangent:

\[
\hat{x}_0^c
=
z_t-\frac{\sigma_t}{\alpha_t}\hat{\epsilon}_c,
\]

\[
\hat{v}_\theta^c
=
\alpha_t\hat{\epsilon}_c-\sigma_t\hat{x}_0^c.
\]

The difference between the target and source tangents is

\[
g_t=\hat{v}_\theta^e-\hat{v}_\theta^s.
\]

Conceptually, \(g_t\) is the local change in angular velocity caused by replacing the source instruction with the target instruction.

### Assuming the tangent stays fixed

Ideally, the complete edit action would be

\[
a_t^*=\int_0^{\theta_t}g(\theta)\,d\theta.
\]

But only \(g(\theta_t)\) is observed. ECT approximates the unknown residual along the remaining path by freezing it at its measured value:

\[
g(\theta)\approx g_t.
\]

This gives the **nominal angular transport**

\[
\hat{a}_t
=
\int_0^{\theta_t}g_t\,d\theta
=
-\theta_tg_t.
\]

The key benefit is that \(\theta_t\) comes directly from the diffusion schedule. The method can account for the distance still to travel without evaluating the model at another point.

This is a first-order approximation, not a claim that the local tangent remains exactly constant. The paper formalizes the approximation with a Lipschitz bound: if the true angular residual varies with Lipschitz constant \(L\), then

\[
\|a_t^*-\hat{a}_t\|_2
\leq
\frac{L\theta_t^2}{2}.
\]

If the model prediction itself has error bounded by \(\eta\), the bound gains an additional \(\theta_t\eta\) term.

## The second view: where would the edit end?

The same two predictions also estimate where each prompt would take the noisy state if denoised immediately.

For the source prompt:

\[
\hat{x}_0^s
=
z_t-\frac{\sigma_t}{\alpha_t}\hat{\epsilon}_s.
\]

For the target prompt:

\[
\hat{x}_0^e
=
z_t-\frac{\sigma_t}{\alpha_t}\hat{\epsilon}_e.
\]

Their difference is the clean endpoint displacement:

\[
d_t=\hat{x}_0^e-\hat{x}_0^s.
\]

This vector answers a different question from the tangent:

- \(g_t\) asks, **which angular direction should the edit follow?**
- \(d_t\) asks, **how far does the target endpoint appear to lie from the source endpoint?**

ECT uses the tangent to establish the nominal transport and the endpoint displacement to correct its magnitude.

## Correcting the transport with a constrained projection

Angular transport extends a local measurement over the entire remaining horizon. If the local tangent is not representative, that extrapolation may over- or undershoot the desired endpoint.

ECT therefore treats the transport as a proposal and projects it onto a set of actions whose endpoint exposure is limited.

Define the endpoint exposure of an update \(u\) as

\[
\langle d_t,u\rangle.
\]

ECT chooses the update closest to the nominal transport while enforcing an exposure budget \(b_t\):

\[
u_t^*
=
\arg\min_u
\frac{1}{2}\|u-\hat{a}_t\|_2^2
\quad
\text{subject to}
\quad
\langle d_t,u\rangle\leq b_t.
\]

Intuitively, the method wants to preserve the transport’s semantic direction, but it will pull the update back if that direction exposes the image too strongly along the endpoint-displacement axis.

The Lagrangian is

\[
\mathcal{L}(u,\zeta)
=
\frac{1}{2}\|u-\hat{a}_t\|_2^2
+
\zeta(\langle d_t,u\rangle-b_t).
\]

The resulting solution has a simple form:

\[
u_t^*
=
\hat{a}_t-\zeta d_t.
\]

Thus, the correction does not introduce a new direction. It only changes the magnitude along the existing edit axis.

If the nominal transport already satisfies the exposure constraint, no shrinkage is needed. Otherwise,

\[
\zeta
=
\frac{\langle d_t,\hat{a}_t\rangle-b_t}{\|d_t\|_2^2}.
\]

In implementation, the paper uses \(\zeta\) directly, which is equivalent to choosing the corresponding sample-dependent implicit budget.

## A surprisingly compact final formula

The shared noisy state makes the relationship between the angular tangent and endpoint displacement especially simple.

From the definitions,

\[
d_t
=
-\frac{\sigma_t}{\alpha_t}
(\hat{\epsilon}_e-\hat{\epsilon}_s),
\]

while

\[
g_t
=
\frac{1}{\alpha_t}
(\hat{\epsilon}_e-\hat{\epsilon}_s).
\]

Therefore,

\[
g_t=-\frac{1}{\sigma_t}d_t.
\]

Substituting this into the transport-and-correction expression gives the complete editor:

\[
\boxed{
x_{\text{edit}}
=
x_{\text{src}}
+
\lambda
\left(
\frac{\theta_t}{\sigma_t}-\zeta
\right)
(\hat{x}_0^e-\hat{x}_0^s)
}
\]

where:

- \(\lambda\) controls the user-facing edit strength;
- \(\theta_t/\sigma_t\) is the schedule-derived transport gain;
- \(\zeta\) controls endpoint-calibrated shrinkage.

This formula also reveals the method’s central simplification: **the tangent and endpoint displacement are collinear**. ECT changes only the magnitude of one edit axis.

The transport gain satisfies \(\theta_t/\sigma_t\geq 1\). In the frozen-tangent approximation, it replaces the angular factor \(\sin\theta_t\) with the longer-path factor \(\theta_t\).

Another useful detail is that ECT adds the update to the original latent:

\[
x_{\text{edit}}=x_{\text{src}}+u_t.
\]

It does not simply replace the source with the denoiser’s source estimate. This preserves the reconstruction residual \(x_{\text{src}}-\hat{x}_0^s\), which contains input-specific information that the denoiser may have lost.

## The complete editing procedure

The method can be summarized as follows:

1. **Encode the source image** into latent space.
2. **Choose one noise level** \(t\).
3. **Create one noisy state** \(z_t\).
4. **Evaluate the source and target prompts** at that same state in one batch.
5. **Estimate the clean endpoints** \(\hat{x}_0^s\) and \(\hat{x}_0^e\).
6. **Compute the endpoint displacement**
   \[
   d_t=\hat{x}_0^e-\hat{x}_0^s.
   \]
7. **Compute the closed-form coefficient**
   \[
   \kappa_t=\lambda\left(\frac{\theta_t}{\sigma_t}-\zeta\right).
   \]
8. **Apply one latent update**
   \[
   x_{\text{edit}}=x_{\text{src}}+\kappa_t d_t.
   \]
9. **Decode the edited latent** back into an image.

There is no numerical solver between the model prediction and the latent update.

## Why “one evaluation” is a meaningful constraint

The paper distinguishes between batching and temporal support.

It is possible to place several model evaluations in one batch, but every distinct noise level still requires the model to process another state. That increases:

- the width of the denoiser batch;
- activation traffic;
- scheduler and CPU work;
- memory pressure.

A method that uses two temporal supports and four condition-time branches can still finish with one latent update, but its final update depends on information gathered at two times.

ECT’s editing core instead has the compact structure:

| Operation | Count |
|---|---:|
| Temporal supports | 1 |
| Condition-time branches | 2 |
| Batched denoiser calls | 1 |
| Latent updates | 1 |

The two branches are necessary because both the source and target prompts must be evaluated. What ECT removes is the need to observe another point along the diffusion trajectory.

## Assumptions and limitations

ECT’s efficiency comes from reusing a single local observation in two roles. Its reliability therefore depends on the quality of that observation.

The transport stage assumes that the local angular residual is a reasonable approximation of the residual over the remaining path. The endpoint correction assumes that endpoint displacement is informative about how strongly the action should be applied. The paper’s shrinkage-risk analysis makes this second assumption explicit: under unbiased endpoint error, conservative scaling can reduce expected estimation error relative to using the unscaled endpoint difference.

The method is also specific to diffusion models with a variance-preserving, epsilon-prediction formulation. Other architectures may require an equivalent angular representation or a different derivation.

## Final takeaway

ECT reframes efficient image editing as a problem of extracting more information from a single model evaluation.

A shared-state source–target query reveals both:

1. a local angular semantic tangent;
2. a clean endpoint displacement.

The first provides a schedule-aware transport direction and magnitude. The second calibrates that transport through a closed-form constrained projection. Their algebraic relationship collapses the entire editor into one vector update:

\[
x_{\text{edit}}
=
x_{\text{src}}
+
\lambda
\left(
\frac{\theta_t}{\sigma_t}-\zeta
\right)
(\hat{x}_0^e-\hat{x}_0^s).
\]

That is the central proposal: instead of following, integrating, or repeatedly evaluating a diffusion trajectory, estimate the edit axis once and construct the update directly.