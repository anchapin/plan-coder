<think>
We need craft ~2 pages markdown, only atoms. Need infer unified methodology. Need avoid invented specifics. We can frame Provenance-aware calibrated risk-controlled detection? Atom1 text provenance, atoms2 calibration, atom3 conformal. Need connect.

Potential methodology:
A post-hoc statistical assurance layer for text authenticity and reliable decisions.
Step 1 collect human/machine text? Cal data held out labeled provenance and correctness. Evaluate raw LM predictions and distributional signals.
Step 2 forensic feature extraction based divergence from optimal predictability: perturb prompt? "perturbation-induced probability curvature, proxy-model distribution mapping, local variance tracking." Need not overclaim. Compute features: token entropy, local variance, sensitivity/curvature under constrained perturbations, proxy-model likelihoods/ranks/distribution divergence. Compare human/machine.
Step 3 calibrate raw scores with temp/adaptive nonlinear, learned scalars/aux net/stat wrappers. Learn calibration on validation, preserve ranking. Crucial calibration should apply to outputs used for evidence/decision, not necessarily provenance? Could say calibrate relevant probability scores and forensic scores? Atom2 raw output scores logits. Calibration for class certainty. Need use only info. Then conformal risk control compares predictions against held-out calibration dataset, nonconformity scores, construct sets/thresholds. Perhaps for provenance classifier, use calibrated machine score, conformal sets/rejection. The framework turns black-box outputs into guarantees. For provenance determination, class label with calibrated probability and conformal set. But atom1 says forensic divergence. We can combine detector output.

Need be careful distribution-free guarantee true answer captured / error bounded. Provenance labels? Could use conformal to guarantee provenance classification? "true answer" general. We can say candidate provenance decision, if output set contains selected label then accept; otherwise abstain/review. For risk tolerance, reject if nonconformity exceeds threshold calibrated to empirical error rate. These are atom concepts.

Could explain why works:
- feature space captures generator optimization signatures
- calibration aligns certainty
- conformal provides finite sample distribution-free wrapper independent architecture
- separation forensic evidence and statistical guarantee.
Need mention no retraining/architecture changes.

Maybe title.

Question likely expects synthesis. Need not say exact names. About 1000-1300 words? "two pages similar blogs". Plain markdown.

Need only information from atoms. We can include implementation pseudocode perhaps concrete enough. No invented datasets/numbers. Use generic held-out calibration set and prompts. Is human/machine labeled data implied? Atom says compare distributions. For calibration and held-out calibration. We can say partition labeled examples where available, not invent. Could formulate.

Potential concern calibration and conformal use calibration sets; need split sets to avoid leakage. Is that allowed? It follows logically and standard technique, but "use only information" means no unsupported mechanisms. Fine.

Distributional divergence: We don't have actual formula. Can present vector:
d(x) = [mean token entropy, local variance, curvature under prompt-consistent perturbations, proxy distribution distance]. Is "mean token entropy" low entropy smoothness; okay. "syntactic invariance, hypersensitivity to prompt constraints" need include features or tests. Prompt perturbation curvature directly measures. Proxy mapping.

Then raw score s(x) maybe detector probability. Temperature scaling: p=softmax(logits/T). Adaptive variants. But "learned scalars auxiliary networks or statistical wrappers". Mention.

Conformal: nonconformity A_i = 1 - p_y? For candidate label, but could provide generic. We can concretely explain:
for correct label y_i, score q_i=1-p_i(y_i); quantile q. For candidate provenance \hat y, p(\hat y|x)≥1-q and y set {y:p(y|x)≥τ}. Actually conformal prediction sets. Avoid exact formulas? Concrete. If multiclass, nonconformity 1-p(true). Fine.

Risk control: choose threshold from calibration to bound overall error at user tolerance. Need distinguish strict rejection threshold and prediction set. If model output "machine-generated" etc.

How provenance classifier built from features? Logistic model perhaps unsupported and invented method name; avoid naming. "Combine features into raw score" with learned detector. Could be black-box. Need likely train supervised classifier. This is natural but atom doesn't explicitly say. Yet methodology needs. Say "fit a detector" on feature vector; not specific name.

Could calibration potentially distort forensic ranking? Temperature preserves rank. Good.

Need no "specific method names" means conformal is in atom, temperature scaling etc okay. Do not invent method name. Title generic.

Let's write with sections:
Problem
Approach
1. Extract optimization fingerprint
2. Turn scores into calibrated evidence
3. Add distribution-free decision guarantee
4. Audit maybe.
End-to-end pipeline perhaps list.

Explain outputs:
- continuous authenticity score/probability
- set of admissible provenance labels
- abstention/rejection
- empirical error bound.

Need mention human burstiness and hierarchical logic. Include low entropy smoothness, syntactic invariance, prompt hypersensitivity.

"Proxy-model distribution mapping": evaluate same text under proxy LMs, map probability mass and compare. "local variance tracking": token-level entropy variance across positions. "perturbation-induced probability curvature": perturb prompts under constraints and measure how likelihood/distribution bends.

Potential issue machine-generated content "local probability maxima" and sequential token optimization. Explain.

Calibration uses actual empirical accuracy: optimize temperature etc on validation against correctness labels. For provenance classifier, actual correctness is true provenance label. For other outputs, task correctness. The unified methodology perhaps general AI output. We can make calibration generic: labels and correctness where available.

Conformal set guarantees if true label exchangeability assumptions? Atom doesn't mention exchangeability, but distribution-free implies calibration assumptions. "distribution-free" not assumption-free; perhaps mention under calibration distribution. But only info. Better "under the conditions required for conformal guarantee" too vague. Could say "on held-out calibration data." They want why works. Avoid extra.

Risk threshold: choose threshold so empirical controlled risk ≤ tolerance. Mathematically conformal risk control. State guarantee as atom.

Could calibration happen before conformal and preserve ranking, nonconformity meaningful. Yes.

Need perhaps distinguish probability calibration does not itself guarantee; conformal adds.

Let's ensure all atom details:
1 provenance forensically determined divergence optimal LM predictability. machine sequential optimization, local maxima. fingerprints low entropy, syntactic invariance, prompt constraint sensitivity. Techniques all 3. Human high entropy burstiness/hierarchical logic.
2 temp scaling and adaptive/nonlinear variants, logits to calibrated probs, learned scalars aux networks statistical wrappers, align actual accuracy/data uncertainty, ranking unchanged.
3 conformal/risk control, compare new predictions against heldout calibration, nonconformity, prediction sets/strict rejection, true answer captured/error bounded, no retraining.
All included.

Could use formulas:
z raw detector score. p=softmax(z/T) simplest. More flexible g(z).
Nonconformity for labeled z: a_i=1-\hat p(y_i|x_i). q empirical quantile.
Set C(x)={y: p(y|x)≥τ_q}; but relation to 1-q. We can explain generally not exact. Standard split conformal classification set q where score true label 1-p(y). Candidate accepted if score <= q, equivalent p(y)>=1-q. This is concrete.

For binary provenance label, set can contain human/machine or neither, abstention. Risk threshold can separately bound misclassification.

But if output is binary and set includes both, accept/review. If set singleton, label. If set empty reject. Strict threshold may be threshold p selected. Great.

Calibration leakage: use heldout set; fit calibrator on validation, conformal on separate calibration. Need empirical accuracy. Could mention "use separate partitions" to preserve validity. This is standard but not explicitly atoms. Fine.

"calibration set" same for conformal, but calibrator fitting requires another. We can say validation set for temperature, held-out calibration set for conformal. No invented dataset.

We need technical blog style. Around 1200 words. Plain markdown. Let's draft elegantly.

Maybe phrase methodology "a post-hoc provenance-and-assurance layer" unified research contribution. Does it solve identifying machine generated content safely. Atom2 general ML. The calibration could calibrate any black-box outputs, not just provenance. But methodology should explain all together. Use detector's confidence.

Problem: LLM detectors overconfident and no statistical guarantee. Existing forensic scores are brittle? Need infer. Say question isn't just "is text machine generated?" but "how much trust and what action?" That unifies.

Approach:
three-stage pipeline:
- Forensic representation
- calibration
- conformal decision.
Maybe mention can be applied to other black-box outputs.

Step 1 details.
Step 2 details.
Step 3 details.

End-to-end:
For x:
1 compute vector d(x)
2 map via detector to logits
3 calibrate
4 compute conformal set/threshold
5 action.
For fitting:
- labeled examples.
- fit detector on one partition
- calibrator on validation
- conformal calibration held out.
Could there be no training architecture changes? Detector perhaps requires training. Constraint conformal no architecture changes. Method can fit post-hoc calibrator. Atom3 says no architecture changes/retraining for conformal, not whole method. Fine.

Potential "use only info" don't claim detector generalizes across generators. Avoid.

Let's formulate guarantee carefully:
"For a candidate label y, accept only when its calibrated nonconformity score falls below the calibration quantile. If label is unique in set, classify; if multiple, review; if none, reject. Under the conformal construction, the true label is captured at the stated coverage level." User-defined risk tolerance perhaps if strict threshold.
"Alternatively choose rejection threshold so controlled overall error remains within epsilon."

No numbers.

Why works:
- optimization leaves statistical traces
- calibration makes confidence comparable
- conformal doesn't try to prove detector perfect, controls residual risk
- composition preserves evidence and adds assurance.

No invented names. Title perhaps "From Machine-Written Fingerprints to Risk-Controlled Provenance Decisions". Fine.

Need mention hierarchical logic human. Yes.

Let's ensure plain markdown, no code block.

Let's answer.
</think>
# From Machine-Written Fingerprints to Risk-Controlled Provenance Decisions

## The problem

Detecting whether a text was written by a person or generated by a machine is not merely a binary classification problem. Even when a detector identifies the likely source correctly, its confidence may be poorly calibrated, and its errors may have no explicit statistical bound. A system that simply emits “human” or “machine” therefore gives users more certainty than the underlying evidence supports.

The deeper issue is that machine-generated text is produced through sequential token optimization. At every step, the generator favors locally probable continuations. This optimization leaves measurable statistical traces: unusually smooth probability landscapes, low-entropy token sequences, consistent syntactic patterns, and strong sensitivity to prompt-level constraints. Human writing tends to exhibit the opposite characteristics, including bursty variation and more idiosyncratic, hierarchical reasoning.

A coherent solution should therefore do more than score provenance. It should:

1. Extract statistical evidence of machine involvement.
2. Convert the detector’s raw output into an honest probability.
3. Add a distribution-free guarantee for the final decision.

This can be implemented as a post-hoc assurance layer around an existing text model or provenance detector.

## The approach

The proposed pipeline has three connected stages:

### 1. Build a forensic representation of the text

For each text, we construct features based on how closely its behavior resembles the probability structure of optimized language-model output. Rather than relying on a single surface artifact, the representation combines several complementary measurements.

**Perturbation-induced probability curvature.**  
The text is evaluated under controlled prompt or context perturbations. Because machine-generated text concentrates around local probability maxima, its likelihood and output distribution can respond to such perturbations in a distinctive way. Measuring the curvature of that response captures whether the text remains unusually stable under semantically consistent changes or moves in ways more characteristic of human-authored language.

**Proxy-model distribution mapping.**  
The text is mapped into the predictive distributions of one or more proxy language models. Relevant signals include where probability mass is concentrated, how concentrated it remains across positions, and whether unusual lexical or syntactic choices receive meaningful probability. A text that repeatedly occupies high-probability regions is more consistent with sequential optimization; one containing lower-probability, idiosyncratic choices is more consistent with human authorship.

**Local variance tracking.**  
Token-level uncertainty is tracked rather than collapsed into a single average. Machine-generated prose often has low-entropy smoothness: each token follows naturally from its predecessor with limited surprise. Human text commonly contains higher local variance and burstiness. The sequence of these variations provides evidence that the detector can aggregate without pretending that any one token is decisive.

The resulting feature vector captures three related signatures: low-entropy smoothness, syntactic invariance, and hypersensitivity to prompt constraints. A lightweight detector can then convert this forensic representation into raw provenance logits.

This stage establishes the evidence, but it does not yet establish how trustworthy that evidence is.

### 2. Calibrate the detector’s confidence

Raw logits often exaggerate certainty. A score of 0.99 may correspond to an empirical accuracy far below 99%, while a lower score may still be the more reliable ranking among available outputs.

We therefore transform the raw scores into calibrated probabilities. The simplest transformation is temperature scaling:

\[
p(y\mid x)=\operatorname{softmax}(z_y/T),
\]

where \(z\) is the raw detector output and \(T\) is learned from data showing the detector’s actual correctness. When a single global temperature is insufficient, the same role can be played by adaptive or non-linear variants: learned scalars, auxiliary networks, or statistical wrappers that shape the score distribution according to its observed reliability.

Calibration is learned against empirical correctness, so predicted certainty reflects both the model’s observed accuracy and the uncertainty inherent in the examples. It also preserves the ranking of predictions: the most strongly supported provenance class remains the most strongly supported class after transformation.

This distinction matters. Calibration does not create forensic evidence; it makes the evidence interpretable. A calibrated probability of machine authorship can now be compared with calibrated probabilities more generally, rather than treating an arbitrary network activation as a probability.

### 3. Convert confidence into a statistical decision

Calibration improves honesty, but it does not by itself provide a finite-sample guarantee about the eventual error rate. That guarantee comes from conformal prediction and risk control.

Using a held-out calibration set, we measure how well the calibrated system behaved on known examples. For each calibration example, a nonconformity score is computed from the probability assigned to its true label. The distribution of these scores reveals what threshold the current system needs to meet to be reliable enough.

For a new text, the same score is computed for each candidate provenance label. The conformal construction then produces one of two decision forms:

- **A prediction set** containing every label whose nonconformity score falls within the calibrated boundary.
- **A strict rejection threshold** beyond which predictions should not be accepted automatically.

Operationally, a unique label in the prediction set can be returned as the provenance decision. Multiple labels can trigger review, while an empty set can trigger rejection or abstention. Alternatively, the threshold can be selected so that the overall error rate remains below a user-defined risk tolerance.

Crucially, this stage does not require changing the underlying model or retraining it. It wraps the calibrated black-box output in a statistical guarantee: the true answer is captured by the prediction set, or the system rejects cases outside its controlled risk boundary.

## Putting the pieces together

The complete methodology can be implemented as follows.

### During fitting

1. Construct forensic features for each labeled text using perturbation curvature, proxy-model distributions, and local variance.
2. Fit the provenance detector and obtain raw logits.
3. On validation data, fit a temperature-scaling, adaptive, or non-linear calibrator against observed correctness.
4. On a separate held-out calibration set, compute nonconformity scores and derive the conformal prediction-set boundary or risk-controlled rejection threshold.

### At inference time

1. Compute the forensic feature vector for the incoming text.
2. Obtain the detector’s raw provenance logits.
3. Transform those logits into calibrated probabilities.
4. Compute nonconformity scores under the conformal rule.
5. Return a provenance label, a set of admissible labels, or a rejection according to the calibrated decision boundary.

The output is therefore richer than a conventional detector label. It includes calibrated evidence, explicit uncertainty, and a statistically controlled action.

## Why the combination works

Each stage solves a different failure mode.

The forensic stage looks for the mathematical consequences of sequential token optimization. It is grounded in the observation that machine-generated text gravitates toward local probability maxima, while human writing contains burstiness and idiosyncratic structure that optimization tends to suppress.

The calibration stage repairs the mismatch between internal scores and empirical reliability. It ensures that “very confident” means “historically accurate at the rate implied by this confidence,” rather than merely “large logit.”

The conformal stage adds a guarantee that calibration alone cannot provide. It accounts for the finite calibration evidence and turns that evidence into prediction sets or rejection rules with bounded error.

Together, they form a unified principle: **generate statistically meaningful evidence, express that evidence honestly, and make the final action conditional on a calibrated risk guarantee**. The result is not merely a machine-text detector, but a post-hoc provenance system capable of distinguishing evidence from certainty and uncertainty from safe decision-making.