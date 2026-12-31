<think>
We need craft ~2 pages markdown. Need only info atoms, no invented names/numbers. Unified methodology. Need be careful use only given. Can infer implementation concrete. Explain IRT item response probabilistic, task difficulty discrimination, latent ability, adaptive testing, filter bad questions. Active learning uncertainty and spatial diversity, route human, pseudo label. Process diagnostics intermediate reasoning, transitions, correctness, divergence, factual ignorance vs cognitive failure, prevent compounding. Need connect perhaps pipeline: item bank/evaluation, diagnose, acquisition, update model, adaptive assessment. "only info" no external specifics. Avoid claiming beyond. We can formulate.

Need plain markdown. Two pages perhaps 1200-1600 words? Desired blog. Let's write sections. Ensure no invented method names. Mention probabilistic response perhaps parameterization generic, no equations maybe concrete enough. Could include schematic equation but only info? Deriving interaction okay. "probability of success as function ability difficulty discrimination." Don't introduce unsupported details such as guessing, 2PL maybe not. Active learning pseudo-labeling surrogate evaluation high confidence. Process check intermediate states.

Need distinguish diagnostic errors and factual ignorance. Also AI evaluation. Unified contribution: closed loop, capability-aware, uncertainty-aware, process-aware evaluation and data acquisition. Maybe "a single methodology" title.

No specific names/datasets/numbers. Could say item bank, annotator budget as generic, not invented dataset.

Let's compose technical blog with problem, approach, mechanisms, loop, why works.
</think>
# From Aggregate Scores to Capability-Aware, Process-Diagnostic Learning

## The problem with evaluating an AI system as a single score

Most evaluations reduce an AI system to a small number of aggregate outcomes: correct or incorrect, average accuracy, or a leaderboard position. This view is lossy in three different ways.

First, a raw score cannot reveal what the system actually knows. A difficult task and an easy task both contribute one point to an accuracy total, even though success on the former is stronger evidence of underlying capability. Conversely, a poorly designed or ambiguous question can look like evidence of model failure. The score mixes the system’s latent ability with properties of the evaluation items.

Second, data collection is usually passive. When an annotation budget is limited, a team may select examples according to convenience, availability, or simple random sampling. That may spend human effort on examples the model already understands while overlooking ambiguous cases near its decision boundaries.

Third, endpoint correctness hides how an answer was produced. A wrong output might reflect missing domain knowledge, an invalid intermediate inference, or a failure to carry an otherwise correct step forward. Treating all failures alike makes both diagnosis and remediation unnecessarily vague.

A unified methodology should therefore evaluate at the item, data-acquisition, and reasoning-step levels while preserving the connection between them. The core idea is a closed-loop system:

1. Model capability at the level of individual tasks.
2. Diagnose failures by examining intermediate reasoning states.
3. Use those diagnoses, together with uncertainty and diversity, to select what the system should learn next.
4. Re-evaluate capability and revise the evaluation instrument adaptively.

## The approach: a capability-aware diagnostic learning loop

The methodology begins with an itemized evaluation. Rather than asking only for a final correctness label, the system treats each task as an opportunity to estimate a stable property of the agent: its latent ability.

To make this estimate meaningful, task difficulty and task discrimination are modeled explicitly. Task difficulty captures how demanding an item is relative to the agent, while discrimination captures how strongly successful performance on that item indicates ability. Task performance is then interpreted as a probabilistic interaction between the agent’s latent ability and the characteristics of the item.

This changes the unit of analysis. Instead of asking, “What is the model’s overall score?” the evaluation asks:

- Which capabilities does the model possess?
- Which tasks provide strong evidence for those capabilities?
- Which items are ambiguous, poorly discriminating, or uninformative?
- How confident can the system be about performance on unseen challenges?

The same representation supports adaptive testing. After observing performance on selected items, the evaluation can estimate ability and select subsequent tasks expected to be most informative. This avoids spending evaluation effort on questions whose outcomes barely change the current capability estimate.

The diagnostic layer adds another dimension. For multi-step outputs, the system decomposes the reasoning chain into intermediate states and logical transitions. Each transition can be checked independently for correctness, allowing the evaluator to locate the first point at which the chain diverges from a valid path.

These components form a feedback loop rather than three separate techniques. Capability estimates identify broad strengths and weaknesses. Process diagnostics explain the weaknesses. Acquisition uses uncertainty, diversity, and diagnostic information to decide which examples deserve human attention. New annotations and evaluations then update both the model and the assessment.

## Key mechanism 1: Latent-ability modeling through item response theory

The first component applies a psychometric framework such as Item Response Theory to AI evaluation. Its essential move is to replace a flat benchmark total with a probabilistic model of performance at the item level.

For every task, the evaluation estimates the agent’s latent ability while accounting for the task’s inherent difficulty and its ability to distinguish stronger from weaker performers. A successful response is therefore not interpreted as proof of a fixed level of intelligence in isolation. It is evidence whose informativeness depends on the task.

This formulation provides several practical capabilities.

### Test-invariant capability estimation

An agent that succeeds on difficult, highly discriminating items receives stronger evidence of high ability than one that succeeds only on easy items. Pooling item-level evidence produces a more stable estimate of capability than an aggregate score, because the evaluation is no longer dominated by the particular mixture of tasks included in the benchmark.

The resulting ability estimate can be used to predict performance on unseen challenges when their item characteristics are known or estimated.

### Evaluation-item quality control

Some evaluation questions fail to distinguish capability differences. They may be too ambiguous, too easy, or otherwise poorly informative. Under the item-response model, such questions can be identified and filtered out because their contribution to the capability estimate is weak.

This prevents a flawed evaluation item from being repeatedly interpreted as a model deficiency. It also makes the benchmark less dependent on any single question.

### Adaptive assessment

Because each response updates the ability estimate, task selection can be made dynamically. The system can prioritize items that are expected to resolve uncertainty about the agent’s ability, rather than administering a fixed sequence regardless of what has already been learned.

The outcome is both more accurate evaluation and more efficient use of evaluation effort.

## Key mechanism 2: Information-driven data acquisition

The second component turns evaluation weaknesses into a targeted data-acquisition strategy. Active learning replaces passive sampling with dynamic selection of examples that are most likely to improve the model.

For an unlabeled example, the acquisition process estimates how ambiguous the model’s current treatment of it is. Potential signals include predictive entropy or disagreement among an ensemble. High uncertainty indicates that the model has not settled on a reliable decision, making the example a strong candidate for additional supervision.

Uncertainty alone is not enough. A cluster of near-duplicate uncertain examples may consume the annotation budget without covering new parts of the input space. The acquisition process therefore combines ambiguity with spatial diversity. Diversity discourages selecting semantically redundant examples and encourages coverage of distinct regions, including boundary cases that have not yet been resolved.

The resulting acquisition strategy routes only the most informative examples to an expensive human or oracle annotator. Examples for which the model is already highly confident can be handled through automated pseudo-labeling or surrogate evaluation. This reserves scarce labeling capacity for cases where supervision can materially change the model’s decision boundaries.

The active-learning component therefore optimizes the learning pipeline directly. Its target is not simply “hard examples.” It is the combination of ambiguous and distinct examples whose resolution is most likely to improve the global model.

## Key mechanism 3: Process-level failure diagnosis

The third component addresses reasoning failures that endpoint metrics conceal. Instead of treating a multi-step output as correct or incorrect only at the end, the evaluator identifies the intermediate states and checks the logical transitions connecting them.

A stepwise check localizes the first operational index where the chain departs from a valid path. This is important because an early error can propagate: once one transition is invalid, later statements may be internally consistent but grounded in a false premise.

Process diagnostics distinguish two broad failure modes.

- **Factual ignorance:** the model lacks information needed at a particular step.
- **Cognitive failure:** the model does not correctly perform the transition even when the relevant information is available.

This distinction changes the interpretation of learning errors. A missing fact calls for additional domain knowledge. An invalid inference calls for better reasoning behavior, diagnostic supervision, or correction of the transition. A final answer that is wrong because of a compounding early error should not be treated as evidence of general ignorance throughout the chain.

The process view also supports more precise supervision. Instead of presenting an annotator with only a failed final output, the system can identify the first divergence and focus review on the reasoning behavior that caused it.

## How the mechanisms interact

The full methodology operates as a continuous cycle.

First, the agent completes an itemized set of tasks. Item-response modeling converts these observations into a latent ability estimate, while accounting for item difficulty and discrimination. Low-information or poorly designed items can be removed, and uncertain capability regions can guide adaptive testing.

Next, process diagnostics inspect multi-step outputs. The system localizes the earliest incorrect transition and classifies whether the failure is better attributed to missing information or invalid reasoning.

The diagnosis then informs acquisition. Within regions where performance is weak, the active-learning stage seeks examples characterized by both uncertainty and diversity. Process-level failures can further indicate whether new examples should emphasize factual coverage, reasoning transitions, or otherwise ambiguous boundary cases.

Human or oracle labels are obtained only for the highest-value examples. High-confidence examples may be pseudo-labeled or evaluated through a surrogate, reducing the burden on scarce annotation resources. The resulting data updates the model.

Finally, the system re-evaluates performance at both the item and process levels. Updated capability estimates reveal whether the intervention improved general proficiency or merely addressed particular examples, while process diagnostics reveal whether the underlying reasoning behavior changed.

## Why this works

The methodology combines three forms of signal that aggregate evaluation discards:

- **Item-level evidence** separates latent capability from task difficulty and task quality.
- **Acquisition-level evidence** connects scarce supervision to the examples most likely to improve decision boundaries.
- **Process-level evidence** identifies the exact reasoning transition responsible for failure.

Together they solve a common problem: an AI system cannot be meaningfully improved if its weaknesses are represented only as a single score. The item-response layer provides a stable map of capability. The diagnostic layer explains failures within that map. Active learning uses both explanations to direct the next round of collection.

The result is a closed-loop evaluation and learning process in which tests become adaptive, annotation becomes selective, and feedback becomes process-specific. Most importantly, every component is grounded in the same goal: distinguishing what the system knows from what the evaluation or the system is doing poorly, then directing limited resources toward the changes that most improve its general capability.