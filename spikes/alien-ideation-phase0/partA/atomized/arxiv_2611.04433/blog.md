<think>
We need produce blog post ~2 pages, methodology only, no results/evals. Need based paper. Need probably explain intuitive. Need markdown headings. Avoid mentioning empirical results. Main ideas: DPSS channel uncertainty, RPA-WMMSE closed-form scores/incremental, RL PSPCNet scalable architecture/training. We can state motivation without results. Need perhaps around 1200-1600 words? "Approximately 2 pages" maybe 1000-1400. Technical audience. Focus how it works. Need not discuss experiments/results. Can include equations selectively intuitive. Ensure exclusion results. Let's craft polished.

Need perhaps title. Explain system. Method methodology. Maybe diagram in text? Markdown code block? Appropriate.

Let's formulate accurately. Note paper arxiv future but irrelevant.

We need be cautious not to claim outcomes. Can explain intended mechanisms. Include limitations? Maybe not. The prompt says main ideas. We can include "two complementary paths".

Let's write around 1500 words perhaps. 2 pages likely 1200. Include terms.

Important distinction: a posteriori model equation includes alpha h estimate + beta V(m ⊙ g). DPSS based on finite aperture reference covariance, Toeplitz vs DFT circulant. 2D Kronecker.

RPA: expected sum rate lower bound robust WMMSE. Q, W, U; score Gamma = Tr(U_S^H W_SS^-1 U_S), P=... Incremental formula Schur complement and rank-one factor. Mention sequential replacement, acceptance lower bound.

RL: PSN input estimate, stats, alpha noise. autoregressive. Encoder pairwise user features, distance-biased attention. Decoder masks feasibility and selects. MPN selected covariance encoding, state-guided attention, axial attention, predicts mu nu then closed form precoding. TE/scalability. Training: MPN pretrain random positions; joint REINFORCE baseline and entropy.

No empirical eval. Can mention runtime motivation but not measured result. Avoid "improves". Fine.

Need "intuitive" explanations. Let's answer just blog.
</think>
# Robust Wireless Transmission with Movable Antennas: From Optimization to Reinforcement Learning

Imagine a base station equipped with several antennas that can physically move across a small region before each transmission. By choosing antenna positions carefully, the base station can reshape the wireless channel itself—reducing interference, separating users spatially, and creating stronger communication paths.

This flexibility introduces a major design challenge. The system must jointly decide:

1. **Where should each movable antenna be placed?**
2. **How should the antennas beamform to the users?**
3. **How should both decisions account for imperfect channel knowledge?**

This paper develops two complementary solutions: an efficient optimization-based algorithm and a scalable reinforcement-learning framework. Both begin with the same important step: modeling movable-antenna channel uncertainty in a way that reflects the geometry of the antenna movement region.

## 1. The System: Movable Antennas as Spatial Degrees of Freedom

The base station contains \(n_s\) movable antennas and serves \(K\) single-antenna users. Each antenna can occupy one of \(N_s\) predefined grid positions inside a rectangular moving region.

For a chosen position set \(S\), the corresponding antenna locations define a selection matrix \(E\). The received signal at user \(k\) is

\[
y_k = h_k^H E P x + n_k,
\]

where:

- \(h_k\) contains the channel from every candidate position to user \(k\),
- \(E\) selects the active antenna positions,
- \(P\) contains the precoding vectors,
- \(x\) contains the transmitted symbols.

The design objective is to maximize the expected sum rate over the users while satisfying the transmit-power and minimum antenna-spacing constraints.

This is a nonconvex combinatorial problem. Moving one antenna changes the channel seen by every user, the interference structure, and the best precoder. Exhaustively trying every feasible position combination is therefore impractical.

More fundamentally, channel estimates become stale between CSI acquisition and downlink transmission. A robust algorithm must reason about **where the channel is likely to be**, rather than treating the estimate as exact.

## 2. Why the Usual Channel Model Is a Poor Fit for Movable Antennas

The paper uses an a posteriori channel model in which the estimated channel is combined with a spatially correlated random perturbation:

\[
h_k[l]
=
\alpha_k[l]h_k[0]
+
\beta_k[l]V\left(m_k\odot g_k[l]\right).
\]

Here:

- \(h_k[0]\) is the estimated channel over all candidate positions,
- \(\alpha_k[l]\) describes temporal correlation,
- \(\beta_k[l]=\sqrt{1-\alpha_k^2[l]}\) scales the uncertainty,
- \(m_k\) contains long-term statistical amplitudes,
- \(g_k[l]\) contains fresh random channel components,
- \(V\) defines the spatial correlation structure.

The choice of \(V\) is crucial. Conventional massive-MIMO models often use a discrete Fourier transform, or DFT, basis. A DFT representation naturally produces a circulant covariance structure, reflecting the periodic geometry of a large uniform array.

Movable-antenna candidate positions behave differently. They occupy a fixed, finite aperture, and the resulting spatial covariance is generally closer to a Toeplitz structure. A DFT basis imposes periodicity that the movable-antenna channel does not necessarily exhibit.

### Replacing the DFT with a finite-aperture basis

The paper constructs a reference covariance from the spatial-frequency range supported by the candidate grid. For one-dimensional positions with normalized spacing \(\delta\), its entries are

\[
[R_{\mathrm{ref}}]_{m,n}
=
2\delta\,\mathrm{sinc}\left(2\delta(m-n)\right).
\]

This finite prolate matrix is diagonalized by the **discrete prolate spheroidal sequence**, or DPSS. Its eigenvectors \(U_D\) describe spatial patterns that are concentrated within the aperture rather than wrapping periodically around it.

The DPSS basis therefore represents two useful ideas:

- channel correlation decreases with physical separation;
- finite-aperture behavior is preserved without imposing artificial periodicity.

For a two-dimensional rectangular region, separate DPSS bases are constructed along the \(x\)- and \(y\)-axes and combined as

\[
U_{\mathrm{2D}}=U_{D,y}\otimes U_{D,x}.
\]

This gives the a posteriori model a spatial uncertainty representation determined by the actual movement-region geometry.

## 3. An Optimization-Based Solution: RPA-WMMSE

The first approach is called **robust position-adaptive weighted minimum mean square error**, or RPA-WMMSE. It follows a model-driven pattern: convert the expected-rate objective into a tractable robust WMMSE problem, then optimize antenna positions and precoding together.

### Turning expected rate into a robust WMMSE objective

For each user, the expected logarithmic rate is replaced by a lower bound based on the posterior channel model. This lower bound can be expressed through weighted mean-square errors:

\[
\min_{\mu,\nu,E,P}
\sum_{k=1}^{K}\left(\nu_k E_k-\log \nu_k\right).
\]

Here, \(\mu_k\) is a receiver-side equalization coefficient and \(\nu_k\) is a WMMSE weight. For fixed positions and precoding, these variables have closed-form updates.

The remaining difficulty is that \(E\) is discrete: selecting one position set from many possible sets is still combinatorial.

### A score for comparing position sets

The algorithm collects the relevant channel statistics into two matrices:

\[
W=\sum_{k=1}^{K}\nu_k|\mu_k|^2Q_k
+\sigma^2\frac{P_T}{\sum_k\nu_k|\mu_k|^2}I,
\]

and

\[
U=[\nu_1\mu_1\bar h_1,\ldots,\nu_K\mu_K\bar h_K],
\]

where

\[
Q_k=\mathbb E\{h_kh_k^H\}
=
\bar h_k\bar h_k^H+\beta_k^2V\Psi_kV^H
\]

is the channel correlation matrix over all candidate positions.

For a feasible position set \(S\), let \(W_{SS}\) and \(U_S\) be the corresponding selected submatrices. Minimizing the robust quadratic objective over the precoder gives

\[
P(S)=W_{SS}^{-1}U_S.
\]

The resulting objective value can be represented by a single score:

\[
\Gamma(S)
=
\operatorname{Tr}\left(U_S^H W_{SS}^{-1}U_S\right).
\]

A larger score means a better position set. This is the central trick: instead of fully solving the precoding subproblem for every candidate configuration, the algorithm can compare configurations using one matrix-derived score.

### Incremental scoring avoids repeated inversions

Evaluating every full configuration independently would still be expensive. The algorithm therefore updates one antenna at a time.

Suppose the current antenna set is \(S\), and antenna \(i\) is being reconsidered. The other positions form the retained set

\[
T=S\setminus\{s_i\}.
\]

For each feasible replacement \(n\), the paper derives an incremental score:

\[
\Delta_n(T)=\|b_n(T)\|_2^2\kappa_n(T),
\]

where

\[
\kappa_n(T)
=
W_{nn}-w_n^H(T)W_{TT}^{-1}w_n(T)
\]

and

\[
b_n(T)
=
u_n-U_T^HW_{TT}^{-1}w_n(T).
\]

This expression has an intuitive interpretation:

- \(\kappa_n(T)\) measures how much new information candidate \(n\) contributes beyond the retained positions;
- \(\|b_n(T)\|_2^2\) measures how strongly that information improves the precoding objective.

All candidates share the same matrix \(W_{TT}\). By factoring this matrix once, the algorithm can evaluate every feasible replacement without performing a separate inversion for each one. After choosing the best replacement, the precoder is recovered in closed form and normalized to the power limit. The move is accepted only if it improves the rate lower bound.

This gives RPA-WMMSE a structured search: it does not enumerate complete position sets, but repeatedly replaces the least useful antenna with the most promising feasible candidate.

## 4. A Scalable Alternative: PSPCNet

The optimization algorithm still requires repeated position evaluations and precoding updates. The paper therefore introduces a model-driven reinforcement-learning framework called **PSPCNet**.

It has two main components:

1. **PSN**, a position-selection network that chooses antenna locations.
2. **MPN**, a model-driven precoding network that recovers robust precoding.

The important design principle is that learning does not replace the physical model entirely. The network learns how to select positions and estimate key WMMSE parameters, while the final precoder is still obtained through a closed-form recovery equation.

## 5. Learning Position Selection with an Equivariant Network

The position-selection network, or PSN, receives:

- estimated channels over all candidate positions,
- long-term channel statistics,
- temporal correlation coefficients,
- noise power.

It generates the antenna positions autoregressively: one position is selected at a time, and each new choice is conditioned on the positions already selected.

### Encoding user interaction

Under imperfect CSI, the network cannot rely only on individual user channels. It must also represent how users may interfere with one another.

For each candidate position, the encoder constructs pairwise features containing:

- real and imaginary parts of outer products between user channels;
- differences in channel amplitudes;
- differences in statistical channel amplitudes;
- differences in temporal correlation coefficients.

The real and imaginary components jointly preserve both amplitude and relative-phase information. These pairwise features are averaged and fused with each user’s individual features.

All user-level processing uses shared parameters and permutation-invariant pooling. Consequently, reordering the users does not change the learned representation.

### Encoding physical position geometry

After user features are aggregated into position embeddings, the network applies self-attention across candidate positions.

A standard attention score would treat all pairs of positions according to feature similarity alone. The proposed attention adds a distance bias:

\[
A^{(l)}
=
\operatorname{softmax}
\left(
\frac{Q^{(l)}K^{(l)T}}{\sqrt{d_s}}
-
\operatorname{softplus}(\rho_l)D_{\mathrm{pos}}
\right),
\]

where \(D_{\mathrm{pos}}\) contains squared distances between candidate positions.

The bias allows nearby positions to exchange information more strongly than distant ones. This injects the actual geometry of the moving region into the learned representation.

### Autoregressive decoding with feasibility masks

The decoder combines:

- the candidate’s position embedding;
- a global embedding of the entire candidate grid;
- the mean embedding of previously selected positions;
- the candidate’s maximum similarity to the selected set;
- the interaction between the candidate and the current decoding query.

It produces a score for every candidate. A mask then removes:

- positions that are already occupied;
- positions violating the minimum-spacing constraint.

The remaining scores become a softmax distribution. During training, a position is sampled; during inference, the highest-probability feasible position is selected. The same decoder weights are reused at every decoding step, so changing the number of selected antennas mainly changes the decoding length and mask.

## 6. Learning Robust Precoding with the MPN

Once the PSN selects a position set, the MPN predicts the WMMSE parameters \(\mu\) and \(\nu\). These parameters are then used in the established closed-form recovery

\[
P=W_{SS}^{-1}U_S,
\]

followed by power normalization.

The MPN must account for the fact that selecting different positions changes both the effective channel and its covariance.

### State-guided covariance encoding

For every selected antenna, the network extracts five types of covariance features:

1. diagonal entries;
2. the mean diagonal;
3. row means;
4. column means;
5. the global mean.

These provide local, directional, and global descriptions of channel uncertainty.

The features are processed through two branches. A static branch combines all five directly. An attention branch uses the current CSI to determine how much each covariance feature should contribute. A learned gate then fuses the attention output with the static representation.

### Axial attention

The covariance and channel features are subsequently processed by attention along two axes:

- across users;
- across selected antennas.

Rather than constructing a full \((Kn_s)\times(Kn_s)\) attention matrix, axial attention performs these operations sequentially. This preserves the desired permutation properties while keeping the representation scalable.

An attention-based multidimensional invariant module pools the antenna dimension. A final fully connected layer produces the real and imaginary parts of \(\mu_k\) and \(\nu_k\), enabling the robust precoder to be recovered in closed form.

## 7. Training the Two Networks Without Optimal Labels

The framework does not require ground-truth optimal antenna configurations.

### Stage 1: Pretrain the MPN

The precoding network is first trained with randomly selected feasible position sets. This exposes it to a broad range of channel-position combinations rather than overfitting it to one selection pattern.

For each selected configuration, the closed-form precoder is recovered and the resulting sum rate is used as the training loss.

### Stage 2: Jointly train PSN and MPN

The PSN samples a position sequence, and the MPN produces the corresponding precoder. Because discrete sampling blocks ordinary backpropagation through the position choices, the PSN is trained with the REINFORCE policy-gradient method.

A frozen reference network provides a greedy-rollout baseline, reducing gradient variance. Conditional policy entropy is added to prevent the position probabilities from collapsing too early. The entropy coefficient is gradually reduced so training shifts from broad exploration toward higher-quality position choices.

## 8. The Common Idea: Respect Symmetries and Structure

The two approaches share several principles:

- **Model uncertainty explicitly.** Robust design depends on a channel representation that reflects the movable-antenna geometry.
- **Use closed-form structure wherever possible.** WMMSE recovery and incremental scoring reduce repeated numerical optimization.
- **Encode physical relationships.** Pairwise user features capture interference, while distance-biased attention captures spatial geometry.
- **Respect permutation symmetry.** Shared, equivariant processing allows the same learned components to handle different numbers of users and antennas.
- **Separate learning from final mathematical recovery.** The network makes adaptive decisions, while established WMMSE equations provide the precoder.

In short, the paper reframes movable-antenna transmission as a problem of coordinated spatial and statistical reasoning. RPA-WMMSE performs that reasoning through efficient matrix updates, while PSPCNet learns to make the decisions through an equivariant, geometry-aware network and then recovers the precoder using the same robust WMMSE machinery.