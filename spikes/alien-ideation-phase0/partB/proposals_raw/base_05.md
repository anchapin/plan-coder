<think>
We need craft ~2 pages markdown, only atoms. Unified methodology. Need explain IRT, global long context tasks, permutation debias. Ensure no invented specifics. We can name generic methodology, no specific method names. Plain markdown. Need maybe headings. Discuss item bank, latent ability, difficulty discrimination, adaptive testing, global tasks dispersed evidence, symmetric permutations, aggregation, filtering, integration pipeline. Avoid claims outside atoms. Can mention probabilistic model. Technical but only info given. We can infer. Need perhaps distinguish task item. Mention filtering poorly designed questions based psychometric properties. Adaptive prediction. Global tasks to prevent shortcuts. Position bias neutralization. End-to-end.

Need be careful "test invariant" perhaps item response. Define theta and item params, probability. We can write equation p(correct)= logistic(a(theta-b)); perhaps allowed from IRT concept, concrete. Only info atoms. That formula is standard, but "use only information" means no outside details perhaps equation is elaboration. Fine, no specifics. Need no invented names. Let's compose around 1300-1600 words? Two pages ~1000-1400. Clear.

Also pairwise/multiple choice and ordering. For long context items perhaps evaluation responses transformed correctness so IRT applies. Need state unified contribution: psychometrics for evidence-grounded long-context reasoning under presentation artifacts.

Could mention item design filtering based fit, difficulty/discrimination. Is fit explicitly? "identify and filter poorly designed questions" yes, but exact fit stats not specified. Say diagnostic behavior, not invent. Adaptive testing selects likely informative tasks.

Global non-decomposable tasks require aggregation, structural sequencing, logical synthesis scattered points. This prevents point retrieval and keyword shortcut.

Symmetric permutation each candidate across inverted/cyclic orders. Majority etc. Aggregating. Consistency filtering.

IRT after debiasing scores? Pipeline perhaps debias first at raw item responses, then calibrated ability. We need connect. For each presentation, correctness scored. Average produces item-level score? Binary items perhaps permutation ensemble yields score/prob. Could be 0/1. Do not overcomplicate. The methodology evaluates each prompt variant and aggregate response/consistency, then feed into probabilistic model. Item difficulty/discrimination estimated from responses. But IRT and permutation ordering interaction.

Potential issue task difficulty and discrimination measured under presentational noise; repeated variants can enrich observations. State calibration must use debiased response. Yet discrimination of task content. Maybe first design suite, then symmetry, then psychometric calibration. Use response matrices.

Let's deliver.
</think>
# Measuring Robust Long-Context Reasoning with Psychometrics and Symmetric Evaluation

## The problem

Benchmark scores are poor measurements of advanced language-model capability. They compress many different behaviors into a single number, making it difficult to distinguish genuine reasoning from task design artifacts. Three problems are especially important when evaluating long-context systems.

First, raw accuracy confounds model ability with task difficulty. A model may answer an easy item correctly for the wrong reason, or fail a difficult item despite possessing the underlying capability. Aggregate scores therefore do not transfer reliably to unseen challenges.

Second, long-context evaluation often rewards shallow retrieval. If a question can be answered by locating one phrase, it may succeed without testing whether the model can combine evidence distributed across an entire document.

Third, prompts introduce structural artifacts. Models may prefer an answer because it appears first, appears last, or is assigned a particular label. Such positional preferences can be mistaken for semantic preference or reasoning quality.

A unified evaluation methodology must address all three issues. It should use difficult, globally integrated long-context tasks; remove presentation-order effects through symmetric testing; and model performance psychometrically so that conclusions depend on latent capability rather than benchmark-specific scores.

## The approach

Construct each evaluation item as a non-decomposable, long-context reasoning problem, present it under multiple symmetric candidate orderings, aggregate the resulting responses, and treat the resulting item-level evidence as an observation in an Item Response Theory model.

This produces two complementary layers of measurement:

- **Content measurement:** Does the item require genuine synthesis across dispersed evidence?
- **Presentation control:** Is the result stable across irrelevant changes in answer order?

The output is not merely an accuracy rate. It is an estimate of the model’s latent proficiency, together with diagnostics about the difficulty and discriminability of individual evaluation items.

## Building globally integrated evaluation items

A long-context item should not be solvable by retrieving a single contiguous passage. Instead, its answer should depend on multiple pieces of evidence distributed across the input.

To construct such an item, the evaluator identifies facts that are individually incomplete but jointly informative. The correct response then requires one or more of the following:

- Aggregating several relevant details.
- Establishing the structural sequence of events or relations.
- Logically synthesizing evidence that points toward the same conclusion.

The item is designed so that locating the correct keyword is insufficient. A shortcut system may identify relevant passages yet still fail when it cannot organize and combine them.

This design is essential to the psychometric stage. If an item can be solved through a shallow heuristic, success measures familiarity with the surface form of the task rather than the intended long-context reasoning capability. Such items may appear easy for all models and may fail to discriminate between them.

Global reasoning items therefore provide the substantive evidence that the later ability model is meant to explain. They broaden evaluation from point retrieval to document-level comprehension and multi-step deduction.

## Neutralizing positional bias with symmetric permutations

Every multiple-choice or pairwise item is evaluated under a set of candidate permutations that deliberately break the association between semantic content and presentation position. The permutations may invert the original order or rotate it cyclically.

For each permutation, the evaluator records the model’s answer and whether it matches the reference answer. A candidate therefore appears in different structural positions across trials, including otherwise equivalent first, middle, and last positions.

The permuted responses are then combined using one of several consistency mechanisms:

- **Averaging** produces a stable item-level result from repeated judgments.
- **Majority voting** selects the answer most frequently selected across symmetric variants.
- **Consistency filtering** retains only responses or items for which the model’s selections remain sufficiently stable under reordering.

This step separates two signals that a single presentation would conflate. A semantically justified preference should persist when order changes. A positional preference should oscillate as candidates move.

Symmetric testing is particularly useful for pairwise comparisons and multiple-choice tasks, where arbitrary labels and sequential placement can otherwise determine the result. It also improves the quality of downstream psychometric estimation: the model is less likely to receive credit or be penalized because of an artifact unrelated to the reasoning construct.

## Calibrating ability with Item Response Theory

After presentation-order effects have been reduced, the evaluation system models correctness at the item level rather than summarizing the entire suite with one aggregate accuracy.

Let a model’s latent ability be \(\theta\), and let each item \(i\) have difficulty \(b_i\) and discrimination \(a_i\). Under a standard Item Response Theory formulation, the probability of a correct response can be expressed as:

\[
P(\text{correct} \mid \theta, b_i, a_i)
= \sigma\!\left(a_i(\theta-b_i)\right),
\]

where \(\sigma\) is the logistic function.

The parameters have direct diagnostic meanings:

- **Difficulty \(b_i\)** indicates how demanding the item is relative to the evaluated population.
- **Discrimination \(a_i\)** indicates how strongly the item distinguishes systems with different underlying proficiency.
- **Latent ability \(\theta\)** estimates a model’s capability independently of the particular mix of items it encountered.

This formulation prevents item difficulty from being mistaken for model weakness. A high-ability model can fail a very difficult item while still receiving a high ability estimate, whereas a low-ability model may succeed on an easy item without implying broad competence.

The same framework also supports **adaptive testing**. After observing a model’s responses to a subset of items, the evaluator can select the next item expected to provide the most information about its ability. This reduces the number of evaluations needed to estimate proficiency while still producing predictions about performance on unseen challenges.

The psychometric analysis also provides a way to identify and filter poorly designed questions. An item that does not behave as a useful measurement—because it is too weakly discriminative, misaligned with the intended capability, or dominated by presentation artifacts—can be removed or revised. This keeps the benchmark focused on a coherent construct rather than accumulating unrelated signals.

## Putting the components together

The methodology operates as an end-to-end pipeline:

1. **Create globally integrated items.** Distribute the necessary evidence across long inputs and require aggregation, sequencing, or logical synthesis rather than point retrieval.
2. **Generate symmetric presentations.** Produce inverted or cyclically rotated candidate orders for each item.
3. **Evaluate every presentation.** Record the model’s selection under each ordering.
4. **Remove positional instability.** Aggregate permuted responses through averaging, majority voting, or consistency filtering.
5. **Construct item-level evidence.** Treat each stabilized item result as an observation of task performance.
6. **Fit the psychometric model.** Estimate latent ability while separating that ability from item difficulty and discrimination.
7. **Audit and refine the item bank.** Remove or revise items that provide poor measurement.
8. **Adapt and predict.** Select informative follow-up items and use the calibrated ability estimate to predict performance beyond the evaluated set.

The ordering of these steps matters. Globally integrated tasks establish what capability is being measured, symmetric permutations reduce irrelevant presentation noise, and Item Response Theory converts the resulting evidence into a transferable capability estimate. Applying psychometric modeling to biased raw scores would merely make the bias more precise; applying order controls to undemanding retrieval tasks would merely make shortcut performance more consistent. The three components are mutually reinforcing only when designed as one pipeline.

## Why the methodology works

This approach changes what a benchmark score means. Instead of reporting that one model scored higher than another on a particular collection of prompts, it asks whether the model is more likely to possess the underlying reasoning capability after accounting for task demands and structural artifacts.

The resulting measurement has three desirable properties:

- **Construct validity:** Items test dispersed, multi-step reasoning rather than isolated retrieval.
- **Presentation robustness:** Candidate order cannot systematically determine the answer.
- **Interpretability and transfer:** Latent ability estimates account for item difficulty, while adaptive testing can extend evaluation to unseen challenges.

Together, these mechanisms provide a more rigorous account of long-context intelligence. They measure not just whether a model can produce an answer, but whether its performance reflects stable reasoning across context, while filtering out the noise that would otherwise masquerade as capability.