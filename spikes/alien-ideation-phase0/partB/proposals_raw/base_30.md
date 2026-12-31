<think>
We need craft blog two pages, only info. Need unified methodology. Need ensure all atoms. No invented names. Describe steps implementation. Need not overstate unsupported. Need include MBR candidate pool, pairwise metrics, decoding interventions, bandit discrete decisions. Connect iterative workflow, bandit allocating candidates/strategies perhaps options. Nonstationary environments, resource allocation. Need distinguish bandit choices and reward. We can propose framework inferred. Use only atoms; no external specifics. We can articulate pseudocode perhaps. Plain markdown. Ensure no unsupported specifics (e.g. factual verifier? atom says classifier guidance, neural quality estimators). Mention UCB/TS.

Need perhaps title. Problem -> approach -> mechanism -> why works. Explain MBR expected utility, candidate generation with sampling controls, bandit selects routing/prompt etc, feedback reward from evaluation. Important avoid claiming original paper. A coherent methodology.

Let's compose ~1200-1600 words? "about two pages" maybe 1000. Include equations. Equations okay based atoms. MBR utility. Bandit update. Need no invented specific method names/datasets/numbers. Could give generic algorithm.

Let's ensure use only info from atoms. Candidate pool and diversity from top-k/nucleus, dynamic temperature, energy rerank, classifier guidance. Model routing/prompt optimization/data selection as bandit decision points. Reward likely downstream utility from evaluation; can state reward signal measured by same evaluation function, inferred. Need perhaps bandit not conflate generation sampling. Hierarchical loop:
1 define output/action space and reward.
2 bandit chooses decoding config/prompt/router/data option.
3 generate pool using selected strategy, manipulate token distributions.
4 score pairwise MBR utility, select consensus.
5 update bandit from reward, repeat.
For candidate generation, dynamic controls could be action or within candidate generation. Need "all mechanisms" together.

Explain MBR shifts from MAP to expected utility. Pairwise metrics semantic similarity, neural estimators, model probabilities. Maybe candidate selected max sum utility. Include formula.

Bandit exploration exploitation, UCB/TS. Nonstationary adaptation. Resource allocation.

Potential issue "training data selection" without retraining? Atom says framing training data selection as bandit; mention option selection at iterative workflow. "without exhaustive evaluation". Fine.

Need say pool diverse but not uncontrolled: entropy controls. Consensus filters outliers/repetition/dead ends.

Let's answer markdown.
</think>
# From Single-Sample Generation to Consensus-Guided Adaptive Inference

## The problem: local probability is not the same as a good answer

Generative models are usually optimized to assign high probability to the next token. That local objective is useful during training, but it does not guarantee that the final sequence is the most useful, coherent, or representative output. A single stochastic sample may contain an isolated error, a degenerate repetition, or a structurally invalid continuation. Sampling interventions can improve the quality of that sample, but they do not by themselves determine whether it is the best response to the broader distribution of plausible outputs.

This becomes especially problematic in high-entropy settings, where several valid continuations may be plausible. Choosing only the highest-probability sequence can ignore useful agreement among alternatives. At the same time, evaluating every possible decoding configuration, prompt, routing decision, or data-selection choice is expensive.

A unified approach is therefore needed with three properties:

1. It must generate multiple plausible outputs rather than relying on one sample.
2. It must control the trade-off between coherence and diversity during generation.
3. It must allocate limited evaluation and inference resources adaptively, instead of exhaustively trying every option.

The resulting methodology combines consensus-based decoding, inference-time sampling controls, and bandit-based decision making.

## The approach: an adaptive consensus generation loop

The core idea is to treat generation as an iterative decision process. At each step, the system chooses how to generate a pool of candidates, uses controlled decoding to produce that pool, and then applies consensus-based selection to identify the strongest candidate. The bandit mechanism learns which generation decisions tend to produce useful outputs and concentrates computation on promising choices while continuing to explore uncertain alternatives.

Conceptually, the workflow is:

1. Define the available decisions and an evaluation or reward signal.
2. Select a generation strategy using a bandit policy.
3. Generate a diverse candidate pool with inference-time decoding controls.
4. Score candidates against one another using pairwise utility.
5. Select the candidate with the highest expected consensus utility.
6. Update the bandit using the observed reward.
7. Repeat, allowing the system to adapt as the environment changes.

The important point is that these components are not independent post-processing stages. The bandit determines which decoding behavior is worth trying; controlled sampling determines the shape and diversity of the candidate distribution; and consensus decoding converts that distribution into a more reliable final answer.

## Generating a useful candidate distribution

The first stage is candidate generation. Rather than drawing one sequence, the system draws a pool of sequences from the generative model. The sampling configuration is not fixed arbitrarily. It is chosen according to the current task and the uncertainty of the decision.

Several inference-time interventions can be used:

- **Top-K and nucleus sampling** restrict the tail of the token distribution, reducing unlikely continuations and improving local coherence.
- **Dynamic temperature scaling** adjusts the degree of randomness during generation, balancing deterministic consistency against exploratory diversity.
- **Energy-based re-ranking** favors sequences whose overall probability structure is preferable under the model.
- **Classifier guidance** steers generation toward outputs that satisfy a desired factual or stylistic constraint.

These controls operate at the token or sequence level and can therefore redirect generation without retraining the underlying model. They are particularly useful for producing a candidate pool with complementary behaviors: one configuration may favor precision, another may favor variety, and another may avoid particular structural failures.

The candidate pool should not be simply the result of repeatedly using an unconstrained sampler. Instead, the decoding configuration itself becomes an explicit decision. This allows the system to spend more computation on alternatives when previous attempts are inconsistent, and to use conservative settings when the task appears easy or already well understood.

## Selecting by expected utility, not by a single probability

Once the pool exists, the system applies a Minimum Bayes Risk-style selection procedure. The goal is not to return the candidate with the largest marginal probability of being observed. Instead, it returns the candidate that is expected to perform well when compared with the other plausible candidates.

Let \(C=\{c_1,\ldots,c_n\}\) be the generated candidates. Assign each candidate a utility \(u(c_i,c_j)\) when it is compared with candidate \(c_j\). The utility can incorporate one or more of the available signals:

- semantic similarity,
- a neural quality estimator,
- the model’s internal probability for the candidate,
- other pairwise measures appropriate to the task.

The consensus score for candidate \(c_i\) is then based on its aggregate pairwise utility:

\[
\text{score}(c_i)
=
\frac{1}{n-1}
\sum_{j\ne i} u(c_i,c_j).
\]

The selected output is

\[
c^* = \arg\max_{c_i\in C} \text{score}(c_i).
\]

This changes the selection objective from “which sequence is individually most probable?” to “which sequence best represents the useful behavior shared across the candidate distribution?” A candidate that is only mildly probable on its own but is strongly supported by many alternatives can therefore win over an isolated high-probability but anomalous sample.

Consensus also provides a natural filter for generative failures. An outlier that disagrees with the rest of the pool receives lower pairwise utility. Repetitive degeneration is reduced because a candidate that resembles many other samples is favored. In high-entropy domains, the procedure resolves structural uncertainty by selecting the output most compatible with the recurring structure of the generated alternatives.

## Learning which decisions are worth trying

Generation strategies are not the only decisions in the workflow. The same framework can treat model routing, prompt optimization, or training-data selection as discrete choices with different expected rewards. These decisions are naturally modeled as Multi-Armed Bandit problems.

An arm represents an available option, such as:

- a decoding configuration,
- a model or routing target,
- a prompt variant,
- a data-selection action.

The reward reflects the downstream quality of the resulting answer, measured by the evaluation signal available to the system. The bandit then balances two priorities:

- **Exploitation:** use the arm that has historically produced the highest reward.
- **Exploration:** test arms whose expected performance remains uncertain.

With an Upper Confidence Bound policy, an arm’s value combines its observed mean reward with an uncertainty bonus. Thompson Sampling instead draws a posterior-based estimate of each arm’s value and samples the next arm according to those estimates. In either case, the policy directs computation toward promising choices without permanently abandoning under-tested alternatives.

This is useful because the best generation strategy is rarely fixed. As the prompt, task distribution, or operating conditions change, the relative value of a conservative sampler, a highly diverse sampler, a different route, or another prompt may also change. A non-stationary bandit can adapt to these shifts and avoid committing the system to a local optimum. It also makes exhaustive evaluation unnecessary: the budget is spent where the estimated return or uncertainty justifies further investigation.

## Putting the loop together

A practical implementation can be organized as follows.

### 1. Establish the reward and decision space

Specify which decisions the system may make and how a generated output will be evaluated. The same evaluation principle used for pairwise candidate comparison can also provide a coarse reward for comparing complete workflows.

### 2. Choose the next generation policy

Use the bandit to select an arm. This may be a decoding configuration alone or a joint workflow choice involving routing, prompting, and data selection. The selected arm determines how the next candidate pool will be produced.

### 3. Generate candidates with controlled randomness

Sample multiple outputs from the model. Apply truncation, temperature control, energy-based re-ranking, or classifier guidance as appropriate. The objective is not maximum diversity; it is a pool broad enough to expose alternative valid structures while remaining within the task’s constraints.

### 4. Compute consensus scores

Compare every candidate with the other candidates and aggregate the pairwise utilities. Keep separate views of similarity, model probability, and quality-estimation signals if they measure different aspects of usefulness.

### 5. Return the consensus candidate

Choose the candidate with the highest aggregate score. This is the final output for the current round, and its measured reward is fed back to the bandit.

### 6. Update the policy

Update the chosen arm’s reward estimate and its uncertainty. Continue exploring when uncertainty remains high or when the task has changed, while favoring arms that consistently produce high-quality consensus outputs.

## Why the combination works

The three mechanisms address complementary parts of the generation problem.

Controlled decoding shapes the **candidate distribution**. It prevents the model from wasting computation on implausible continuations and provides deliberate diversity when alternatives are needed.

Consensus decoding performs **sequence-level selection**. It uses agreement across the distribution to identify the output most likely to be useful and robust, rather than trusting one stochastic realization.

Bandit learning manages the **workflow-level search**. It learns which routing, prompt, sampling, or data decisions deserve additional trials, allocating limited resources adaptively and preserving the possibility of discovering better strategies.

Together, they replace a one-shot “sample once and hope for the best” pipeline with an adaptive system: generate controlled alternatives, identify their shared signal, and learn from the result. The output is not merely a more probable sequence, but a sequence selected for expected utility, robustness, and alignment with the decisions that have proved useful over time.