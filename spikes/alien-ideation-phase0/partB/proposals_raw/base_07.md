<think>
We need craft ~2 pages markdown, only info atoms. Need integrate. Need be careful no invented specifics. Describe IRT evaluation, probing frozen activations, steering vectors. Unified methodology perhaps "capability-grounded evaluation and control" but avoid method names? User says do not invent specific method names, datasets/numbers. Can use descriptive title perhaps not method name. Need connect: diagnostic probing discovers latent concepts/vectors; steering causally controls; IRT evaluates capability robustly. Need stepwise implementation. Mention probes computationally constrained auxiliary classifiers, frozen model, layers, linearly separable concepts. Steering interventions forward pass, calibrated. Evaluation item-level probabilistic, difficulty/discrimination, filter, adaptive testing. Feedback loop maybe validation: use probes to identify concepts, steer, evaluate with IRT, distinguish latent capability from output and task artifacts.

Need plain markdown. About two pages maybe 1000-1400 words? "two pages similar". We can make 1200. Ensure only info. No unsupported claims such as beam etc. Can mention classification maybe. Need explain equations? IRT model maybe concrete but atom doesn't specify formula. Can state probabilistic interaction task ability, difficulty, discrimination. Could formulate generic. Avoid over-inventing. Technical blog.

Let's compose with headings. Include pipeline and why works. We can distinguish evaluation and control. "A unified methodology for latent capability assessment and activation-level alignment". Is that inventing method name? It's title, okay. No specific method names perhaps don't call named method. Need perhaps note auxiliary probes don't alter weights. Steering may use concept direction vectors derived? Atom says identifies vectors. Connect diagnostic probing and steering: probe identifies directions in layers; then steer. But probe maps high-dimensional vector spaces and vectors behavioral steering, so natural.

Need include test invariant and adaptive. Aggregate benchmark issue. Diagnostic probing isolates latent capabilities from outputs; IRT isolates ability from item quality. Joint issue: separate system capacity, representation, behavior.

Let's produce.
</think>
# Measuring What Models Know—and Steering What They Do

Large-model evaluation and behavior control are often treated as separate problems. Benchmark scores are used to estimate general capability, while prompt engineering or fine-tuning is used to change behavior. Neither approach gives a complete picture of the system.

An aggregate benchmark score conflates at least three factors: the model’s underlying competence, the difficulty and quality of the test items, and the model’s ability to express its internal knowledge in the required output format. A model may therefore look weak because a question is poorly designed, or strong because it has learned superficial patterns associated with a particular benchmark. At the same time, a model may possess a concept—truthfulness, safety-relevant reasoning, or a structural rule—without reliably expressing it.

A unified approach should therefore connect three mechanisms:

1. **Item-level evaluation** separates latent ability from task difficulty and item quality.
2. **Diagnostic probing** determines which capabilities and concepts are represented internally, even when they are not visible in the final answer.
3. **Inference-time activation steering** causally controls those represented concepts without changing the model’s foundational weights.

The goal is not merely to produce higher benchmark scores. It is to measure a model’s capability more faithfully, identify the internal representations responsible for that capability, and selectively influence behavior at the point where it is generated.

## A capability-centered workflow

The workflow begins with a model that is fixed during analysis and control. Its internal activations are exposed, but its weights are not updated. This is important because the aim is to study and manipulate the model as it exists, rather than to create a new model whose behavior is explained only by the additional training procedure.

The process has four stages.

### 1. Treat evaluation as a collection of calibrated items

Instead of averaging performance over an entire benchmark, represent each test question as an item with its own characteristics. For every item, model the probability of a correct response as a probabilistic interaction among:

- the system’s latent ability;
- the item’s difficulty;
- the item’s discrimination, or how strongly it separates systems with different abilities.

This is the role played by psychometric frameworks such as Item Response Theory. The important shift is from a single aggregate score to an item-level model of performance. A response is no longer interpreted as direct evidence of a fixed “intelligence level.” It is evidence conditioned on the properties of the particular question.

This formulation allows researchers to estimate a test-invariant capability: the proficiency that remains meaningful across different sets of items. It also makes bad questions detectable. An item with poor discrimination, or an item that is exceptionally difficult relative to the system’s estimated ability, should not automatically be treated as equivalent evidence to a well-designed item. Such items can be filtered or downweighted in the evaluation model.

Adaptive testing follows naturally from the same representation. Because each response updates the estimate of latent ability and the model already contains item difficulty and discrimination information, the system can select the next challenge that is most informative. The aim is to estimate proficiency across unseen challenges efficiently, rather than repeatedly asking questions whose answers are predictable from the model’s current ability estimate.

This stage answers a question about **overall capability**, but it still does not reveal why the model behaves as it does. A correct response may come from a robust internal representation; an incorrect response may reflect a failure to express that representation.

### 2. Probe frozen internal representations

The next stage isolates latent capabilities from final external outputs. For a selected layer, collect the model’s internal activations while it processes the evaluation inputs. Freeze the model, then train computationally constrained auxiliary classifiers on those activations.

The constraint is essential. The probes should reveal information that is linearly accessible in the representation, rather than reconstructing the entire model or fitting an unrestricted predictor around it. By training separate probes for different concepts, researchers can ask whether a concept is represented in a given layer and how strongly its direction is separated from other examples.

For example, a probe can test whether internal states contain information about:

- semantic categories;
- factual awareness that does not appear in the model’s answer;
- structural logic or relationships among elements;
- behavioral properties such as truthfulness or safety.

Because the probes operate on frozen activations, their behavior is diagnostic rather than corrective. They do not change the foundational model. They provide a map from layers and activation directions to concepts that the model appears to encode.

This creates a useful distinction between **knowledge present in the representation** and **knowledge successfully expressed in the output**. The former is the target of probing; the latter is one source of evidence for it. It also localizes concept emergence: comparing probes across layers shows where a concept becomes more linearly separable.

The probe outputs then provide candidates for the next stage. If a concept is represented by a stable direction in activation space, that direction can be treated as a possible control axis. The probe establishes where and what may be steerable; it does not assume that merely identifying the direction will guarantee a causal behavioral effect.

### 3. Intervene on concept directions during inference

Once a concept has been identified in a layer, inference-time activation steering can alter the model’s behavior without fine-tuning its weights. During the forward pass, the model’s hidden state is modified along the conceptual axis associated with the target trait.

For a truthfulness intervention, for instance, the relevant axis would be the direction indicated by a diagnostic probe for truthfulness. For safety or reasoning style, the corresponding internal representation would be selected instead. The intervention is applied dynamically to the hidden states, so the change occurs while the model is generating its response rather than through a new training objective.

This is a causal form of control: the researcher does not merely observe that a concept is correlated with an activation pattern and then ask the model to behave differently in a prompt. Instead, the representation itself is manipulated along the direction that carries the concept. The result can be tested by observing whether the external behavior changes in the intended way.

Steering must be calibrated rather than treated as an unlimited increase in a scalar. A strong intervention may produce the desired trait while damaging unrelated capabilities or linguistic fluency. Targeted calibration is therefore needed to preserve the model’s foundational behavior while shifting the selected axis. The probes help identify the axis and the layers in which intervention is plausible; the behavioral evaluation determines whether the intervention is useful and appropriately scoped.

### 4. Validate the complete loop with item-level measurement

The final stage evaluates the steered model using the same item-level framework used to measure the original capability. This closes the loop and prevents the evaluation from becoming another aggregate benchmark exercise.

For each evaluation item, the model’s response probability is interpreted jointly with item difficulty and discrimination. Researchers can then ask whether steering:

- improved performance on informative items;
- improved performance only on a narrow subset of questions;
- reduced general capability while changing the target behavior;
- changed the model’s expressed behavior without changing its latent ability, or vice versa.

The distinction is central. Probing can reveal that a concept remains present even when steering suppresses its expression. Item-level evaluation can reveal that a behavioral change does not translate into a broad increase in capability. Together, they distinguish representation, expression, and measured proficiency.

## Why the mechanisms work together

The three components solve complementary parts of the same problem.

**Item Response Theory provides the measurement model.** It prevents task design and task difficulty from being mistaken for the system’s ability. Its adaptive-testing consequence also makes it possible to spend evaluation effort on unseen challenges that are most informative.

**Diagnostic probing provides the representational map.** It identifies what the model contains internally, where a concept appears, and which activation directions might support control. It therefore explains why an external behavior may be absent despite substantial internal capability.

**Activation steering provides causal control.** It changes the model at inference time along conceptually meaningful directions, without modifying the weights that define the system’s foundational capabilities.

The resulting methodology is more than a collection of techniques. It is a closed loop:

1. Estimate latent ability using calibrated, item-level responses.
2. Probe frozen activations to locate internally represented concepts.
3. Select concept directions and steer them during generation.
4. Re-evaluate the behavior with the same calibrated measurement model.

This loop separates three questions that are usually entangled: **What can the system do? What does it represent internally? How can its behavior be controlled?** The result is a more faithful account of model capability and a more principled way to align behavior, because both measurement and intervention operate on the distinction between underlying ability and observable expression.