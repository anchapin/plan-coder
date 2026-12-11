<think>
We need produce ~2 pages methodology only, markdown. Need not mention experiments/results. Explain intuitive technical blog. Need careful headings. Around 1200-1600 words perhaps. Focus how works. Exclude empirical eval/results. No results language. We can mention complexity/method, limitations maybe methodology only. Need be faithful.

Need perhaps title and intro, pipeline, masks NCC, heading, sparse posterior, GM-BF, consensus, front-end compatibility, online behavior, summary. About 2 pages maybe 1300 words. Avoid saying "beats". Include equations accessibly.

Let's draft polished. Ensure not include experimental outcomes. Could state design rationale, complexity. The task asks blog post. No citations perhaps paper title. We can name PadLoc. Need intuitive.

Need explain orientation histogram tracker perhaps enough. Masked NCC semantics critical. Consensus raw fields and healing.

Let's formulate equations perhaps simple. A technical blog audience. Explain target three states weighted mask: wall hit, free, unknown. Reference premasked interior.

Heading candidates from Hough and histogram correlation with EMA tracker and mirrors.

NCC field via FFT O(N log N), overlap threshold. Sparse top K via NMS, softmax weights, Hessian covariance.

GM-BF moving pose: predict, gate, update mixture, prune moment match cap 10, process noise. Relative only and drift issues.

Consensus: align fields using MAP relative shifts, heal big jumps with odom. center fields support, sum and eligibility count. absolute anchor. Running sum bounded.

Pose recovery. lag.

Window coupling: W/S. Front ends modular.

No experiments/results. Perhaps "Why it differs from dense grid" okay methodology, no empirical. Mention O(K) state vs dense grid, matching complexity. Ensure "two pages" perhaps 1500.

Let's answer only post.
</think>
# PadLoc: Floor-Plan Localization Without Training a Localization Model

Imagine taking a phone through a building whose floor plan you already have. Instead of reconstructing a dense 3D map, you want to answer a simpler question: **where am I inside that plan?**

PadLoc is a training-free localization back-end designed for exactly this task. It accepts per-frame depth profiles and relative planar odometry, then estimates the sensor’s position and orientation against a known floor plan.

Its central idea is to treat localization as **partial geometric registration** rather than as a dense probability search over every possible pose.

The workflow can be summarized in six steps:

1. Convert depth measurements into small 2D wall observations.
2. Estimate a compact set of plausible headings.
3. Match each observation window against the plan using masked correlation.
4. Extract a few promising pose hypotheses instead of keeping a dense grid.
5. Track those hypotheses with odometry using a Gaussian-mixture filter.
6. Combine the raw correlation fields to determine the trajectory’s absolute anchor.

The result is a modular back-end: the depth front-end may be learned or sensor-based, while the localization logic itself contains no trained parameters.

---

## 1. Turn Depth into a Miniature Floor Plan

Let the reference floor plan be a rasterized wall map \(R\), with a binary mask \(M_R\) indicating the building interior.

The incoming sensor produces a depth profile \(d_t\): a set of distances, one for each viewing direction. PadLoc projects each column along its bearing into a local 2D scan. Every cell in that scan has one of three meanings:

- **Wall hit:** The ray encountered a wall. This cell receives a high weight of \(w_{\text{wall}}=55\).
- **Observed free space:** The ray passed through this cell without hitting a wall.
- **Unobserved:** The ray did not cover this cell, so it provides no evidence.

This distinction is important. An observed-free cell should disagree with a reference wall, while an unobserved cell should simply be ignored. Treating both as zeros would incorrectly reward places where the sensor failed to see anything.

Depth uncertainty can also be used at this stage. If a front-end reports an estimated depth uncertainty \(\hat{b}\), columns whose uncertainty exceeds 0.30 meters are discarded before rasterization.

---

## 2. Replace Exhaustive Rotation with a Heading Shortlist

Searching over every possible orientation would make matching unnecessarily expensive. PadLoc instead exploits the structure of most indoor floor plans: walls tend to follow a small number of dominant orientations.

A causal pre-pass periodically accumulates recent scans and fits wall segments using a Hough transform. The lengths of those segments are accumulated into a histogram of wall angles modulo \(180^\circ\). Cross-correlating this histogram with the same kind of histogram for the reference plan estimates the rotation between the odometry frame and the map frame.

A lightweight tracker follows these rotations over time. It uses a smoothed von Mises mixture and exponential moving average with forgetting, so the heading estimate can adapt without requiring the full trajectory. Each surviving orientation is then expanded with its \(180^\circ\) counterpart.

The result is a compact candidate set

\[
\Theta = \{\theta_b\}_{b=1}^{B},
\]

where \(B\) is typically around four rather than a full 360-degree sweep.

These candidates represent directional wall families, not merely axis-aligned lines. That distinction helps preserve information about which side of a corridor or wall the sensor is on.

---

## 3. Match the Window with Masked NCC

PadLoc fuses a short sequence of depth frames into a target window \(w\). For each heading candidate \(\theta_b\), it rasterizes the target into:

- \(T^{bw}\): the target values, with walls represented by ones and free space by zeros;
- \(M^{bw}\): the validity mask, with wall cells weighted more heavily than observed-free cells.

The target is then compared against the reference at every possible translation using **masked normalized cross-correlation**.

In simplified form, the score for a translation \(p\) is

\[
\operatorname{NCC}^{bw}(p)
=
\frac{
\operatorname{covariance}(R, T^{bw}\text{ shifted by }p)
}{
\sqrt{
\operatorname{variance}(R\text{ over overlap})
\operatorname{variance}(T^{bw}\text{ over overlap})
}
}.
\]

The important detail is that all means, variances, and covariance terms are computed only over the overlapping observed cells. An unobserved target cell therefore contributes neither a positive nor a negative score.

This masked formulation lets PadLoc register incomplete scans. For example, a sensor may see only two walls of a room, while the floor plan contains the entire room.

The implementation computes the field with FFT-based correlations. Each term requires a constant number of FFT operations, giving an overall matching cost of

\[
O(HW\log(HW))
\]

for a plan with \(H \times W\) cells. Reference FFTs can also be cached.

Translations with less than 70% of the best possible overlap are rejected, since their normalized scores would be based on too little evidence. The remaining values form a complete correlation field

\[
F^{bw}(p)=\operatorname{NCC}^{bw}(p).
\]

Crucially, PadLoc does not retain only the maximum of this field. The entire surface contains information about alternative, nearly equivalent placements.

---

## 4. Convert the Correlation Field into Sparse Hypotheses

A dense translation field can still be converted into a compact set of observations.

PadLoc applies non-maximum suppression to the field and keeps its top \(K\) local maxima, with \(K\leq 10\). Each peak becomes an observation

\[
z_i=(\lambda_i,\mu_i,\Sigma_i),
\]

where:

- \(\mu_i\) is the integer map cell of the peak;
- \(\lambda_i\) is a softmax-normalized score;
- \(\Sigma_i\) describes the local uncertainty around the peak.

The covariance comes from the Hessian of the correlation surface at the peak. A sharp peak produces a small covariance; a flat peak produces a broad one. If the Hessian is not negative-definite or the peak lies near the crop boundary, the method falls back to an isotropic uncertainty.

This converts the raw matcher output into a multi-hypothesis observation suitable for Bayesian filtering.

---

## 5. Track Relative Motion with a Gaussian-Mixture Filter

The top-\(K\) peaks describe where the current window might be located, but odometry describes how that window moved since the previous one.

PadLoc models the current pose distribution as a mixture of Gaussian components:

\[
G_w=\{(W_h,m_h,P_h)\}_{h=1}^{H}.
\]

At each window step, every component is:

1. shifted by the odometry displacement;
2. inflated by a process-noise covariance that grows with elapsed motion.

The predicted components are then associated with the new NCC observations. Before an observation is admitted, it must pass a squared Mahalanobis gate against the current dominant component:

\[
(\mu_i-m_\star)^T P_\star^{-1}(\mu_i-m_\star)\leq 16.
\]

Accepted observations update the mixture through Gaussian-product updates. Components that become redundant are pruned and merged, and the mixture is capped at 10 components.

The gate is deliberately wide, but it uses the dominant component’s covariance rather than adding the observation covariance. This prevents flat, uncertain correlation peaks from becoming easier to accept merely because they claim to be uncertain.

The Gaussian-mixture filter therefore plays the role of a **relative tracker**. It aligns successive windows and rejects observations that are inconsistent with the current motion history.

It does not, however, establish the trajectory’s absolute map anchor. That is the job of the next stage.

---

## 6. Use Consensus to Find the Absolute Anchor

The filter can gradually drift, and an individual correlation field may be ambiguous. PadLoc addresses both problems by combining the **raw correlation fields** from all windows.

First, the filter’s maximum-a-posteriori sequence supplies relative shifts between adjacent windows. These shifts tell PadLoc how to align the correlation fields in a common coordinate system, but not where that coordinate system belongs on the map.

Small disagreements between the filter and odometry are tolerated. If a filter step differs from the odometry step by more than 0.3 meters, PadLoc “heals” that step by replacing it with the odometry step. This avoids letting a large incorrect association distort the alignment of later fields.

Each field is then:

1. centered over its own valid support;
2. cyclically shifted into the current frame;
3. added to a running consensus sum.

A second running sum counts how many fields support each location. Only cells with sufficient support—generally at least half of the accumulated windows—can become the consensus answer.

The maximum of this consensus surface identifies the current window’s absolute location. Subtracting the cumulative odometry displacement gives the initial anchor:

\[
a=p_\star-c_N.
\]

Every pose can then be reconstructed as

\[
\hat{x}_t=a+c_t.
\]

Because the consensus sums are updated incrementally, their storage does not grow with trajectory length. Likewise, the mixture contains at most 10 components. PadLoc can emit poses online at a bounded lag while retaining enough past evidence to improve later readings.

---

## 7. Matching the Window to the Sensor Front-End

The fusion window \(W\) and stride \(S\) determine how quickly poses are emitted and how much odometry drift can accumulate before matching.

For per-frame depth, PadLoc uses a five-frame window and a five-frame stride, so every frame contributes to exactly one target. For a front-end that reconstructs depth in fixed batches, the window is set to the batch length. This prevents a fused target from combining incompatible pieces of two separate reconstructions.

The same back-end can therefore consume:

- learned monocular depth;
- LiDAR depth;
- RGB-D depth;
- ray-cast depth;
- multiview reconstruction depth.

Only the relative planar motion must also be available, whether from wheel odometry, LiDAR scan matching, or visual-inertial odometry.

---

## The Key Design Choice

PadLoc replaces a persistent dense \((x,y,\theta)\) posterior with three smaller representations:

1. **A masked NCC field** for geometric evidence.
2. **A bounded Gaussian mixture** for relative tracking.
3. **A running consensus sum** for absolute anchoring.

The division of labor is the main insight. The matcher is good at comparing geometry but may produce several plausible placements. The filter is good at following motion but can drift. Consensus is good at identifying the placement supported by many windows but needs their relative alignment.

By giving each component the task it handles best, PadLoc avoids both the computational weight of dense filtering and the fragility of relying on a single per-frame correlation maximum. Its back-end remains training-free, bounded in state, and independent of the particular sensor used to produce depth.