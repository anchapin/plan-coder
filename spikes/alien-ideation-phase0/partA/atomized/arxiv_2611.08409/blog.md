<think>
We need produce blog 2 pages methodology only no experiments/results/empirical. Need accurately capture. Need perhaps title, intuition, method steps. No mention experimental results. Approximately maybe 1200-1600 words. Markdown. Need avoid claiming results? Theoretical findings are methodology/theoretical limits, not empirical results. User says exclude experiments, results, empirical evaluations. "main ideas", focus how works. We can include theoretical propositions as methodological insights. Don't mention datasets/baselines. Need explain CP, shift, function vs discrete, WCP Gaussian, granularity, robust estimation, lift. Maybe algorithm pseudocode. Accessibility.

Need perhaps clarify paper says Gaussian WCP uses input-time distributions only? Prop 4.2 exact ratios at calibration/test input times. The algorithm computes test likelihood ratio phi(test; mu_t, Sigma_t)/phi(test; mu_tcal,Sigma_tcal). Then scores on transitions, weighted quantile with infinity atom. Output at t+delta based on input u_t.

Function space singularity nuanced theorem Gaussian heat equation distinct times maximal TV. State exchangeability impossible there, exact WCP densities unavailable. Discretization enables.

Grid drift formula p_eff and restriction. Include general formula perhaps useful. Robust WCP confidence regions. Lifting.

Need ensure approximately 2 pages. Let's draft ~1500 words. Mention limitations nonlinear. No experiments/results. "The paper's methodology" rather than empirical claims.

Could title. Structure:
- Why ordinary CP breaks
- Represent dynamics as distributions
- Layered method
  1 function-space boundary
  2 discretize and compute likelihoods
  3 weighted conformal quantile
  4 granularity control
  5 uncertain estimated moments
  6 lift continuous
- Practical workflow
- scope.

Need exclude "results" perhaps phrase not "we find". Theoretical facts are core methodology. No empirical evaluation.

Let's formulate equations readable. Mention score max abs residual likely paper uses score but methodology can describe nonconformity residual, multivariate set. Weighted quantile with atom infinity. Important distinction: weighted CP guarantee at each future time step under WCP assumptions, no exchangeability. The source says finite-sample WCP at each future step.

Need not overstate exact likelihood ratio if estimated covariance; robust proposition yields 1-eta-alpha. Also original WCP with Gaussian known moments. For estimated parameters, shrinkage algorithm practical but formal robust construction needs assumptions. Distinguish.

Lifting continuous set: C={v: exists z in Ch, norm(v-Ih z)<=epsilon}.
</think>
# Conformal Prediction for Time-Dependent PDEs: A Methodological Guide

Conformal prediction (CP) can turn a model’s point prediction into an uncertainty set with a stated coverage guarantee. Its standard promise, however, relies on calibration and test data being **exchangeable**—drawn from the same distribution in a permutation-invariant way.

For time-dependent partial differential equations (PDEs), that assumption is often false. A system’s state distribution changes with time because the PDE itself evolves the state. Calibration examples from one time may therefore be systematically different from test examples encountered later.

This paper develops a methodology for obtaining conformal guarantees under such temporal distribution shift. The central idea is to move from an abstract function-space problem to a finite-dimensional, weighted conformal procedure while carefully controlling the effective dimensionality of the prediction problem.

## 1. Why ordinary conformal prediction breaks

Standard split conformal prediction works as follows:

1. Train a predictive model on a training set.
2. Compute nonconformity scores on a separate calibration set.
3. Use the empirical quantile of those scores to construct a prediction set.
4. Guarantee marginal coverage on a new test point, provided calibration and test points are exchangeable.

For a PDE surrogate, this exchangeability requirement is problematic. Let \(u(\cdot,t)\) denote the PDE state and let \(S_\delta\) advance it by a time step \(\delta\):

\[
u(\cdot,t+\delta)=S_\delta[u(\cdot,t)].
\]

If the initial state has distribution \(P_0\), then the distribution at time \(t\) is

\[
P_t=(S_t)_\#P_0.
\]

The sequence of distributions evolves as

\[
P_0 \rightarrow P_\delta \rightarrow P_{2\delta} \rightarrow \cdots.
\]

Thus, data sampled at the calibration time and data sampled at a future test time generally do not come from the same distribution. Applying ordinary conformal prediction as if they were exchangeable can lead to systematic undercoverage.

Existing alternatives either require assumptions such as stationarity or mixing, which may not hold for PDE dynamics, or provide average or asymptotic coverage rather than a guarantee at every future time step.

## 2. The function-space barrier

One might initially treat a PDE state as an infinite-dimensional object: a function \(u(x,t)\) defined over space rather than a finite vector.

The paper shows that this viewpoint creates a fundamental obstacle. For a one-dimensional heat equation with Gaussian initial conditions, the distributions at any two distinct times are mutually singular:

\[
d_{\mathrm{TV}}(P_t,P_{t+\delta})=1.
\]

The intuition is that even an arbitrarily small amount of evolution can remove information that is present at one time but impossible at another. In an infinite-dimensional space, there are enough directions in which two Gaussian distributions can differ for the distributions to become mutually singular.

This has two consequences:

- Standard exchangeability-based conformal prediction cannot be justified in the function space.
- Corrections based on total variation distance become vacuous, because the maximum possible TV distance is already reached.

Weighted conformal prediction also cannot be applied directly: it requires the likelihood ratio between calibration and test distributions, and function-space densities are generally unavailable.

Therefore, the methodology must use the finite-dimensional representation that numerical solvers and measured data actually provide.

## 3. Discretize the PDE state

A numerical scheme represents the state at time \(t\) by a vector

\[
u_t\in\mathbb{R}^p,
\]

where \(p\) is the number of spatial grid points or other degrees of freedom.

For a linear PDE, one time step of the numerical solver can be written as an affine transformation:

\[
u_{t+\delta}=A_\delta u_t+b_\delta.
\]

If the initial state is Gaussian,

\[
u_0\sim\mathcal{N}(\mu_0,\Sigma_0),
\]

then affine transformations preserve Gaussianity. Consequently, the state at every time has the form

\[
u_t\sim\mathcal{N}(\mu_t,\Sigma_t),
\]

with an explicitly computable mean and covariance.

This property is the key that makes weighted conformal prediction operational: both calibration and test input distributions are Gaussian, so their density ratio can be calculated directly.

## 4. Replace equal weights with likelihood ratios

In weighted conformal prediction, each calibration observation receives a weight reflecting how much more likely it is under the test distribution than under the calibration distribution:

\[
w_i \propto
\frac{p_{\mathrm{test}}(x_i)}
     {p_{\mathrm{cal}}(x_i)}.
\]

For Gaussian states,

\[
w_i=
\frac{
\phi(u_i;\mu_{\mathrm{test}},\Sigma_{\mathrm{test}})
}{
\phi(u_i;\mu_{\mathrm{cal}},\Sigma_{\mathrm{cal}})
},
\]

where \(\phi\) is the multivariate Gaussian density.

These weights are normalized together with the test-point weight:

\[
\widetilde{w}_i=
\frac{w_i}{\sum_jw_j+w_{\mathrm{test}}},
\qquad
\widetilde{w}_{\mathrm{test}}=
\frac{w_{\mathrm{test}}}{\sum_jw_j+w_{\mathrm{test}}}.
\]

The conformal threshold is then computed from a **weighted empirical distribution of calibration scores**, rather than an ordinary empirical quantile. Conceptually, the procedure is:

1. Compute a nonconformity score for every calibration pair, such as the discrepancy between the predicted and observed next state.
2. Evaluate Gaussian likelihood ratios at the calibration and future input times.
3. Normalize those ratios, including the test point.
4. Take the weighted \(1-\alpha\) quantile of the calibration scores.
5. Construct the prediction set from candidates whose score does not exceed that threshold.

Under the stated linear-Gaussian assumptions, this gives finite-sample coverage at each target time, even though calibration and test observations are not exchangeable.

The method also includes an infinite-mass atom in the weighted quantile. If the normalized test weight is too large—meaning the future input is highly atypical relative to the calibration data—the conformal set becomes unbounded. This prevents the procedure from returning a narrow but unjustifiably confident set under severe shift.

## 5. Treat grid granularity as a methodological control

The discretization makes weighting possible, but it introduces a subtler problem: **higher grid resolution can make conformal guarantees less informative**.

For a drifting PDE, the total variation distance between calibration and test distributions can approach one exponentially quickly as the number of grid points increases. Intuitively, every additional grid point provides another location where the system may have drifted, making the complete state vectors increasingly dissimilar.

The paper generalizes this behavior using an effective dimension

\[
p_{\mathrm{eff}}=w^\top\Sigma_0^{-1}w,
\]

where \(w\) describes how the PDE shifts the state and \(\Sigma_0\) describes the covariance of its initial conditions. The relevant quantity is not simply the number of grid points. It is how many statistically meaningful directions the dynamics perturbs.

This leads to an important design rule:

> Calibrate over a region or subspace that matters for the decision, rather than automatically over the entire fine-resolution grid.

For example, uncertainty may only need to cover a small region around a sensor, a target, or a safety-critical boundary. Restricting calibration to that region reduces the effective dimensionality and makes the density ratio more numerically stable. The prediction model may still operate on the full grid; only the conformal calibration target needs to be restricted.

## 6. Account for estimated distributions

The clean Gaussian likelihood-ratio method assumes that the relevant means and covariances are known. In applications, they are usually estimated from finite samples.

The paper therefore provides a robust construction. If independent samples are available at both the calibration and test times, one can:

1. Estimate the mean and covariance at each time.
2. Construct confidence regions around those estimates.
3. Enumerate or optimize over the admissible parameter combinations.
4. Use the worst-case conformal quantiles over this region.

If the confidence regions have probability at least \(1-\eta\), the resulting prediction set satisfies

\[
P\bigl(y_{\mathrm{test}}\in C_{\mathrm{robust}}(x_{\mathrm{test}})\bigr)
\ge 1-\eta-\alpha.
\]

The \(1-\eta\) term prices the uncertainty introduced by estimating the distributions; the \(1-\alpha\) term is the usual conformal miscoverage allowance.

A practical implementation may use shrinkage estimators such as Ledoit–Wolf covariance estimation to stabilize estimates in high dimensions. Such regularization improves numerical behavior, although the formal robust guarantee depends on the confidence-region assumptions used in the construction.

## 7. Lift guarantees back to continuous functions

Even when CP is performed on a numerical grid, the physical target may be the continuous PDE solution. The paper addresses this with an error-aware lifting step.

Suppose a discrete conformal set \(C_h\) covers the numerical solution \(u_h(\cdot,t)\), and a reconstruction operator \(I_h\) maps grid vectors back to functions. Assume a deterministic error bound

\[
\left\|u(\cdot,t)-I_hu_h(\cdot,t)\right\|_U
\le \varepsilon_{h,t}(u_0).
\]

Then the continuous-space conformal set is

\[
C=
\left\{
v\in U:
\exists z\in C_h
\text{ such that }
\|v-I_hz\|_U\le \varepsilon_{h,t}(u_0)
\right\}.
\]

In other words, the discrete set is reconstructed and inflated by the known numerical error. If the discrete set covers the numerical state, the expanded set covers the true continuous solution.

This separates two sources of uncertainty:

- **Statistical uncertainty:** the conformal set around the numerical prediction.
- **Discretization uncertainty:** an error envelope around the reconstructed numerical field.

## 8. End-to-end methodology

A practical version of the framework follows this sequence:

1. **Model the temporal distribution.**  
   Identify the calibration time, target time, and input states used to predict future states.

2. **Choose the conformal representation.**  
   Work with a discretized state or a reduced spatial region rather than an unconstrained infinite-dimensional function.

3. **Compute temporal density ratios.**  
   For linear-Gaussian dynamics, calculate the ratio between future-time and calibration-time Gaussian densities.

4. **Construct weighted conformal scores.**  
   Combine calibration residuals with the likelihood-ratio weights and calculate the weighted conformal quantile.

5. **Control effective dimensionality.**  
   Restrict calibration to coherent regions or directions when the full grid is too high-dimensional.

6. **Handle parameter uncertainty.**  
   Use confidence regions for estimated means and covariances when formal robustness is required.

7. **Lift to the physical domain.**  
   Inflate reconstructed sets using deterministic numerical-error bounds.

## Scope of the approach

The methodology provides its cleanest guarantees for **linear PDEs with Gaussian initial distributions and affine numerical evolution**. Nonlinear dynamics can generally be represented by a learned surrogate, but the paper’s likelihood-ratio construction does not automatically extend to them: the distribution of future states may no longer have a tractable closed form.

The broader lesson is that conformal prediction for evolving physical systems requires more than replacing exchangeability with a generic adaptation rule. It requires careful treatment of the representation, the source of temporal shift, the effective dimensionality of the prediction target, and the numerical error between discrete calculations and physical solutions.