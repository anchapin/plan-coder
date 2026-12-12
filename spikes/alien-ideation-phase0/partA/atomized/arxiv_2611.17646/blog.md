<think>
We need craft blog ~2 pages methodology only, no experiments/results/evaluations. Need exclude empirical results and results section. Explain WNN mechanics, binarization, threshold bound, attacks methodology, IDS adaptation perhaps metrics methodology, implications maybe avoid claims from results. Need mention methods and theoretical certificate, clearly not experiments. 2 pages likely 1200-1600 words. Markdown headings.

Need be intuitive technical blog. Don't report results. Include equations. Ensure only methodology. Perhaps title. Cover threat model, architecture, encodings, bound, attack families, IDS evaluation design without outcomes. "What methodology reveals" not results.

We should avoid empirical claims like increased bits leads attack success? Can state mechanism predicts exposure, but not empirical. Also exclude results and empirical evaluations, perhaps controlled comparison design is methodology okay but framing as design. Mention model configs? Probably not necessary, but methods include models.

Let's compose around 1500 words.
</think>
# Binarization Is the Attack Surface in Weightless Neural Networks

Weightless Neural Networks (WNNs) replace floating-point weights and matrix multiplications with binarization, hashing, and memory lookups. This makes them attractive for intrusion detection and other edge workloads where computational resources are limited.

Their apparent robustness can be misleading. A small change to an input often leaves its binary representation untouched, so the WNN behaves exactly as before. But once that change crosses a binarization threshold, it can redirect a memory query and alter the final prediction.

The important lesson is therefore not that WNNs are inherently secure—or inherently vulnerable. Rather, **the binarizer determines which perturbations the classifier can even see**, and should therefore be treated as a central part of the model’s attack surface.

This post focuses on the paper’s methodology: how WiSARD-family models work, how continuous inputs become binary memory queries, how robustness can be bounded, and how adaptive attacks search for threshold crossings.

## How a WNN Makes a Prediction

WiSARD represents each class with a separate *discriminator*. A discriminator does not contain learned real-valued weights. Instead, it contains memory nodes that record binary patterns associated with that class.

Inference follows a simple pipeline:

1. **Binarize the input.**  
   A continuous vector \(x\) becomes a binary code \(z=B(x)\).

2. **Divide the code into tuples.**  
   The bits are grouped into overlapping or non-overlapping subsets \(z_t\), often according to a fixed pseudo-random mapping.

3. **Query each class discriminator.**  
   Each tuple is used as an address into a memory associated with the class.

4. **Count matching tuples.**  
   A tuple contributes to the class response if its memory lookup succeeds.

5. **Select the highest-response class.**  
   The predicted label is
   \[
   \arg\max_c R_c(B(x)),
   \]
   where \(R_c\) is the total response of class \(c\).

Standard WiSARD uses exact RAM tables. A tuple of \(n\) bits can theoretically address \(2^n\) locations. To avoid that memory cost, Bloom WiSARD replaces each RAM with a Bloom filter. Multiple hash functions map a tuple to a smaller bit vector, and the tuple is considered present only when all of its mapped positions are active.

BTHOWeN extends this design with counting Bloom filters, bleaching, hashing, and a data-driven thermometer encoding. With bleaching, inserted patterns increment counters, and a tuple becomes active only when all relevant counters exceed a bleaching threshold.

These details matter because a changed tuple does not simply flip a classifier output. It changes which memory positions are queried. In Bloom-filter models, that query may be affected by hash collisions, false positives, counter values, and bleaching.

## The Threshold-Crossing Mechanism

The paper’s central framework describes how an adversarial perturbation reaches a WNN:

> **Threshold crossing → binary-code change → tuple change → redirected memory query → altered class response**

This chain explains why WNN robustness cannot be reduced to the smoothness or non-smoothness of a conventional neural network.

### Linear thermometer encoding

A linear thermometer divides the normalized range \([0,1]\) into evenly spaced bins. With four bits per feature, the thresholds are

\[
(0.2,\ 0.4,\ 0.6,\ 0.8),
\]

and each input produces a prefix of one bits:

```text
0.15 → 0000
0.30 → 1000
0.70 → 1110
0.95 → 1111
```

The representation is stable when a feature lies far from a threshold because a small perturbation does not change any comparison result.

### Gaussian thermometer encoding

BTHOWeN instead places thresholds according to quantiles estimated from each feature’s training distribution. This allocates more resolution around common feature values.

The thresholds may therefore be densely clustered. A perturbation that crosses one threshold can cross several nearby thresholds at once, changing more bits than a comparable perturbation under linear encoding.

This distinction creates two different forms of stability:

- **Linear encoding** tends to create broad, regularly sized invariant regions.
- **Gaussian encoding** adapts closely to the data distribution but may create narrow transition regions around high-density values.

Neither property is a general robustness guarantee.

## Bounding Threshold Exposure

The paper formalizes the first stage of the attack path using an \(L_\infty\) perturbation budget. Let

\[
\|\delta\|_\infty \le \epsilon,
\]

meaning that no feature can move by more than \(\epsilon\).

For feature \(x_j\), define its *threshold exposure* as the number of thresholds lying within the reachable interval:

\[
H_\epsilon(x)
=
\sum_j \sum_{k=1}^{b_j}
\mathbf{1}\{|x_j-\tau_{j,k}|\le\epsilon\}.
\]

Only thresholds inside that interval can change their comparison outcome. Consequently, the number of changed thermometer bits is bounded by

\[
d_H(B(x),B(x+\delta)) \le H_\epsilon(x).
\]

This produces a useful input-level certificate. If

\[
H_\epsilon(x)=0,
\]

then every perturbation within the budget produces exactly the same binary code. The WNN cannot change its prediction because it receives exactly the same input.

However, this certificate is local. It applies to a particular input and perturbation radius. It does not guarantee robustness farther from that point.

### From changed bits to changed tuples

The binary code is divided into tuples, so not every changed bit necessarily changes a tuple address. Let \(Q_\epsilon(x)\) be the set of tuples containing at least one potentially changed bit. The number of tuple addresses that can change is therefore bounded by

\[
q = |Q_\epsilon(x)|.
\]

This completes the connection between the continuous input space and the discrete memory architecture.

### A response-margin certificate

For a correctly classified input with label \(y\), define the clean response margin as

\[
\Delta(x)
=
R_y(B(x))
-
\max_{c\ne y} R_c(B(x)).
\]

In Standard WiSARD, one changed tuple can change a class response by at most one. Under a perturbation budget capable of changing at most \(q\) tuples:

- the true-class response can fall by at most \(q\);
- the strongest competing response can rise by at most \(q\).

Therefore, if

\[
\Delta(x)>2q,
\]

the true class must remain the winner for every perturbation satisfying the budget:

\[
\arg\max_c R_c(B(x+\delta))=y.
\]

The factor of two accounts for the worst case in which every affected tuple simultaneously hurts the true class and helps the same competitor.

This certificate applies directly to Standard WiSARD’s exact RAM memories. Bloom-filter collisions, counting memories, and bleaching introduce additional response changes, so the bound would need corresponding extensions for those architectures.

## How the Attacks Search for Threshold Crossings

Because WNNs combine binarization, hashing, and discrete lookups, ordinary white-box gradient attacks do not apply directly. The paper therefore uses three complementary methodologies.

### 1. Model-agnostic sensitivity probes

Random perturbations provide a baseline for measuring how frequently incidental noise crosses encoding thresholds.

- **Random \(L_\infty\):** independently add or subtract a fixed amount to each feature, then clip to the valid domain.
- **Random \(L_2\):** sample Gaussian noise, normalize it to a fixed Euclidean norm, add it to the input, and clip.

These probes are not adaptive adversaries. Their purpose is to isolate the sensitivity of the encoding and memory pipeline without optimizing against the target model.

### 2. Query-based simulated annealing

The simulated-annealing attack treats the WNN as a black-box scoring function. Each query returns class responses, allowing the attacker to calculate a candidate’s response margin.

For an untargeted attack, the energy function is

\[
E(x')
=
\frac{\Delta(x')}
{\sum_{c\in C}R_c(B(x'))}.
\]

Because the denominator is positive, the attack succeeds when the energy becomes negative—that is, when the strongest competitor overtakes the true class.

The state space consists of valid inputs within an \(L_2\) ball:

\[
S=\{x'\in[0,1]^d:\|x'-x\|_2\le\epsilon\}.
\]

The key methodological choice is the transition rule. Rather than perturbing pixels indiscriminately, the attack selects a feature and moves it just across one of its neighboring thermometer thresholds. Moves that exceed the perturbation budget are rejected.

This search process directly targets the mechanism identified by the paper. The annealer then applies the usual Metropolis acceptance rule:

\[
P(x'\rightarrow x'')
=
\min\left(
1,
\exp\left(-\frac{E(x'')-E(x')}{T}\right)
\right),
\]

with the temperature gradually reduced to encourage increasingly selective moves.

### 3. Surrogate-transfer attacks

A second route replaces the missing target gradients with gradients from a differentiable approximation.

First, an MLP is trained to imitate the WNN. Training pairs consist of original inputs and soft labels obtained by querying the WNN. A KL-divergence objective encourages the MLP’s output distribution to match the target’s.

Second, standard gradient attacks—FGSM, BIM, MI-FGSM, or PGD—are run against the surrogate. The resulting perturbed inputs are transferred to the original WNN.

The methodology separates two questions:

1. Does the attack successfully fool the differentiable surrogate?
2. Does the resulting example also fool the discrete WNN?

This distinction is important because successful surrogate fooling alone does not imply successful transfer.

## Adapting the Method to Intrusion Detection

For intrusion-detection data, continuous traffic features are normalized to \([0,1]\), categorical variables are one-hot encoded, and perturbations are applied before binarization. The attack families remain the same:

- random \(L_\infty\) probes;
- random \(L_2\) probes;
- FGSM examples transferred from an MLP surrogate.

The IDS methodology also recognizes that ordinary accuracy is inadequate for imbalanced security data. It therefore tracks operational error types alongside accuracy:

- **Matthews Correlation Coefficient (MCC):** summarizes the complete confusion matrix and is less misleading under class imbalance.
- **Attack Success Rate (ASR):** the fraction of malicious samples classified as Normal.
- **False Alarm Rate (FAR):** the fraction of Normal samples classified as malicious.
- **Class-level miss rate:** the fraction of samples from each intrusion category classified as Normal.

These metrics separate two different security failures: evading detection and causing benign traffic to be flagged.

One limitation of this IDS methodology is important: perturbing a normalized feature vector does not necessarily produce realizable network traffic. One-hot constraints, integer fields, protocol relationships, and derived features may all be violated. The procedure is therefore best understood as a classifier-level stress test, not a complete end-to-end network evasion attack.

## The Methodological Takeaway

The paper reframes WNN security around a concrete interface rather than a vague claim that “discretization provides robustness.”

A continuous perturbation only becomes visible to a WNN after it crosses an encoding threshold. That change can then propagate through tuples, hashes, RAM entries, Bloom-filter positions, and bleaching counters. The encoding therefore controls:

- how much of the input space is locally invariant;
- how many bits a perturbation can change;
- how many memory addresses it can redirect;
- which attack strategies are likely to be effective.

The threshold-exposure and response-margin bounds make part of this process mathematically explicit, while random probes, simulated annealing, and surrogate transfer provide three different ways to investigate it.

The practical takeaway is simple: **the binarizer should be designed, tuned, and evaluated as part of the attack surface**, not treated as harmless preprocessing. Coarser encodings may preserve local stability, but discreteness by itself is not a security guarantee.