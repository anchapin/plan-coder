<think>
We need craft ~2 page markdown, methodology only exclude experiments/results/eval. Need intuitive technical. Need cover system, calibration, localization, RLS, info analysis perhaps methodology. Avoid mentioning empirical results. Explain one-to-one path association, Huber GN, initialization, trusted probes. Two pages maybe 1400-1800 words. Need not report results. Title. Equations accessible. Ensure no experiments/results language. Could mention assumptions/scope. Focus how works.

Need likely approximately 2 pages ~1200-1600. Let's formulate with headings. Include methodology limitations in scope, not results. No experiments/results. Could mention information analysis but not empirical evaluations. Explain reflected path virtual anchor, correction field, LOOCV selection, RLS, optimization. Avoid numerical reported performance. Include formulas.

Let's produce coherent blog.
</think>
# Turning Multipath into a Positioning Map

Multipath is often treated as noise: walls obstruct the direct signal, reflections arrive late, and angle-based localization becomes unreliable. But reflections also carry geometric information. If the system knows which reflected path produced each arrival—and can predict its direction accurately—those arrivals can help determine a user’s position.

The paper introduces an **electromagnetic twin (ET)** for this purpose. It is not a complete reconstruction of the radio environment. Instead, it is a persistent, task-specific map of expected arrival directions that can be calibrated from a small number of known-position probes and updated over time.

The central idea has two parts:

1. **Calibrate predicted path angles** using sparse reference measurements.
2. **Estimate a user’s position while assigning each measured angle to a physical path.**

## 1. Start with a nominal propagation model

The system assumes a two-dimensional indoor region, known access-point locations, and a floor plan with approximate wall positions. Each AP can produce a direct line-of-sight path and several first-order reflected paths.

A planar reflection can be represented using a virtual user. For example, a reflection from a vertical wall at \(x=x_w\) maps the user position \(p\) to

\[
v(p)=[2x_w-p_x,\ p_y]^T.
\]

The predicted arrival angle is then the direction from the AP to that virtual position:

\[
\theta^{\text{geo}}_{a\ell}(p)
=
\operatorname{atan2}
\left(
[v(p)-q_a]_2,\,
[v(p)-q_a]_1
\right),
\]

where \(q_a\) is AP \(a\)’s location and \(\ell\) identifies the path.

This nominal geometry is physically meaningful, but it can be biased. Walls may not be exactly where the floor plan says they are, and other unmodeled effects may alter the measured angles. The ET therefore keeps the nominal geometry and adds a compact spatial correction:

\[
\theta^{\text{ET}}_{a\ell}(p)
=
\theta^{\text{geo}}_{a\ell}(p;M_0)
+
\phi(p)^T\beta_{a\ell}.
\]

In other words, the system does not relearn the entire environment. It learns how the nominal prediction should be shifted as the user moves through the room.

## 2. Learn a compact angular correction

The correction uses a small spatial basis. The affine version is

\[
\phi_1(p)=[1,u,v]^T,
\]

where \(u\) and \(v\) are normalized room coordinates. It can represent a constant angular offset plus a linear slope.

A richer quadratic version adds \(u^2\), \(uv\), and \(v^2\):

\[
\phi_2(p)=[1,u,v,u^2,uv,v^2]^T.
\]

This allows the correction to curve across the room without requiring a dense measurement grid.

### From reference probes to regression coefficients

Each reference probe has:

- a known position \(p_k\),
- a known path label,
- a measured angle \(\tilde{\theta}_{a\ell,k}\).

Subtracting the nominal prediction produces an angular innovation:

\[
d_{a\ell,k}
=
\operatorname{wrap}
\left(
\tilde{\theta}_{a\ell,k}
-
\theta^{\text{geo}}_{a\ell}(p_k;M_0)
\right).
\]

Stacking the probes gives a ridge-regression problem:

\[
\hat{\beta}_{a\ell}
=
\arg\min_{\beta}
\|d_{a\ell}-\Phi_K\beta\|_2^2
+
\lambda_\beta\|\beta\|_2^2.
\]

Its closed-form solution is

\[
\hat{\beta}_{a\ell}
=
(\Phi_K^T\Phi_K+\lambda_\beta I)^{-1}
\Phi_K^Td_{a\ell}.
\]

Ridge regularization is useful because the probe set is intentionally sparse. It keeps the fitted correction stable, although it does not compensate for poor spatial coverage. For example, collinear probes cannot identify variation in the perpendicular direction.

### Select the model without touching user queries

The paper chooses the field order and regularization strength using **leave-one-out cross-validation on the reference probes**.

For each candidate configuration:

1. Fit the correction using the initial batch.
2. Use the ridge hat matrix to estimate each probe’s held-out residual.
3. Score the candidate by its held-out angular errors.
4. Select the best eligible order and ridge strength.

The selected configuration is then refitted using all initial probes. Importantly, the selection criterion predicts held-out **angles**, not user positions. This keeps test-user information out of the calibration process.

## 3. Keep the twin alive with recursive updates

The stored ET consists of:

- the nominal floor plan,
- the selected basis and ridge strength,
- the current correction coefficients,
- the statistics needed for recursive updates.

After users are localized, newly collected **trusted reference probes** can update the correction without repeating the entire batch fit.

For the selected basis, recursive least squares updates the coefficient vector and inverse normal matrix:

\[
k_k
=
A_{k-1}\phi_k
\left(
\lambda_f+\phi_k^TA_{k-1}\phi_k
\right)^{-1},
\]

\[
\hat{\beta}_k
=
\hat{\beta}_{k-1}
+
k_k\left(d_k-\phi_k^T\hat{\beta}_{k-1}\right),
\]

\[
A_k
=
\lambda_f^{-1}
\left(I-k_k\phi_k^T\right)A_{k-1}.
\]

Here, \(\lambda_f<1\) is a forgetting factor. It gradually reduces the influence of older probes, allowing the stored map to adapt when the environment changes.

There is a deliberate trust boundary: ordinary user measurements help estimate that user’s position, but they do not modify the map. Only reference probes with trusted positions and path labels can update the ET. This prevents a mislocalized user or an incorrect path association from contaminating future calibrations.

The recursion does not, by itself, detect outliers or abrupt changes. It assumes that accepted probes are valid. More elaborate self-calibration would require separate mechanisms for validating positions, labels, and innovations.

## 4. Treat the received angles as unordered

At query time, the receiver obtains a set of measured angles rather than labeled paths:

\[
Z_t=\{(z_{am,t},\sigma^2_{am,t})\}.
\]

The estimator must therefore solve two intertwined tasks:

- determine the user’s position \(p\),
- assign every measurement to at most one modeled path.

The assignment variables \(x_{am\ell}\) are binary. Each measurement receives one path label, while a path may explain at most one measurement:

\[
\sum_{\ell=0}^{L_a-1}x_{am\ell}=1,
\qquad
\sum_{m=1}^{M_a}x_{am\ell}\leq 1.
\]

The inequality allows paths to be missing—for example, when line-of-sight propagation is blocked.

For a candidate measurement-path pair, the angular residual is

\[
r_{am\ell}(p)
=
\operatorname{wrap}
\left(
z_{am}-\theta^{\text{ET}}_{a\ell}(p)
\right).
\]

These residuals are evaluated with a Huber loss:

\[
\rho_\delta(r)=
\begin{cases}
r^2/2, & |r|\leq\delta,\\
\delta|r|-\delta^2/2, & |r|>\delta.
\end{cases}
\]

Small errors receive quadratic treatment, while large errors grow only linearly. The complete query objective is

\[
\min_{p,x}
\sum_{a,m,\ell}
x_{am\ell}
\frac{\rho_\delta(r_{am\ell}(p))}{\nu_{am\ell}^2},
\]

subject to the one-to-one assignment constraints.

This problem is nonconvex because position geometry is nonlinear and path assignment is discrete.

## 5. Search over position and associations together

The proposed solver exploits a useful separation of the two variables.

### Assignment-aware initialization

The estimator first precomputes calibrated path angles on a grid across the room. A simple nearest-path initializer selects the grid point where each measurement can be matched to its closest path:

\[
p_{\text{near}}^{(0)}
=
\arg\min_{g\in\mathcal G}
\sum_{a,m}\min_\ell
\operatorname{wrap}^2
\left[z_{am}-\theta^{\text{ET}}_{a\ell}(g)\right].
\]

This inexpensive score is useful, but it allows multiple measurements to select the same path. Therefore, it is supplemented with a more assignment-aware score:

\[
F(g)=\min_{x\in\mathcal X}f(g,x),
\]

where \(f(g,x)\) is the full robust objective after enforcing one-to-one assignments.

The algorithm retains the nearest-path start and scans grid points in ascending order of \(F\). Additional starts must be separated spatially, and each receives the same refinement budget. After refinement, the candidate with the lowest robust objective is returned.

### Alternate assignment and position refinement

Starting from each candidate position, the algorithm alternates between two updates.

**1. Reassign paths.**  
With the position fixed, each AP’s measurement-to-path assignment is solved exactly as a rectangular assignment problem. Small path sets can be solved by the Hungarian algorithm or direct enumeration.

**2. Refine the position.**  
With assignments fixed, the estimator linearizes the angular residual:

\[
r(p+s)\approx r(p)-Js,
\]

where \(J\) is the Jacobian of the selected predicted angles. Iteratively reweighted least squares gives a damped step:

\[
\Delta p
=
(J^TWJ+\epsilon I)^{-1}J^TWr,
\]

with robust weights determined by the current residual sizes.

Because the linearization is only local, the trial step is projected back into the room and accepted only if it does not increase the original robust objective. Backtracking provides a safeguard against taking a useful-looking Gauss–Newton step that makes the fit worse.

## 6. Why reflected paths can help

The paper also connects the geometry to positioning information. For correctly associated paths, the local Fisher information matrix contains terms of the form

\[
\frac{g_{a\ell}(p)g_{a\ell}(p)^T}{v_{a\ell}(p)},
\]

where \(g_{a\ell}(p)\) is the spatial gradient of the predicted angle and \(v_{a\ell}\) is its variance.

A single bearing constrains only one direction and therefore cannot determine range by itself. Reflections can supply gradients in different directions because their virtual-anchor geometry differs. When those gradients span two dimensions, the position becomes locally identifiable.

The same logic explains why calibration matters. A reflected path contributes useful information only if its predicted direction is sufficiently accurate. A biased or poorly calibrated path can still constrain the position, but it may constrain it incorrectly.

## What the ET actually stores

The proposed twin is deliberately narrow:

- nominal direct and reflected-path geometry,
- a few correction coefficients per AP and path,
- recursive-update statistics,
- the selected model complexity and regularization.

It does not store every channel measurement, estimate every reflector, track user trajectories, or infer calibration labels from ordinary localization queries.

That makes the ET less comprehensive than a full radio map, but also simpler and easier to maintain. Its core contribution is a disciplined way to combine physical structure, sparse calibration, online correction, and joint path association—turning multipath from an unwanted artifact into a reusable source of geometric information.