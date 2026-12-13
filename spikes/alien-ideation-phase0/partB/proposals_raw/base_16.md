<think>
We need craft ~2 pages markdown, only info atoms. Need infer unified methodology no invented names. Need discuss step-by-step implementation, GRPO, inference scaling, process+outcome supervision. Avoid overclaim unsupported. Need perhaps title generic. Explain training/inference loop, group candidates, rewards, process scores, relative advantages, then test-time search adaptive budget, verifier-guided pruning, self-correction, aggregation? "trade..." Can mention likely. Need ensure no names invented. Concrete enough.

Need distinguish process supervision: logical validity, marginal info gain, look-ahead success probability. Outcome reward. GRPO group mean baseline. At inference adaptive allocation parallel paths, iterative correction, verifier pruning. How generated? Candidate responses single prompt; intermediate steps perhaps scored. No absolute critic. Human annotated logic chains not needed.

Need not invent specifics like exact formulas? Can provide conceptual formula based atoms, but "use only info" formulas are synthesis. Relative advantage = candidate performance - group mean, okay. Composite reward? dense multidimensional. We can say training signal combines outcome and process dimensions, no weights specified. Need not claim verifier trained where unavailable. Verifier-guided pruning at inference likely from process supervision? We can connect internal verifiers estimating validity/lookahead. Need be careful.

Let's formulate sections Problem, Approach, Key mechanisms, training, inference, why works, implementation sketch perhaps pseudocode-ish. Mention format compliance as outcome? atom says discover/reinforce superior reasoning paths, objective task accuracy, structural formatting compliance. Process evaluator can score validity etc.

Need about 1200-1600 words? two pages ~1000-1300. Plain markdown.
</think>
# Relative-Reasoning: Training Models to Search, Verify, and Improve at Inference Time

The strongest reasoning systems often exhibit two complementary weaknesses. During training, sparse outcome rewards encourage models to guess plausible-looking solutions without validating the reasoning that produced them. During inference, a model generates one response in one pass, leaving most of its available computation unused even when a difficult problem would benefit from exploration and revision.

A unified approach addresses both problems. It trains a language model using **group-relative reinforcement learning with process and outcome feedback**, then uses the resulting reasoning behavior for **adaptive inference-time search**. The central idea is to make reasoning a measurable, improvable process rather than a single output.

## The Problem

Optimizing only the final answer creates an ambiguous training signal. A model may reach the correct result through invalid reasoning, or reach an incorrect result despite containing several useful intermediate steps. A final-answer reward cannot distinguish these cases. It therefore reinforces shortcuts, lucky guesses, and formatting tricks rather than dependable reasoning chains.

At the same time, standard inference remains effectively static. The model chooses a path and commits to it, even though additional computation could be spent exploring alternatives, correcting mistakes, or abandoning unpromising branches. Simply scaling parameters is one way to improve reasoning, but it is expensive and does not directly teach a model how to use inference-time computation.

The proposed methodology combines three mechanisms:

1. **Group-relative policy optimization** to learn which reasoning paths are preferable.
2. **Process and outcome supervision** to assess both the path and its result.
3. **Adaptive inference-time scaling** to search, verify, and revise under a test-time budget.

Together, these mechanisms create a loop in which training teaches the model what promising reasoning looks like, while inference allows the model to spend more computation only when that extra exploration is useful.

## The Approach

For each training prompt, the model generates a diverse group of candidate responses. Each candidate may contain multiple intermediate reasoning steps and ends with an answer.

The system evaluates every candidate along two complementary dimensions:

- **Outcome quality:** How successful is the final response in terms of task accuracy and structural formatting compliance?
- **Process quality:** How valid are its intermediate transitions, how much new information does each step contribute, and how likely is the step or resulting path to lead to success?

These evaluations produce a richer performance signal than an answer-only reward. Valid transitions with useful information and promising continuations are rewarded even when the candidate does not ultimately succeed. Conversely, a correct final answer does not fully excuse a flawed or redundant path.

The candidate performances are then compared within their group. Instead of maintaining a separate critic network that predicts an absolute score for every response, the algorithm uses the group itself as the baseline. Conceptually, a candidate’s relative advantage is its performance relative to the mean performance of its peers:

\[
A_i = R_i - \frac{1}{G}\sum_{j=1}^{G} R_j
\]

where \(R_i\) combines the candidate’s outcome and process evaluations, and \(G\) is the number of candidates in the group.

Candidates above the group mean are reinforced; candidates below it are reduced. This gives the model direct comparative feedback: among several attempts at the same prompt, which approaches are better than the alternatives it can already generate?

No human-annotated logic chains or separate absolute reward estimator is required. The process evaluator can inspect the generated steps directly, while the candidate group supplies the relative baseline.

## Training the Reasoning Process

The first training stage turns sparse task feedback into a dense learning signal.

For every candidate response, the process assessment considers three properties of its intermediate reasoning:

### Logical validity

Each transition should follow meaningfully from the preceding context. A step that contradicts an established fact, jumps to an unsupported conclusion, or otherwise breaks the chain receives less credit.

This prevents the policy from improving only at the answer boundary. The optimization target now includes the internal structure that made success possible.

### Marginal information gain

A useful step should change the model’s understanding of the problem rather than repeat existing information. Redundant restatement and circular reasoning receive less credit because they consume tokens without narrowing the solution space.

Marginal information gain also makes the objective compatible with search: branches that repeatedly elaborate the same observation should be pruned rather than expanded.

### Look-ahead success probability

A reasoning step is not only judged by its local plausibility but also by whether it appears to move the solution toward a successful outcome. This provides an estimate of the value of continuing from a particular state.

It is especially important for incomplete candidates. Even if such a candidate has not produced a final answer, its partial path may still contain valuable reasoning that should be reinforced.

The final-answer evaluation remains in the loop. Process scores complement rather than replace outcome rewards:

- Process rewards determine **how** the model should reason.
- Outcome rewards determine whether the complete response satisfies the task.
- Formatting evaluation ensures that structurally compliant outputs are also preferred.

This combination discourages both major failure modes: flawed reasoning that happens to produce the right answer, and polished reasoning that never reaches the correct result.

## Group-Relative Policy Optimization

The process-and-outcome performance of each candidate is converted into a relative advantage using the group mean. The policy is then updated to increase the likelihood of relatively strong candidates and decrease the likelihood of relatively weak ones.

Using the group as an internal comparative baseline has two practical benefits.

First, it removes the need for a computationally expensive critic network. The training system does not need to maintain and continually update a second model whose job is to estimate the absolute value of each response. It only needs to compare candidates generated for the same prompt.

Second, it creates an autonomous discovery mechanism. If one candidate in a group uses a valid, informative, and successful reasoning path, the optimization signal reinforces that path relative to the alternatives. If most candidates rely on invalid shortcuts, those paths are systematically reduced. The model learns from the distribution of attempts it can already produce without requiring human-authored demonstrations of correct reasoning.

The group should be diverse enough to expose meaningfully different strategies. Otherwise, the mean becomes a weak baseline and relative differences may reflect superficial variations rather than real reasoning quality.

## Adaptive Inference-Time Scaling

Training does not end with a single-pass policy. The same ideas support a dynamic inference procedure in which computation is allocated according to difficulty and uncertainty.

When a prompt arrives, the model generates multiple candidate reasoning paths in parallel. Each path is assessed using the learned notions of outcome quality and process quality: logical validity, marginal information gain, and look-ahead success.

The inference controller then chooses how to spend its remaining budget. Promising paths are expanded, while paths that are invalid, redundant, or unlikely to succeed are pruned. When a path exposes an error or an unproductive continuation, the model can revise it through iterative self-correction.

This turns test-time computation into an independent scaling lever. Easy problems may be resolved after limited exploration and verification. Hard problems can receive additional candidates, deeper correction loops, and more deliberate search.

The process evaluations are particularly useful here because they allow pruning before a candidate reaches its final answer. A branch that is invalid or adds no information can be abandoned immediately. A branch with high look-ahead value can justify further computation even if it has not yet produced an answer.

## Putting the Components Together

A complete training-and-inference cycle proceeds as follows.

### Training

1. Select a reasoning prompt.
2. Generate a diverse group of candidate responses.
3. Evaluate each response’s final outcome, including task accuracy and structural compliance.
4. Evaluate intermediate steps for logical validity, marginal information gain, and look-ahead success.
5. Combine the outcome and process assessments into a candidate performance signal.
6. Compute each candidate’s advantage relative to the group mean.
7. Update the policy to reinforce relatively strong paths and suppress weaker ones.

### Inference

1. Generate an initial set of parallel reasoning paths.
2. Score their intermediate and terminal behavior.
3. Prune invalid, redundant, or low-probability paths.
4. Expand promising paths and apply iterative self-correction where needed.
5. Continue until the budget is exhausted or a sufficiently strong solution is identified.
6. Return the strongest verified response.

This design creates a consistent feedback structure. The process criteria used during training also provide operational signals during inference. The group-relative training procedure teaches the policy to generate candidates that are distinguishable by quality, and the inference procedure turns those candidates into an active search over solution paths.

## Why It Works

The methodology addresses reasoning quality at three levels.

At the **training level**, group-relative optimization provides inexpensive comparative feedback without a critic. At the **representation level**, process supervision assigns credit to meaningful intermediate reasoning rather than only to final correctness. At the **inference level**, adaptive search converts additional computation into higher-quality exploration and correction.

The components reinforce one another. Dense process feedback teaches the model which paths are worth extending. Group-relative learning turns those assessments into an efficient policy update. Inference-time search then gives the trained model room to compare, prune, revise, and exploit its strongest paths.

The result is not a model that simply spends more tokens or memorizes more answers. It is a model trained to produce verifiable reasoning paths and equipped to use computation dynamically when reasoning demands it. Smaller models can consequently approach performance that would otherwise appear to require much larger parameter scaling, while the reasoning they produce is more likely to be logically sound, informative, and consistently aligned with successful outcomes.