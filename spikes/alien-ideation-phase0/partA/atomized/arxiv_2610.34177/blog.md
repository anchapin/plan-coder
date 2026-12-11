<think>
We need write blog methodology only, exclude results/evals. About 2 pages markdown. Need intuitive. Need not mention experimental performance results, but methodology includes schedule and cost model. We can explain derivation and FreezePlan. Need be careful no empirical evaluations. Could include no outcomes. Maybe 1200-1600 words? Two pages ~1000-1400. Structure headings. Mention equations. Paper's methodology has anchor selection based development—avoid empirical claims. We can present rationale, not results. Also cost model details. The user asks convert research paper. We can title. No citations perhaps.

Need distinguish "frozen tokens" and cached steps. Focus how works. Explain full warmup, active/frozen, anchor formula, KV cache, refresh, caching, cost. Error composition maybe methodology rationale, but no evaluation. Cost model. Limitations methodology constraints perhaps global fallback.

Let's draft around 1300 words. Ensure excludes experiments/results/empirical evaluations. We can say "The method assumes..." not report numbers beyond configuration and thresholds. The cost coefficients are empirical-ish method fitting. Requirement methodology only, perhaps include model equation but omit measured fit performance. We can mention hardware-specific coefficients fitted on development runs? That's methodology. No accuracy results. We can avoid 968 etc.

Need explain rectified flow notation accessible. Proposition proof intuitive. Note schedule from fig says tau full steps then decide once, but detailed says first tau=4 full steps and decision uses averaged estimates over them; freezing anchor x0 sigma tau-1. "After four full steps". The abstract result says keeps five full steps including refresh. Cost schedule 4 warmup + refresh = 5 full. Great.

Cache: active tokens use DBCache F1B0 with first-order TaylorSeer δ=.3. Explain cache threshold meaning perhaps relative feature change. DBCache uses threshold, but details unknown. Keep generic.

Anchor: xhat0 = xk - sigma vtheta. Frozen velocity (x-c)/sigma. At Euler update token lands c when sigma reaches zero. Actually formula under Euler: v constant such that x_{k+1}-c scales. Need perhaps indicate update only frozen latent not compute network.

Frozen K/V appended once prefix cache. Active tokens attend. At refresh full step renew anchors and KV.

Decision selection: average ||xhat0-ref|| across four warmups, threshold median+2 MAD, dilation one token, global fallback median >0.5. Median over token distances then MAD. Good.

Cost model equation explain nfull ceiling. FreezePlan budget 5 full total = 4 warm-up + one refresh. If no refresh 4 full.

Potential issue cache step can use active tokens or perhaps DBCache cache only means no transformer compute at all, Taylor extrapolation. Compact step computes active only; cached step uses extrapolated feature for active tokens. State.

Error interaction: not necessary but methodology rationale: conservative threshold because freezing reduces cost. Could explain error additivity observed but that's empirical result excluded. Better frame "The design assumes errors from frozen and cached paths do not scale linearly with their separate errors; therefore validate..." But that's evaluation. We can omit.

Blog post with overview, key insight, algorithm, cost model, schedule, practical takeaways. "What it contributes" not empirical.

Need no results claims. Let's formulate.
</think>
# Freeze What Is Settled, Cache What Is Smooth: A Practical Guide to FreezePlan

Diffusion-transformer image editors are powerful, but they can be surprisingly expensive. A single edit may require dozens of denoising steps, with every spatial token processed at every step.

Two forms of redundancy offer ways to reduce that cost:

- **Temporal redundancy:** features often change smoothly between adjacent denoising steps, so a cache can reuse or extrapolate them.
- **Spatial redundancy:** many edits affect only a small part of an image, so unchanged tokens do not need to be recomputed throughout the entire trajectory.

**FreezePlan** combines these ideas. Rather than treating region freezing and step caching as competing techniques, it uses spatial freezing to lower the cost of every remaining step. That makes it possible to use a more conservative cache without sacrificing the overall acceleration target.

The central lesson is simple:

> Spend full computation only where it is needed, freeze tokens whose destination is already known, and use caching only for the smoothly evolving part of the computation.

## The two sources of acceleration

Imagine a denoising process with 40 steps. A straightforward implementation computes every image token at every step.

FreezePlan replaces this uniform schedule with three different kinds of steps:

1. **Full steps:** every token is computed.
2. **Compact steps:** only tokens in the active edit region are computed.
3. **Cached steps:** active-token features are reused or extrapolated instead of running the transformer again.

The method also freezes tokens outside the edit region. Their latent states are updated mathematically, without another transformer evaluation.

This distinction matters because region freezing does more than reduce the number of tokens. Once a token is frozen, every subsequent full, compact, or cached step becomes cheaper. Spatial savings therefore improve the efficiency of the temporal cache as well.

## Freezing a token without computing it

FreezePlan is built on rectified-flow sampling. At denoising level \(\sigma_k\), the current latent is \(x_k\), and the model predicts a velocity \(v_\theta(x_k,\sigma_k)\). Euler sampling updates the latent as

\[
x_{k+1}=x_k+(\sigma_{k+1}-\sigma_k)v_\theta(x_k,\sigma_k).
\]

The model also provides a one-step estimate of the clean latent:

\[
\hat{x}_0(\sigma_k)=x_k-\sigma_kv_\theta(x_k,\sigma_k).
\]

Suppose a token is frozen at step \(k_0\) and assigned a fixed destination, or **anchor**, \(c\). Instead of asking the transformer what to do with that token at every later step, FreezePlan assigns it the constant velocity

\[
v=\frac{x_{k_0}-c}{\sigma_{k_0}}.
\]

Under Euler updates, the remaining distance to the anchor is scaled by the noise level:

\[
x_k-c=\frac{\sigma_k}{\sigma_{k_0}}(x_{k_0}-c).
\]

Because the final noise level is \(\sigma_K=0\), the token arrives exactly at \(c\):

\[
x_K=c.
\]

This is the mathematical basis of freezing. Once an anchor is chosen, the frozen token has a predetermined trajectory. It no longer depends on how active tokens are computed or cached.

## Choosing where the edit is happening

FreezePlan begins with four full denoising steps. These early steps serve two purposes:

- they provide enough information to identify the edited region;
- they establish a stable estimate of the model’s clean-image prediction.

For each target token, the method averages the distance between its one-step estimate \(\hat{x}_0\) and the reference image:

\[
d_i=\text{average}_k\left\|\hat{x}_0^{(i)}(\sigma_k)-\text{ref}^{(i)}\right\|.
\]

Tokens far from the reference are more likely to be affected by the edit.

The active set is selected using a robust threshold. The method computes the median token distance and its median absolute deviation (MAD). Tokens above

\[
\text{median}+2\times\text{MAD}
\]

are treated as active. The selected region is then dilated by one token to reduce boundary artifacts caused by attention and decoder mixing.

This is not a universal “small edit” detector. A global-style edit may alter most of the image. If the median distance from the reference is greater than 0.5, FreezePlan assumes the edit is global and disables freezing. In that case, the system falls back to the ordinary caching path rather than incorrectly freezing large portions of the image.

## What should happen to a frozen token?

A frozen token needs a destination. One option is to copy the corresponding region of the reference image. Another is to use the model’s one-step estimate of the clean latent, \(\hat{x}_0\).

FreezePlan uses the latter.

This distinction is important because a dense diffusion model may slightly re-render even regions that the user did not request to change. Returning frozen tokens to the reference image preserves the input exactly, but it may differ from what the full model would have produced. The \(\hat{x}_0\) anchor instead lets frozen regions follow the model’s own predicted clean trajectory.

The anchor is selected from the warm-up steps and then held fixed. If the schedule includes a refresh, a later full step computes a new \(\hat{x}_0\) and replaces the old anchor.

## Preserving attention with frozen key-value states

Freezing a latent token is not enough. Active tokens still need contextual information from the entire image during attention.

Qwen-Image-2.1 uses a block-causal prefix key-value cache containing the instruction and reference-image context. FreezePlan extends this mechanism to frozen target tokens:

1. When a token is frozen, its key and value representations are computed once.
2. Those representations are appended to the prefix KV cache.
3. Active tokens attend to the enlarged cache in later steps.
4. The frozen tokens themselves do not pass through the transformer again.

This preserves cross-token context while allowing the spatial computation to shrink. At a refresh, the frozen tokens are recomputed, their anchors are updated, and their K/V entries are replaced.

The method also retains the original distinction between frozen latents and their attention context. A frozen latent follows a predetermined trajectory, but its cached K/V still influences active tokens. The VAE decoder similarly mixes neighboring latent positions, so the final pixel-space error is not strictly separable into independent token errors.

## Adding temporal caching on top

After freezing, only active tokens need temporal acceleration. FreezePlan applies DBCache with first-order TaylorSeer to those tokens.

DBCache determines whether a cached feature can be reused based on a configurable threshold \(\delta\). TaylorSeer goes one step further by forecasting changes from recent feature derivatives instead of simply copying the last feature.

The threshold controls the trade-off between computation and approximation error:

- a lower \(\delta\) triggers more recomputation;
- a higher \(\delta\) allows more caching.

FreezePlan uses \(\delta=0.3\) in its main configuration. The value is conservative because spatial freezing has already reduced the cost of each step. The method does not need the cache alone to deliver the entire speed-up target.

The final schedule has the following shape:

- **Steps 1–4:** full computation for every token.
- **After step 4:** identify active and frozen tokens.
- **Compact steps:** compute only active tokens.
- **Cached steps:** reuse or forecast active-token features.
- **Step 21:** optional full refresh of anchors and frozen K/V.
- **Remaining steps:** continue with compact or cached processing.

The refresh is optional. It can be removed to increase the speed ceiling, but it provides a way to update the frozen region when the active trajectory has moved substantially.

## Why the budget must be split this way

FreezePlan models end-to-end latency as

\[
T=T_{\text{fix}}+n_{\text{full}}C
+n_{\text{comp}}(\bar{\rho}C+o)
+n_{\text{cache}}c,
\]

where:

- \(T_{\text{fix}}\) covers fixed work such as text encoding and VAE decoding;
- \(n_{\text{full}}\) is the number of fully computed steps;
- \(C\) is the cost of a full transformer step;
- \(n_{\text{comp}}\) is the number of compact steps;
- \(\bar{\rho}\) is the mean fraction of active tokens;
- \(o\) is compact-step overhead;
- \(n_{\text{cache}}\) is the number of cached steps;
- \(c\) is the cost of a cached step.

Even if every non-full step were free, the full steps would impose a speed ceiling. In the standard schedule, there are five full steps: four warm-up steps and one refresh. Removing the refresh leaves four full steps and raises the theoretical ceiling.

The model highlights the scheduling principle behind FreezePlan:

> Full steps determine the maximum possible speed-up, while freezing determines how inexpensive the remaining steps can be.

This also explains why region methods with many full steps can struggle to reach aggressive targets. Even when their region selectors identify most unchanged tokens, the irreducible cost of their full steps remains.

FreezePlan therefore does not focus on inventing a better region selector or a more sophisticated cache operator. It uses a simple selector, a standard cache, and an explicit cost model to allocate the computation budget.

## Putting the method together

A complete FreezePlan edit follows this sequence:

1. Run several full denoising steps.
2. Estimate each token’s clean latent with the model’s one-step \(x_0\) prediction.
3. Measure how far those estimates are from the reference image.
4. Mark high-deviation tokens as active and dilate the active region.
5. Fall back to no freezing if the edit appears global.
6. Assign every frozen token an \(\hat{x}_0\) anchor.
7. Update frozen tokens analytically toward their anchors.
8. Store frozen K/V once in the prefix cache.
9. Process active tokens using compact or cached steps.
10. Optionally refresh all anchors and K/V at a later full step.

## The key takeaway

FreezePlan treats acceleration as a joint scheduling problem across space and time.

Freezing is not merely a way to skip obvious work. It creates a cheaper execution environment for the rest of the denoising process. Because active steps become less expensive, the step cache can operate at a more conservative threshold, reducing approximation error.

The resulting methodology is straightforward to apply:

- **freeze what is settled** by giving unchanged tokens a mathematically fixed destination;
- **cache what is smooth** by extrapolating features only for the active region;
- **retain context** through frozen K/V entries;
- **protect the speed ceiling** by minimizing unavoidable full steps;
- **fall back safely** when an edit changes too much of the image.

That combination—spatial determinism for settled regions and temporal approximation for changing regions—provides the core design of FreezePlan.