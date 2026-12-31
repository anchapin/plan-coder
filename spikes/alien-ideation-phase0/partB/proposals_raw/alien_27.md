<think>We need craft ~2 pages plain markdown. Need only info atoms, no invented names/datasets/numbers. Unified methodology. We can call approach perhaps structural transport? No specific method names constraint likely no invented named method. Need connect flow matching, CFG, hallucination. Method likely grammar-constrained flow matching with abstention and uncertainty routing. Need explain training and inference. Be careful only atom info. Formal grammar probabilistic extensions. Generate data, constrain outputs, ground truths. Flow matching vector field source target including sub-optimal model states. Align behavior. Hallucinations mechanisms and interventions.

Could frame "grammar-grounded transport and abstention methodology." Step by step: define grammar and source distribution perhaps random noise? Learn vector field conditional? CFG bridges. Training synthetic procedurally complex unbiased examples; target distribution maybe valid sequences. Flow matching maps noise to data and perhaps suboptimal states to target outputs. Agent action spaces constrained. At inference deterministic ODE. Uncertainty via attention/activation monitoring, external oracle routing, abstain. External oracle could be grammar/parser/verifier? Atom says verifiable external oracles and grammar absolute mathematical ground truth. Connect grammar as verifier. Need not claim semantic factual verification by CFG alone, since isolates syntax from semantics and doesn't ground facts. Explicitly state grammar can verify structure, external sources factual grounding. This nuance is good.

Question asks methodology explains all. Problem: controllable generation and hallucination. Unified contribution: separate structure, transport, epistemic uncertainty. Step mechanisms.

"Use only info above" Avoid additions like temperature, reward models, calibration metrics perhaps predictive uncertainty is mentioned. Can say assess predictive uncertainty. Synthetic data unbiased is claim in atom. Hallucinations info-theoretic gap.

Need approximately two pages maybe 1000-1400 words. Clear structure headings.

Potential challenge: flow matching "alignment" could mean behavior steering. Need integrate target data distribution and model states. Source may be random noise or sub-optimal model states. A conditional vector field maps to valid grammar outputs and behavior targets. ODE straight/geodesic. For multi-dimensional complex data.

Grammar during training:
1 formalize task as CFG or probabilistic CFG.
2 sample synthetic instances? "unbiased procedurally complex synthetic datasets" grammar generates. Hierarchical rules guarantee validity and ground truth. Use it to constrain neural outputs action spaces.
3 train FM with pairs/trajectories? Flow matching requires source and target; no need specify loss since not in atom. Learn vector field defining deterministic OT. Target distribution valid outputs/data. Could say train endpoints/couplings? Not in atom. Avoid specifics not provided. "fit vector field". Conditional guidance? Not in atom. Could explain target distribution includes desired data/aligned outputs; source is noise/subopt states. This gives model direct transitions. If constraining outputs grammar at generation? Strictly constrain neural agent outputs to valid logical action spaces, grammar can decode/filter. We can say grammar-constrained decoding or parameterization, but CFG strict constraint perhaps accepted. The vector field must be trained so endpoint obeys grammar; grammar can enforce at decoding. Don't invent token constraints? It is natural but "use only info" no need details.

Hallucination:
- During generation monitor internal attention/activation dynamics and predictive uncertainty.
- if uncertain, don't generate, abstain.
- route to external verifiable oracle. For grammatical/logical structure oracle grammar; factual grounding external verifiable source. If oracle resolves, feed result back perhaps final answer. If not abstain. "feed result back" not in atoms but coherent. Don't overclaim.
- Training explicitly includes abstention examples for insufficient parametric knowledge. Atom says explicitly train models to abstain. Include.
- This intrinsic intervention vs post hoc correction. Statistical/structural biases. Flow matching straight paths and deterministic can reduce error accumulation, but hallucination not fully solved. Stable training etc.

Need "why each component and interactions." Mention separation:
CFG controls syntax/logic, flow matching learns continuous transformation, uncertainty layer manages epistemic gaps.
Examples perhaps abstract task: "produce structurally valid action sequence" but no specific invented method. We can give pseudocode conceptual, maybe implementation enough. No code required. Could include steps.

Let's draft ~1200 words. No named datasets/numbers. Method name generic descriptive, not "invented specific method names." We can title "Grammar-Grounded Flow Matching..." Is that considered invented method name? Constraint says do not invent specific method names, likely refers paper/method names. Better no branded acronym. Title straightforward.

Ensure plain markdown.</think>

# Grammar-Grounded Transport for Controllable, Hallucination-Resistant Generation

## Problem

Generative systems must satisfy three requirements at once:

1. **They must generate complex, high-dimensional outputs.**
2. **Those outputs must obey explicit structural rules.**
3. **The system must distinguish what it knows from what it cannot reliably ground.**

Traditional autoregressive and diffusion approaches help with the first requirement, but they do not naturally provide the other two. Autoregressive generation accumulates sequential decisions, while diffusion relies on stochastic iterative denoising. Both can produce fluent outputs that violate formal constraints or confidently fill gaps in factual knowledge.

The underlying failure is not merely random computation. Hallucinations are systematic confabulations produced when a model favors structural fluency and learned statistical biases over factual grounding. Sparse training support, over-trust in autoregressive continuation, and stylistic leakage can all make an unsupported output look plausible.

A unified approach therefore needs three complementary mechanisms:

- a **formal structural substrate** that defines valid outputs and supplies ground truth;
- a **continuous transport mechanism** that learns how to move from noise or weak model states toward valid target outputs;
- an **intrinsic uncertainty and abstention mechanism** that prevents unsupported generation.

## Approach

The proposed methodology combines grammar-constrained learning, flow matching, and uncertainty-aware generation.

Its central idea is to treat generation as a controlled transformation problem. A grammar defines the space of structurally valid outputs. A learned vector field transports samples from a simple source distribution—such as random noise—or from sub-optimal model states into a target distribution of valid, task-appropriate outputs. During deployment, the system monitors its internal behavior and parametric confidence. When it cannot reliably produce a grounded answer, it routes the request to a verifiable external oracle or abstains rather than confabulating.

This separates three concerns that are often entangled:

- **Grammar determines form.**
- **Flow matching determines the transformation toward desired behavior.**
- **Uncertainty monitoring determines whether generation is epistemically justified.**

## Key mechanisms

### 1. Establish structure with formal grammars

The first step is to express the output space using a Context-Free Grammar or a probabilistic extension of one. Rules specify hierarchical relationships, permitted compositional structures, and valid logical action spaces.

This provides more than a post-generation filter. During data construction, grammar-based generation can produce procedurally complex synthetic datasets without the selection biases that arise from collecting examples from the same distribution used to evaluate a model. Because validity is guaranteed by construction, the resulting examples also provide absolute mathematical ground truth for syntax, spatial logic, and related structural properties.

For learning agents, the same grammar can strictly constrain outputs to valid logical actions. Parsing and rule enforcement therefore become part of the generation process rather than an optional cleanup stage.

The grammar deliberately isolates structural competence from semantic or real-world confounders. This makes it possible to evaluate whether a model has learned the intended syntactic and logical relationships, rather than whether it has memorized benchmark patterns or exploits superficial stylistic cues.

### 2. Learn deterministic transport with flow matching

Once the valid target distribution is defined, flow matching learns a continuous vector field that transports samples from a source distribution to that target.

The source may be random noise for ordinary generation or sub-optimal model states when the objective includes behavioral alignment. The learned field defines deterministic, optimal transport trajectories, expressed as Ordinary Differential Equations. Samples move along mathematically efficient paths that are straight or geodesic in the modeled space.

This replaces repeated stochastic denoising and sequential autoregressive prediction with a direct transformation. The resulting benefits are threefold:

- **Faster inference:** generation follows a learned continuous trajectory instead of a long sequence of intermediate predictions.
- **More stable training:** the target transformation is represented as a coherent field rather than as a chain of local autoregressive decisions.
- **Precise control:** the source and target distributions specify where generation starts and what behavior it should acquire.

The grammar and flow model interact at both ends of this transformation. The grammar defines which outputs are valid and supplies structurally grounded targets. Flow matching then learns how to reach those targets from noise or weak states. For an agent, the target distribution can represent valid action sequences; for a data generator, it can represent grammar-conforming examples. In either case, the learned transport is not asked to discover structure from unconstrained text alone.

Flow matching also supports steering because it models a transformation rather than only a fixed endpoint. Moving from sub-optimal model states toward the target distribution provides a direct mechanism for improving or aligning behavior while retaining deterministic, controllable trajectories.

### 3. Monitor internal evidence and permit abstention

Structural validity is necessary but not sufficient. A grammatically perfect sentence can still be factually unsupported. Hallucination mitigation must therefore operate on the model’s epistemic state, not only on its final text.

The system monitors internal attention and activation dynamics, together with the model’s predictive uncertainty, to identify cases where parametric knowledge is weak. This monitoring is used as a generation-time signal:

- If the model has sufficient internal support, it follows the learned transport trajectory and produces an output.
- If support is uncertain, it routes the query to a verifiable external oracle.
- If no reliable grounding is available, it explicitly abstains.

The external oracle may verify formal properties through the grammar or consult other verifiable sources for factual grounding. These roles should remain distinct: a grammar can establish that an action sequence is structurally or logically valid, but it cannot by itself prove that a factual claim is true.

The model is also explicitly trained on abstention behavior when parametric knowledge is insufficient. Abstention is thus part of the learned policy rather than an exceptional rule appended afterward. This replaces post-hoc correction with an intrinsic intervention: unsupported continuation is prevented before it is presented as a grounded answer.

## Putting the mechanisms together

A complete training-and-inference cycle proceeds as follows.

First, define the output language with a formal grammar. Use it to generate structurally valid synthetic examples and exact labels for syntax, logic, and valid actions. This creates a controlled environment in which structural reasoning can be assessed independently of semantic confusions and benchmark memorization.

Second, define a source distribution and a target distribution over the desired outputs. The source can be random noise or sub-optimal model states. Train a flow-matching model to learn the vector field connecting them. The resulting Ordinary Differential Equation defines a deterministic, efficient trajectory from the source toward grammar-valid, task-aligned targets.

Third, train the same system to recognize insufficient parametric support and abstain. This makes refusal an explicit part of generation behavior.

Finally, at inference time, generate by integrating the learned vector field while enforcing the grammar’s structural constraints. Monitor attention, activation dynamics, and predictive uncertainty throughout this process. Confident trajectories can be returned directly. Uncertain ones are routed to an appropriate external verifier. If verification is unavailable or inconclusive, the system abstains.

## Why it works

The methodology works because each component addresses a different source of failure.

Formal grammars provide a rigorous, controllable definition of valid structure and enable unbiased evaluation against exact ground truth. Flow matching turns generation into a direct, stable, and controllable transport toward those valid targets, avoiding the error accumulation and iterative cost of sequential or stochastic denoising. Internal uncertainty monitoring and trained abstention address the remaining epistemic gap: they prevent the model’s preference for fluency and statistical plausibility from masquerading as factual knowledge.

Together, these mechanisms make the system more than a fluent generator. It becomes a structured transport model whose outputs must satisfy explicit formal constraints, whose trajectory toward those outputs is deterministic and steerable, and whose decision to answer, defer, or abstain is itself governed by evidence rather than stylistic confidence.