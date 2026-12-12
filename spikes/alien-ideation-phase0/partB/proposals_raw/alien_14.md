<think>
We need craft ~2 pages, only info atoms, infer unified methodology, no invented names. Need connect. Need be careful "continuous additive updates" etc. Explain steps. Maybe title. Plain markdown.

Need include intrinsic dimension, dimensionality reduction, layers as temporal states, progressive expansion, stochastic routing, weight tying, additive updates; RLAIF critic, rubric, self explanation, baseline advantage. Unified loop: architecture learns manifold, adaptive computation, feedback. Need not assert unsupported details. "capacity" measurement, latent interpretation, steering.

Could say methodology has three coupled loops: geometry, computation, evaluation. Step by step implementation core. Ensure no dropped atom. "only information" means avoid claims beyond reasonable synthesis. No specific method names. Maybe mention latent trajectory. "true information processing" exact.

Let's formulate polished blog.
</think>
# Adaptive Computation on Informative Manifolds with AI Feedback

## The problem

Modern neural networks are evaluated as fixed pipelines: each layer transforms a representation once, training proceeds through a prescribed sequence of updates, and alignment depends on human annotations or hand-designed metrics. This view hides three related problems.

First, hidden representations are high-dimensional, but meaningful computation may occur only on much lower-dimensional geometric structures. If researchers cannot identify these structures, they cannot directly measure how much information the model represents, interpret its latent concepts, or control its behavior precisely.

Second, fixed-depth architectures spend the same amount of computation on every input. Different examples and intermediate states may require different amounts of processing, while deep stacks can repeat transformations already learned elsewhere.

Third, evaluating complex or subjective outputs is expensive. Human feedback does not scale easily, and rigid heuristics miss nuance. Yet using an AI evaluator raises another problem: a weak critic may reward errors or create a misleading training signal.

A unified approach is to treat a neural network as an **adaptive dynamical system operating on a low-dimensional manifold of meaningful states**, supervised by a **capable AI critic**. The three components support one another:

- Geometric analysis identifies where meaningful computation occurs and what should be controlled.
- Adaptive computation allocates depth only where the learned state trajectory needs it.
- AI feedback optimizes the model and critic within that structure.

The result is a network whose effective capacity, interpretation, and behavior are directly connected rather than treated as separate concerns.

## The approach

The methodology has three coupled loops:

1. **Discover the manifold of informative states.**
2. **Adapt computation along that manifold.**
3. **Use AI feedback to optimize behavior and keep evaluation reliable.**

These loops should be developed together. Geometry tells us what the network is representing; adaptive architecture determines how it evolves through those representations; the critic decides which trajectories and behaviors should be reinforced.

## Key mechanisms

### 1. Distill representations into an informative geometry

During training, collect high-dimensional hidden representations from the network’s layers. Apply dimensionality reduction and intrinsic dimension estimation to determine the lower-dimensional manifolds on which these representations evolve.

This mathematical distillation separates the structure carrying core semantic concepts, task logic, and behavioral intent from ambient variation. The estimated geometry becomes an operational description of the network rather than merely a visualization.

That description can then be used in three ways:

- **Capacity measurement:** assess the effective information available in the representation rather than relying only on nominal parameter count.
- **Unsupervised interpretation:** identify recurring directions, regions, or states corresponding to meaningful latent features without requiring task-specific labels for every concept.
- **Behavioral steering:** alter representations along the manifold’s meaningful directions and observe whether behavior changes as intended.

The geometric analysis is therefore not an end in itself. It supplies the coordinate system for measuring and controlling the rest of the system.

### 2. Model layers as a continuous dynamical trajectory

Instead of viewing depth as a strict chain of independent transformations, represent the layer stack as a sequence of temporal states in a continuous dynamical system. Each state evolves toward the next, and the trajectory may adapt according to the information present in the current representation.

This perspective allows architectural depth to be decoupled from computational cost. Four mechanisms support that separation:

- **Progressive layer expansion:** add capacity as the learned trajectory requires it, rather than committing to the final depth before training begins.
- **Stochastic pathway routing:** choose processing paths probabilistically, allowing inputs or intermediate states to bypass transformations that are not useful for them.
- **Iterative weight tying:** reuse learned features across repeated or newly added stages instead of relearning equivalent transformations.
- **Continuous additive updates:** evolve the current representation through additive changes, preserving stable signal propagation while the system is adapting.

These mechanisms work together. Progressive expansion increases available expressivity. Stochastic routing avoids spending all of that expressivity on redundant computation. Weight tying lets expanded paths inherit features already learned. Continuous additive updates keep the evolving representation coherent while its depth and pathways change.

The network thus spends computation where it changes the informative state and can skip work that leaves that state essentially unchanged. Its effective depth becomes a property of the trajectory rather than a fixed architectural constant.

### 3. Close the loop with an AI critic

The behavior produced along these adaptive trajectories is evaluated by another AI model acting as a critic. Instead of reducing quality to a single hand-written metric, the critic receives a structured rubric and produces a multidimensional assessment of the target model’s output.

To make the reward denser and more interpretable, the critic is prompted to:

1. Assess the output against the relevant semantic criteria.
2. Identify which rubric dimensions are satisfied or violated.
3. Explain its judgment in explicit terms.
4. Convert the assessment into a reward signal for optimization.

This is Reinforcement Learning from AI Feedback: the critic’s assessment trains the target model without requiring an annotation for every output. It is especially useful when correctness is subjective, complex, or multimodal and when human feedback becomes the bottleneck.

However, automated evaluation must not become self-confirmation. The critic must maintain a **baseline capability advantage** over the model being trained. The critic should be the stronger evaluator before optimization begins. If it is not, its errors can define the target behavior and amplify the model’s weaknesses.

## How the components interact

The three mechanisms form a continuous research loop.

First, the geometric analysis reveals the manifold along which meaningful states evolve and provides an unsupervised view of what the network has learned. Second, the adaptive dynamical architecture modifies that trajectory according to its information content: useful transformations receive depth, redundant ones can be bypassed, and expanded stages inherit existing features. Third, the AI critic evaluates the resulting behavior against structured criteria and converts that evaluation into a multidimensional learning signal.

The next round of geometric analysis then examines whether training has enlarged the manifold of represented concepts, whether task logic has become more clearly organized, and whether steering along meaningful directions still produces the expected behavioral changes. If adaptive computation introduces instability or unnecessary pathways, routing and expansion can be revised. If the critic begins favoring incorrect behavior, the capability-advantage condition identifies an evaluation failure before that failure is baked into the model.

The feedback is therefore bidirectional. The critic shapes behavior, while the geometric view exposes whether the model’s internal state and the critic’s standards are genuinely aligned.

## Why it works

The approach combines complementary forms of efficiency:

- **Representation efficiency:** dimensionality reduction and intrinsic dimension estimation expose the low-dimensional structure that carries meaningful computation.
- **Computational efficiency:** adaptive depth, stochastic routing, and weight tying avoid spending resources on redundant transformations.
- **Evaluation efficiency:** AI critics scale rich, rubric-based feedback beyond what manual annotation can provide.
- **Control efficiency:** the manifold provides a principled target for interpreting and steering behavior.

Most importantly, these mechanisms explain one another. The manifold identifies the states worth preserving and navigating; the dynamical architecture moves through those states with variable computational effort; the critic selects which behavioral trajectories should be reinforced.

Together, they turn a fixed neural pipeline into an adaptive system whose computation is concentrated where meaningful information changes, whose capacity can be measured in its learned geometry, and whose behavior can be optimized at scale through a stronger AI evaluator.