<think>
We need produce blog 2 pages methodology only, exclude results. Need accurately synthesize. Need not mention empirical. We can discuss convergence guarantees? Focus methodology only, likely theoretical guarantees maybe methodology implications. Exclude results and empirical evaluations. Main ideas. Around 1000-1500 words. Need markdown. Explain setup, pain point, method, stopping criterion, correction, aggregation/prox, why works vs naïve FB, variants, assumptions perhaps. No results. We should not claim results from experiments. Theoretical convergence perhaps include since main paper. But "Focus Methodology only (how it works), Exclude Experiments, results, empirical evaluations." We can mention theoretical guarantees without quantitative result perhaps, or omit rates. Title. Accessible.

Need be careful notation. Explain local subproblem Q. residual. Corrected update: x_i tilde - e/gamma; lambda update. Server average, h update, prox once. There is apparent y and x. Explain g prox.

Need mention client set uniformly sampled; inactive lambda unchanged. Relative criterion no server test. Why displacement relative. σ=0 exact.

Differentiate convex variants. Nonconvex uncorrected and weakly convex g. Client drift control via lambda.

Potential note implementation local solver fixed/history convention.

Let's craft ~1400 words. Two pages likely 1200. No experiments section. Mention "What theory establishes" as methodology guarantees maybe rates? Requirement excludes results, so avoid explicit performance and empirical. Could mention convergence under assumptions. Intro.
</think>
# REC-FedDyn: Federated Composite Optimization with One Proximal Step per Round

Federated learning often has to solve more than a standard averaging problem. Each client may have a different local objective, only some clients may participate in a given round, and the final model may need to satisfy a global structural constraint—such as sparsity, smoothness, or group structure.

This paper introduces **Relative-Error Composite FedDyn (REC-FedDyn)**, a deterministic federated optimization method designed around three ideas:

1. Correct client drift using dynamic local corrections.
2. Solve local subproblems only as accurately as needed, using a client-side relative-error test.
3. Apply the potentially expensive shared proximal operator only once per communication round.

The result is a method that separates smooth client computation from nonsmooth, shared regularization without requiring repeated proximal evaluations on clients or the server.

## The Optimization Problem

The method targets the composite objective

\[
\min_x F(x):=\bar f(x)+g(x),
\qquad
\bar f(x)=\frac{1}{N}\sum_{i=1}^N f_i(x),
\]

where:

- \(f_i\) is client \(i\)'s smooth local loss;
- \(g\) is a shared regularizer that may be nonsmooth;
- the global model must satisfy the regularizer \(g\), even though the clients own different data.

A common solution is to split the problem into smooth local work and one global proximal step. The proximal operator is

\[
\operatorname{prox}_{g/\gamma}(z)
=
\arg\min_u \left\{
g(u)+\frac{\gamma}{2}\|u-z\|^2
\right\}.
\]

This operator incorporates constraints such as \(\ell_1\) sparsity or total variation. The catch is that it can be expensive, especially when it is nonseparable or has no closed form. Consequently, applying it after every local gradient step can dominate the computation.

REC-FedDyn asks clients to perform only smooth optimization. The server performs one proximal evaluation after aggregating their updates.

## Why Inexact Local Solves Are Useful

Clients do not need to solve their local subproblems exactly. Doing so can waste computation when the local model is already sufficiently close to a useful solution.

The usual alternative is an **absolute-error tolerance**, such as requiring

\[
\|\nabla Q_i(x)\|\le \varepsilon.
\]

The difficulty is choosing \(\varepsilon\). A tolerance that is appropriate for one problem scale, participation rate, or degree of data heterogeneity may be too loose or unnecessarily strict elsewhere.

REC-FedDyn instead uses a relative criterion. The local error is compared with how far the client has moved from the model it received.

## The Local Subproblem and Relative-Error Test

At round \(r\), the server samples a subset \(S_r\) of \(s\) clients and sends the current server model \(y_r\) to them.

Each selected client \(i\) approximately minimizes the smooth quadratic subproblem

\[
Q_i^r(x)
=
f_i(x)
-\langle \lambda_i^r,x-y_r\rangle
+\frac{\gamma}{2}\|x-y_r\|^2.
\]

The vector \(\lambda_i^r\) is the client's correction term, used to reduce client drift.

The approximate local solution \(\tilde x_i^{r+1}\) must satisfy

\[
\|e_i^{r+1}\|
\le
\sigma\gamma\|\tilde x_i^{r+1}-y_r\|,
\]

where

\[
e_i^{r+1}=\nabla Q_i^r(\tilde x_i^{r+1})
\]

is the local optimality residual and \(0\le \sigma<1\).

The interpretation is straightforward: the local solver may stop when its remaining gradient error is small relative to the distance it has traveled from \(y_r\). If the client barely moved, it must solve more accurately; if it moved substantially, a looser residual may be acceptable.

This test has several practical and conceptual advantages:

- It depends on quantities already available on the client.
- Each client can test it independently.
- No acceptance or refinement request needs to go back to the server.
- A single parameter \(\sigma\) controls the accuracy–computation tradeoff.
- When \(\sigma=0\), the local subproblem must be solved exactly.

Because \(g\) does not appear in \(Q_i^r\), the local solver and stopping test involve only smooth quantities.

## Client Updates and Drift Correction

After finding \(\tilde x_i^{r+1}\), the method offers two update variants.

### Corrected update

For strongly convex and convex problems, the client uses

\[
x_i^{r+1}
=
\tilde x_i^{r+1}
-
\frac{e_i^{r+1}}{\gamma}.
\]

The correction subtracts the remaining local residual in the direction of a gradient step. This makes the resulting client correction satisfy

\[
\lambda_i^{r+1}
=
\nabla f_i(\tilde x_i^{r+1}),
\]

rather than retaining the residual error inside the correction state.

Conceptually, the client does not merely report an approximate minimizer. It corrects its update so that the correction variable tracks the local gradient at the point that was actually reached.

### Uncorrected update

For nonconvex problems, the method uses

\[
x_i^{r+1}=\tilde x_i^{r+1}.
\]

The corresponding correction is

\[
\lambda_i^{r+1}
=
\nabla f_i(x_i^{r+1})-e_i^{r+1}.
\]

This variant avoids the explicit residual correction step, which is useful when the local objective is nonconvex and the corrected update may be less stable.

In both variants, the correction is updated as

\[
\lambda_i^{r+1}
=
\lambda_i^r-\gamma(x_i^{r+1}-y_r).
\]

Clients that are not selected keep their correction unchanged.

## Server Aggregation and the Single Proximal Step

The server receives \(x_i^{r+1}\) from the participating clients and computes their average:

\[
x^{r+1}
=
\frac{1}{s}\sum_{i\in S_r}x_i^{r+1}.
\]

It then updates the aggregate correction:

\[
h^{r+1}
=
h^r
-
\frac{\gamma}{N}
\sum_{i\in S_r}(x_i^{r+1}-y_r).
\]

The key server update is

\[
y^{r+1}
=
\operatorname{prox}_{g/\gamma}
\left(
x^{r+1}-\frac{h^{r+1}}{\gamma}
\right).
\]

This is the only evaluation of the shared proximal operator in the round. It occurs after all participating clients have finished their smooth local work.

The algorithm therefore has a clean division of labor:

- **Clients:** smooth local optimization, client-side error testing, and drift correction.
- **Server:** update aggregation, correction aggregation, and one shared proximal step.

## Why Client Corrections Matter

In federated learning, different clients may have substantially different optimal models. If each client simply takes many gradient steps toward its own objective, those updates can drift away from the shared optimum.

The vectors \(\lambda_i^r\) provide a dynamic correction for this drift. They are related to the gradients of the local losses and are updated from each client's movement away from the current server model.

This is the FedDyn mechanism. REC-FedDyn embeds it in a composite-optimization framework, where the shared nonsmooth regularizer is handled by the server's proximal mapping.

The corrections also preserve the identity

\[
h^r=\frac{1}{N}\sum_{i=1}^N\lambda_i^r.
\]

Because nonparticipating clients retain their previous corrections, the server can maintain this average using only information from the current participants.

## Why a Single Server-Side Proximal Evaluation Is Not Trivial

It may seem that the simplest solution is to let clients take several ordinary gradient steps and then apply the proximal operator once on the server. However, client-drift correction alone does not make this valid.

Suppose clients perform multiple local forward steps before aggregation. At a fixed point, the averaged update contains gradients evaluated at intermediate local iterates,

\[
\frac{1}{NK}\sum_i\sum_k \nabla f_i(x_{i,k}),
\]

rather than gradients evaluated at the common model \(x\):

\[
\frac{1}{N}\sum_i\nabla f_i(x).
\]

These are different fixed-point conditions. Consequently, the algorithm may converge to a point that does not solve the original composite objective.

REC-FedDyn avoids this problem by making the local computation an **inexact minimization of an explicitly defined subproblem**, rather than a sequence of unconnected forward steps. The local optimality residual then provides a controlled error term. This is what allows multiple smooth local computations to coexist with only one global proximal step.

## Relationship to Existing Methods

REC-FedDyn connects several familiar methods:

- With exact local solves (\(\sigma=0\)), it becomes a composite extension of **FedDyn**.
- With \(g=0\), it reduces to the original smooth **FedDyn** algorithm.
- Under full participation, the exact variant is equivalent to consensus **ADMM**.
- Its relative-error test resembles hybrid proximal criteria used in operator-splitting algorithms, but the test is performed independently by each client.

Its main distinction is the combination of that local test with partial participation, drift correction, and exactly one server-side proximal evaluation per round.

## Convergence Framework

The analysis separates three mathematical regimes:

- **Strongly convex:** the corrected client update is used.
- **Convex:** the corrected update is again used, with an ergodic objective guarantee.
- **Nonconvex:** the uncorrected update is used, and the regularizer may be weakly convex.

These choices are methodological rather than cosmetic. The corrected update gives a cleaner relation between an approximate local solution and the client correction in convex settings. In nonconvex settings, the simpler update is more stable and allows the analysis to target stationarity rather than convergence to a particular minimizer.

The method also accommodates a deterministic first-order oracle: local gradients are exact, while the local minimization itself may be inexact. Stochastic oracles and more general client-participation schedules are left for future work.

## The Core Idea

REC-FedDyn is best understood as a carefully staged division of work:

\[
\boxed{
\text{relative local solves}
\;\longrightarrow\;
\text{drift-corrected aggregation}
\;\longrightarrow\;
\text{one shared proximal step}
}
\]

Its central contribution is not a new proximal operator. It is a way to make the entire optimization process compatible with one. Clients compute smooth approximations under a directly testable relative-error rule, the corrections control client drift, and the server applies the expensive global structure only after aggregation.

That architecture makes composite federated optimization more practical when the regularizer is costly: most computation stays on smooth client objectives, while the shared proximal operation is reserved for a single, coordinated step per communication round.