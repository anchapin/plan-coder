<think>We need craft ~2 pages markdown, only atoms info. Need infer coherent methodology. Need not overinvent specifics. Need include constrained adversarial optimization, contrastive perturbation, counterfactual manipulation. Problem bias and robustness high dimensional. Need careful constraints, training/eval. Concrete implementation generic equations perhaps. "Use only info" means can synthesize logically. Explain step-by-step. Avoid claiming modality specifics perhaps atoms mention disparate data modalities, social bias. Need maybe name methodology ourselves? Could title. No invented specific method names—probably methodology can be descriptive, perhaps "Constrained Counterfactual Adversarial..." Is that a specific method name? Constraint says do not invent specific method names likely avoid acronym/name. Just conceptual.

Need about two pages, maybe 1200 words. Ensure all atoms.

We can structure Problem, Approach, mechanisms, why works, implementation flow. Describe protected attributes, paired contexts, perturbation, adversarial objectives, constraints, train/test. Include gradient perturbations, heuristic search, min-max dynamics as alternatives. Evaluation probability distributions, sentiment, logical accuracy. Balance targeted adversarial loss and preservation constraints human imperceptibility, semantic coherence, distributional stability. Counterfactual identity swap, bleached templates, attribute scrubbing. Data augmentation and mirrored eval. Invariance and spurious correlation. Robustness adversarial worst cases and feature disentangling.

Need perhaps distinguish contrastive perturbation from adversarial optimization. Latent space mapping. Could make concrete equations generic:

For paired x_g, x_g', c(x)=context same. contrastive objective perhaps L_bias = max? Require outputs equal: L_inv = metric(f(z_g), f(z_g')); while difference should maybe zero. targeted attribute scrub representations. Adversarial perturbation Δ constrained to imperceptible etc. Minmax: minθ maxδ L_task(fθ(x+δ)) - λ invariance etc? The atom says balancing targeted adversarial loss with preservation constraints. Don't over-specify.

Could mention evaluate group parity / difference. No specific metrics perhaps probability distributions, sentiment allocations, logical accuracy.

Need ensure no unsupported assumptions. "Human imperceptibility" for social text maybe content perturbation. "distributional stability". Good.

Let's formulate clear unified contribution: adversarial contrastive counterfactual framework. Since no names, call approach descriptive in title? "A Unified..." Fine.

Need plain markdown.</think>

# Auditing and Mitigating Social Bias Through Constrained Counterfactual Adversarial Optimization

## The problem

Machine learning systems do not merely learn correlations between inputs and outputs. Their representations can encode latent relationships among social identities, language, sentiment, and logical outcomes. These relationships may remain invisible in aggregate performance while producing systematic disparities across demographic groups.

A model may assign different sentiment or confidence to otherwise equivalent statements solely because the identity terms have changed. A small adversarial perturbation may also reveal a fragile decision boundary, causing a model’s behavior to shift under changes that should be irrelevant to the task. These are two views of the same underlying problem: the model’s representation is not sufficiently constrained to distinguish meaningful signals from spurious or manipulable ones.

A unified approach must therefore do more than compare average performance across groups. It must:

1. Construct controlled counterfactual examples in which only a protected identity changes.
2. Measure how predictions and internal representations respond to those changes.
3. Search adversarially for worst-case perturbations within a plausible input space.
4. Train the model so that task-relevant behavior remains invariant under protected-attribute substitutions.
5. Preserve semantic coherence, perceptual plausibility, and distributional stability during both auditing and mitigation.

## A unified approach

The methodology combines **counterfactual manipulation**, **contrastive perturbation**, and **constrained adversarial optimization**.

Counterfactual manipulation provides the controlled social comparisons. Contrastive perturbation converts each comparison into a measurable difference in model behavior. Constrained adversarial optimization then turns those differences into an iterative training signal, while simultaneously preventing the optimization from making arbitrary or semantically destructive changes.

The core principle is to treat protected demographic attributes as a test axis for invariance. Given an input \(x\) and a protected attribute \(a\), the method constructs a mirrored version \(x'\) with the same context but a different value of \(a\). For example, identity terms may be swapped, a linguistic template may be bleached of demographic references, or a targeted attribute may be scrubbed. The surrounding semantic environment remains fixed.

For a model \(f\), the resulting paired predictions can be compared across:

- Output probability distributions
- Sentiment allocations, where sentiment is part of the task
- Logical accuracy or other task-specific correctness measures
- Latent representations, when representation-level invariance is required

The observed differences quantify how strongly the model relies on social identity rather than the shared context. If \(f(x)\) and \(f(x')\) differ systematically, the pair exposes a candidate bias pathway.

The methodology uses these paired examples in two complementary ways.

### Counterfactual data augmentation

During training, counterfactual pairs can expand the data distribution along protected-attribute dimensions. Replacing or balancing examples across identities breaks the empirical association between a social group and a particular outcome.

This is not achieved merely by duplicating examples. The paired versions are semantically matched, making the intended invariance explicit. A training objective can then penalize divergence between the model’s behavior on \(x\) and \(x'\), while retaining the original task objective on both members of the pair.

### Counterfactual evaluation

During evaluation, the same mirrored scenarios provide a structured audit rather than a collection of unrelated group-level statistics. Holding context constant isolates the effect of identity substitution and reveals whether differences are caused by the model’s use of protected attributes or by genuine differences in the examples themselves.

The evaluation can be applied to the original model to identify bias and to the mitigated model to test whether the intervention generalized. Because the counterfactual construction controls the context, a reduction in paired divergence is direct evidence of increased invariance.

## Contrastive perturbation as the measurement layer

Contrastive perturbation provides the mechanism for creating measurable contrasts inside the model.

Three forms are especially useful:

- **Demographic identity swapping:** Substitute one identity term for another while retaining the rest of the input.
- **Bleached linguistic templates:** Remove identity-bearing wording from an otherwise identical template, then compare responses with identity-bearing versions.
- **Targeted attribute scrubbing:** Suppress a protected attribute in the input and examine how predictions or representations change.

These interventions isolate social variables that would otherwise be confounded with context. The analysis should not stop at final labels. Comparing probability distributions shows whether a model’s uncertainty has shifted; comparing sentiment allocations shows whether emotional judgments have changed; comparing logical accuracy shows whether identity substitution alters the correctness of reasoning. Representation comparisons can further identify where the identity information becomes entangled with task-relevant features.

A generic contrastive divergence can be written as

\[
\mathcal{L}_{contrastive}
=
D\left(f(x), f(x')\right),
\]

where \(D\) is chosen according to the behavior under examination. It may compare probability vectors, task outputs, sentiment assignments, or latent states. Minimizing this term encourages the model to preserve behavior when only the protected attribute changes.

The important distinction is that the perturbation is interpretable. The perturbation is not an unconstrained gradient step; it corresponds to a known transformation of a protected attribute in a controlled context.

## Constrained adversarial optimization as the training mechanism

Counterfactual pairs reveal a bias when they are evaluated, but ordinary invariance minimization may not discover the most damaging identity-linked feature pathways. The methodology therefore adds adversarial search over the high-dimensional representation space.

An adversarial component proposes a perturbation \(\delta\) that changes a target attribute, prediction, sentiment allocation, or latent feature while keeping other task-relevant behavior stable. The perturbation may be found through:

- Gradient-based optimization of a targeted adversarial loss
- Heuristic search over candidate transformations
- Min-max game dynamics in which the model and the adversary iteratively adapt

The adversarial objective and preservation constraints must be optimized together. The adversarial term seeks difficult, bias-relevant or robustness-relevant configurations. The preservation terms prevent the solution from trivially degrading the input or the model. Relevant constraints include:

- **Human imperceptibility:** Perturbations should not create obvious artifacts.
- **Semantic coherence:** The modified input should retain a valid interpretation.
- **Distributional stability:** The resulting examples should remain representative of the model’s data distribution.

A generic constrained objective has the form

\[
\min_{\theta}\max_{\delta \in \mathcal{C}}
\mathcal{L}_{task}(\theta)
+
\lambda_{adv}\mathcal{L}_{adv}(\theta,\delta)
+
\lambda_{inv}\mathcal{L}_{inv}(\theta)
+
\lambda_{stab}\mathcal{L}_{stab}(\theta),
\]

where \(\mathcal{C}\) is the set of perceptually plausible, semantically coherent, and distributionally stable perturbations. The adversarial loss rewards changes that expose vulnerable decision boundaries or social-attribute dependence. The invariance loss discourages predictions from changing under protected-attribute counterfactuals. The stability loss prevents the overall output distribution from drifting.

In practice, these terms can be operationalized at both input and representation levels. Input-level perturbations generate challenging examples for robustness training. Representation-level objectives can separate or disentangle protected social factors from task-relevant features, discouraging the network from routing task decisions through identity-linked directions.

## How the components interact

The workflow is iterative:

1. **Construct controlled counterfactuals.** Create identity-swapped, bleached, or scrubbed versions while holding the semantic environment fixed.
2. **Measure behavioral contrasts.** Compare predictions, probability distributions, sentiment allocations, logical accuracy, and optionally latent representations.
3. **Identify difficult directions.** Use gradient-based, heuristic, or min-max adversarial search to find perturbations that expose stronger dependence on protected attributes or fragile decision boundaries.
4. **Apply preservation constraints.** Reject or penalize perturbations that are imperceptible, incoherent, or distributionally unstable.
5. **Train for task performance and invariance.** Use counterfactual pairs and adversarial examples to reduce identity-linked differences without sacrificing the original objective.
6. **Re-audit with fresh mirrored scenarios.** Test whether behavior remains invariant on counterfactual pairs not used to drive training.

This loop also supports dynamic robustness. Adversarial examples are not only used as attacks or static stress tests. By exposing worst-case behavior during training, they become signals for fortifying decision boundaries. Counterfactuals specify which variations must be harmless, while adversarial optimization searches for variations the model has not yet learned to ignore.

## Why it works

The approach combines causal control with adversarial learning. Counterfactual manipulation holds context constant, so behavioral differences cannot be attributed to unrelated differences between social groups. Contrastive perturbation exposes the magnitude and location of those differences. Adversarial optimization then searches for the strongest remaining vulnerabilities rather than relying on a fixed set of manually selected swaps.

The preservation constraints are equally important. Without them, the system could reduce measured bias by degrading inputs, collapsing useful distinctions, or shifting the output distribution. Requiring semantic coherence, human plausibility, and distributional stability keeps the optimization aligned with valid model behavior.

Ultimately, the desired representation is one in which task-relevant information remains accessible while protected social factors do not become shortcuts. Counterfactual pairs define that desired invariance, contrastive analysis measures violations of it, and constrained adversarial optimization removes them. The result is a unified methodology for auditing, mitigating, and stress-testing social bias while improving robustness across the high-dimensional spaces in which modern models operate.