<think>We need answer blog ~2 pages methodology only, exclude experiments/results/evaluations. Need maybe 1200-1600 words. Include headings. Explain intuitive. No mention empirical. Need accurately cover formula typo in paper tail GPD expression? We can avoid exact score formula perhaps methodology. Need methodology only. Focus three modules, theoretical assumptions, UQ, complexity. "How it works". Approximately 2 pages. Markdown.

We should not refer to experiments/results. Could mention framework special case ordinary IS—not empirical. Paper future date irrelevant. Need perhaps title.

Need explain key insight Rao-Blackwell, invariance theorem, p_w = w q_w. Score-informed tail. Regression and likelihood adaptation. Quadrature. UQ. Assumptions/limitations. Roughly 1400 words.

Let's draft coherent.

Ensure distinguish p/q normalized: importance ratio should p/q. In abstract text formatting omitted fraction, but yes. p_w under target = w q_w because under q W=p/q and target weighted q*w: transformation density p_W(w)=q_W(w) E_q[1(W=w)w]=w q_w. Fine.

Score s formula. Maybe explain local score of marginal weight:
∇ log q_w(w) = E_q[s(θ)|r(θ)=w]
s = ∇r·∇log q / ||∇r||² + div(∇r/||∇r||²)
This is methodological and technical audience. Include perhaps.

Bulk DPM truncated normals, GPD tail, threshold M min(3 sqrtS, .2S), w0 ordered. In paper algorithm GPD q(w-w0) perhaps formula q_k,tau GPD(w-w0), while section model says density q(w)>w0 with expression. Generic enough.

Regression conditional invariance. GP log weight. For binary Bernoulli.

Quadrature normalized vs unnormalized.

UQ posterior draws.

Complexity.

Limitations are methodology constraints, not results. Don't include "results". Fine.

Let's produce around 1700? 2 pages likely 1200. Desired 5.</think>

# Post-Stratified Importance Sampling: Turning Weights into a One-Dimensional Modeling Problem

Importance sampling is one of statistical computing’s most useful tools. It lets us estimate an expectation under a target distribution using samples from an easier proposal distribution:

\[
\mu = E_p[h(\theta)] = \int h(\theta)p(\theta)\,d\theta.
\]

Drawing directly from \(p\) may be difficult, so instead we generate

\[
\theta_1,\ldots,\theta_S \sim q(\theta)
\]

and reweight each sample using the importance weight

\[
w(\theta)=\frac{p(\theta)}{q(\theta)}.
\]

The usual estimator is simply a weighted average:

\[
\hat\mu_{\mathrm{IS}}
= \frac{1}{S}\sum_{s=1}^S w_s h(\theta_s),
\]

or a self-normalized version when the normalizing constants are unknown.

The problem is that this average can be extremely sensitive to a few large weights. If the weights are heavy-tailed, the estimator may have infinite variance, and the usual empirical standard error can be unreliable.

Post-stratified importance sampling, or **PIS**, offers a different way to use the same proposal sample. Instead of treating each weight and outcome as an isolated contribution, PIS turns the calculation into two linked **one-dimensional** problems:

1. Model the conditional mean of the outcome given the weight.
2. Model the distribution of the weights themselves.

The key is to perform the reweighting after reducing the high-dimensional parameter space to the scalar weight space.

## 1. The Core Idea: Condition on the Importance Ratio

Let

\[
W = w(\Theta),
\]

where \(\Theta\sim p\), and define

\[
m(w)=E_p[h(\Theta)\mid W=w].
\]

The law of total expectation gives

\[
E_p[h(\Theta)]
= E_p[E_p[h(\Theta)\mid W]]
= \int_0^\infty m(w)p_w(w)\,dw,
\]

where \(p_w\) is the marginal density of the importance ratio under the target distribution.

This identity is the foundation of PIS. Rather than directly averaging \(w h(\theta)\) in the original \(d\)-dimensional parameter space, we:

- replace \(h(\theta)\) with its conditional expectation \(m(w)\), and
- average that function over the marginal distribution of \(w\).

In survey-sampling language, this resembles multilevel regression and poststratification. Survey respondents are grouped into strata, a regression model estimates outcomes within each stratum, and those estimates are combined according to known population proportions. PIS performs the analogous operation continuously, using the importance ratio as the poststratification variable.

### Why proposal samples can train the conditional model

A useful property makes this possible. For a full-support target \(p\) and proposal \(q\),

\[
E_p[h(\Theta)\mid W=w]
=
E_q[h(\Theta)\mid W=w].
\]

Thus, although the proposal draws do not come from the target distribution, their conditional mean can be learned without importance weighting. The observed pairs

\[
(w_s,h(\theta_s))
\]

can be used directly to fit a regression model for \(m(w)\).

More generally, if a conditioning variable \(T(\Theta)\) has this same conditional-invariance property, it must determine the importance ratio: \(W=\alpha(T)\) almost surely. The importance ratio is therefore the coarsest available scalar condition under which this invariance holds.

## 2. Step One: Estimate the Conditional Mean with Regression

The first PIS component is a regression model:

\[
h(\theta_s) \sim m(w_s)+\epsilon_s.
\]

The paper recommends a **one-dimensional Gaussian process regression**, because it is flexible, regularized, and naturally provides uncertainty estimates.

A simple model might use

\[
m(w)\sim \mathcal{GP}(0,K(w,w')),
\]

with a squared-exponential kernel,

\[
K(w,w')
=
\tau^2
\exp\left(-\frac{|w-w'|^2}{\rho^2}\right).
\]

Several implementation choices are possible:

- A Gaussian likelihood fits continuous outcomes.
- A Bernoulli-likelihood GP fits binary outcomes by estimating  
  \(\Pr(h(\theta)=1\mid w)\).
- Heteroskedastic residual variance can be modeled as a function of \(w\).
- The GP can operate on a transformation \(\psi(w)\), such as \(\log w\), when the raw weight scale is numerically awkward.

This regression is the step that pools information across samples. Classical importance weighting effectively predicts \(m(w_i)\) with the single observation \(h(\theta_i)\). PIS instead learns a smoothed conditional-mean function from all proposal draws.

That distinction matters conceptually: the estimator no longer asks, “What was the outcome at this particular high-weight draw?” Instead, it asks, “What is the average outcome among target-distribution points having approximately this weight?”

## 3. Step Two: Model the Marginal Distribution of the Weights

The second component estimates how likely target-distribution points are to have each weight. The observed weights \(w_s\), however, follow the proposal marginal \(q_w\), not the target marginal \(p_w\).

Their relationship is deterministic:

\[
p_w(w)=w\,q_w(w)
\]

when \(p\) and \(q\) are normalized. If the densities are unnormalized, the relationship holds only up to a constant:

\[
p_w(w)\propto w\,q_w(w).
\]

Therefore, PIS models the proposal marginal \(q_w\) and transforms it into the target marginal.

### Bulk–tail density model

Importance weights often have a relatively flexible bulk but a heavy right tail. The recommended density model therefore has two components:

1. A **Dirichlet process mixture of truncated normal distributions** for the bulk.
2. A **generalized Pareto distribution** for the upper tail.

The largest

\[
M=\left\lfloor\min(3\sqrt S,\,0.2S)\right\rfloor
\]

weights are assigned to the tail, with threshold \(w_0\) equal to the largest bulk weight. The combined density is

\[
q_w(w)
=
(1-\pi)q_{\mathrm{bulk}}(w)
+
\pi q_{\mathrm{tail}}(w),
\qquad
\pi=M/S.
\]

The Dirichlet process mixture allows the bulk to contain an unknown number of components and clusters without specifying a fixed number in advance. The generalized Pareto model supplies a flexible description of extreme weights.

### Using score information for the tail

The marginal density model can use more than the observed weight values. If \(p\) and \(q\) are differentiable, PIS derives a local score for the proposal marginal:

\[
s(\theta)
=
\frac{\nabla r(\theta)^\top\nabla\log q(\theta)}
     {\|\nabla r(\theta)\|^2}
+
\operatorname{div}\left(
\frac{\nabla r(\theta)}
     {\|\nabla r(\theta)\|^2}
\right).
\]

For a weight value \(w\), the marginal score satisfies

\[
\nabla\log q_w(w)
=
E_q[s(\Theta)\mid r(\Theta)=w].
\]

The score therefore describes how the density of weights changes locally around each observed weight. It contains information not captured by the weight values alone.

PIS fits the generalized Pareto tail by score matching: it searches for tail parameters whose density score is close to the observed conditional score estimates. In practical terms, the observed weights constrain where the tail lies, while derivative information from \(p\) and \(q\) helps determine its shape.

## 4. Step Three: Integrate in Weight Space

Once \(m(w)\) and \(q_w(w)\) have been estimated, the target expectation becomes a one-dimensional integral:

\[
\mu
=
\int_0^\infty m(w)\,w\,q_w(w)\,dw.
\]

PIS evaluates this integral on a grid

\[
0=w_1^\star<\cdots<w_L^\star
\]

using the composite trapezoidal rule.

For normalized densities, the estimate is

\[
\hat\mu_{\mathrm{PIS}}
=
\sum_{\ell=1}^{L-1}
\frac{w_{\ell+1}^\star-w_\ell^\star}{2}
\left[
m(w_\ell^\star)w_\ell^\star q_w(w_\ell^\star)
+
m(w_{\ell+1}^\star)w_{\ell+1}^\star q_w(w_{\ell+1}^\star)
\right].
\]

When \(p\) and \(q\) are unnormalized, the numerator is divided by the corresponding quadrature approximation to

\[
\int_0^\infty w\,q_w(w)\,dw.
\]

This is the self-normalized form of PIS.

Ordinary importance sampling is contained in the framework as a special case. If the conditional mean is estimated by the unsmoothed interpolation

\[
m(w_i)\approx h(\theta_i),
\]

and the marginal density is represented only by point masses at the observed weights, the resulting integral reduces to classical or self-normalized importance weighting.

PIS therefore provides a spectrum: simple empirical models recover conventional importance sampling, while smoothed regression and a generative density model introduce regularization.

## 5. Propagating Uncertainty

PIS treats the regression and density model as uncertain components rather than hiding their uncertainty behind an empirical weight variance.

For each posterior draw:

1. Draw a joint GP realization of the conditional-mean function \(m^{(b)}(w)\) over the quadrature grid.
2. Draw a bulk density from the Dirichlet process mixture posterior and combine it with the fitted Pareto tail to obtain \(q_w^{(b)}(w)\).
3. Apply the same quadrature formula using \(m^{(b)}\) and \(q_w^{(b)}\).

The resulting values

\[
\mu^{(1)},\ldots,\mu^{(B)}
\]

form a model-based posterior distribution for the target expectation. This provides a posterior credible interval rather than an empirical standard error based on squared weights.

The method also supports model checking. Posterior predictive checks can compare simulated weights with features of the observed proposal weights, helping diagnose whether the bulk–tail density model is adequate.

## 6. Why the Method Can Scale

Although PIS introduces a GP, a flexible density model, and numerical integration, all three operate on scalar weights rather than the original parameter vector.

Consequently:

- Regression complexity is largely independent of the original dimension \(d\).
- Density estimation is also one-dimensional.
- Trapezoidal integration is linear in the number of grid points.
- Fast one-dimensional GP methods can make regression nearly linear in the number of samples.

The method is therefore most practical when producing the proposal sample is more expensive than fitting the one-dimensional models.

## 7. Assumptions and Boundaries

PIS relies on a smooth importance-ratio map

\[
r(\theta)=\frac{p(\theta)}{q(\theta)}
\]

and, for the geometric score construction, on nonsingular level sets of \(r\). The current formulation assumes continuous densities with full support. Discrete parameters, truncated supports, and piecewise-constant density approximations require discrete or mixed marginal-density models.

The method also assumes that the proposal has enough overlap with the target to provide informative draws. Post-stratification can regularize noisy weights, but it cannot recover regions of the target that the proposal effectively misses.

## Summary

PIS reframes importance sampling as a one-dimensional learning problem. It uses the importance ratio as a continuous poststratification variable, learns the conditional outcome from proposal draws with regression, models the bulk and tail of the weight distribution, and integrates the two pieces numerically.

The central methodological change is simple:

> Instead of directly averaging unstable weighted outcomes, estimate the conditional mean and marginal weight law, then average over weights.

This formulation retains ordinary importance sampling as a limiting case while providing a natural route to regularization, explicit uncertainty quantification, and modular choices for each component.