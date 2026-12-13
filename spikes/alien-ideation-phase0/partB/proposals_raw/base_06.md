<think>
We need craft blog ~2 pages markdown only. Need use only atoms, no invented specifics. Need coherent methodology. Need ensure all details. We can synthesize: evaluate AI as latent proficiency via IRT; diagnostic probes internal activations frozen; structural faithfulness via causal perturbation/reconstruction, necessity sufficiency, simulatability. Need step-by-step mechanism, interactions, why. Avoid overclaiming, perhaps framework named generically not specific method names? Can call "latent capability evaluation and causal audit". Don't invent method names. Need plain markdown.

Need distinguish task item difficulty/discriminability, probabilistic response. Adaptive testing. Diagnostic probes computationally constrained auxiliary classifiers on frozen internal activations; maps vectors concepts/factual awareness/structural logic; layers. Causal interventions ablate/isolate features confidence shifts; proxy models explanation-only reconstruct decision. Tie: IRT defines capability estimand, probes hypotheses latent representations, causal tests validate explanation. Final contribution perhaps "evidence pipeline". Mention questions filtered. Could discuss outputs.

Two pages ~1200 words maybe desired. Let's formulate polished technical blog. No citations because unavailable. No named methods beyond atoms. "IRT" explicitly given. Avoid claiming exact statistical formulas? We can include generic item response expression? Concrete enough. Could say fit probabilistic item model to correct/incorrect responses, estimate latent ability/item params. Not specific formula. Adaptive selection. Diagnostic probes frozen model. For structural logic perhaps auxiliary classifiers. Validation: necessity ablate feature, sufficiency restore/insert? Atom says ablating or isolating key features. Use perturbations and proportional confidence shifts. Simulatability proxy receives generated explanation, reproduce original decisions; compare. Need be cautious "causal pathway". Explain why interactions.

Let's deliver.
</think>
# Measuring What Models Know, Represent, and Actually Use

Benchmark scores are useful, but they answer only a narrow question: how often did a model produce a correct answer on a particular collection of tasks? They do not establish whether the model possesses a stable capability, whether the relevant knowledge is present internally, or whether a proposed explanation reflects the mechanism that actually drives the decision.

This ambiguity creates three related problems. First, aggregate performance can conflate the model’s underlying proficiency with the difficulty and design quality of individual evaluation items. Second, a model may contain latent knowledge or concepts that are not reliably expressed in its final output. Third, a plausible explanation can describe behavior without representing the model’s real internal logic—the “plausibility trap.”

A coherent methodology can address all three problems by combining psychometric measurement, diagnostic probing, and causal faithfulness testing. The resulting approach treats evaluation as an evidence pipeline: estimate a test-invariant latent capability, inspect the internal representations associated with that capability, and then verify that the discovered mechanisms are causally responsible for behavior.

## From Benchmark Scores to Latent Proficiency

The first stage uses psychometric frameworks such as Item Response Theory (IRT) to model evaluation at the level of individual tasks rather than reducing a benchmark to a single average.

For each task, the model’s observed response is treated as a probabilistic interaction between two components:

- The system’s latent ability or proficiency.
- The task’s inherent difficulty and ability to discriminate between systems with different proficiency levels.

An IRT-style model estimates these quantities jointly from performance patterns. A difficult task provides relatively little separation between strong and weak systems, while a highly discriminative task sharply differentiates them. Poorly designed items can also be identified and filtered when their response patterns do not behave as valid measurements.

The key benefit is test invariance. The target is no longer “performance on benchmark X,” but a latent proficiency estimate that should remain comparable across task sets. This makes it possible to combine heterogeneous evaluation items without assuming that every question has equal informational value.

The methodology can also use this structure adaptively. After each response, the estimated latent ability and the remaining item characteristics determine which task should be presented next. Tasks that provide the greatest discrimination near the current ability estimate are selected, reducing the number of evaluations needed to predict proficiency on unseen challenges.

IRT therefore supplies the measurement backbone for the methodology. It defines what capability is being estimated and which observations are informative. However, it does not by itself explain where that capability resides inside the model or whether a particular internal feature is responsible for the observed behavior.

## Probing Internal Representations

The second stage moves beneath the final output. Instead of asking only whether a model answers correctly, diagnostic probing examines the frozen internal activations of the network.

A computationally constrained auxiliary classifier is trained against each relevant activation vector or layer. Because the main model remains frozen, the probe is used only as a measurement instrument; it does not modify the model’s foundational weights. Its limited capacity encourages the research team to test whether a concept is linearly separable in the inspected representation rather than allowing an overly expressive probe to manufacture a classification from incidental information.

By varying the layer and training the probe on different targets, researchers can:

- Map high-dimensional activation spaces to semantically meaningful concepts.
- Detect latent factual awareness that is not consistently expressed in external answers.
- Identify whether structural logic is explicitly represented.
- Localize the approximate layer or stage at which a concept emerges.
- Recover candidate directions or features that may support behavioral steering.

These probes turn internal representations into testable hypotheses. If a probe detects a concept at one layer but not at an earlier one, this suggests a possible emergence point. If the concept is detectable internally but absent from final answers, the gap becomes an object of investigation rather than being mistaken for a lack of capability.

Yet linear separability alone does not establish that a concept causes the model’s decision. A representation may contain information that is correlated with the answer without being used to produce it. This is where the third stage is necessary.

## Testing Structural Faithfulness Causally

The final stage evaluates whether an interpretation actually captures the model’s decision logic. It combines causal perturbation with predictive reconstruction.

### Necessancy and sufficiency

For a candidate feature, vector, or concept, researchers perturb the model and observe the resulting change in output or confidence. Two complementary questions matter:

- **Necessity:** If the candidate feature is ablated, does performance or confidence decline in a way consistent with the feature being necessary for the decision?
- **Sufficiency:** If the candidate mechanism is isolated or restored while competing influences are suppressed, is it enough to recover the relevant decision behavior?

The important signal is not merely that performance changes, but that the change is proportional and directionally consistent with the proposed interpretation. Ablating a feature claimed to encode a particular concept should reduce reliance on that concept; isolating the mechanism should preserve or reproduce the associated decision effect.

These interventions move the audit beyond correlation. They test whether the candidate representation occupies a causal role in the pathway from internal state to output.

### Simulatability

Causal interventions are paired with a reconstruction test. An independent proxy model receives only the generated explanation or extracted representation and attempts to reproduce the original model’s decision. The explanation is therefore forced to function as a predictive account rather than a persuasive narrative.

If the proxy can accurately reconstruct the original decision using the explanation alone, the explanation contains behaviorally relevant information. If it cannot, the explanation may still sound plausible while failing to represent the actual mechanism. This test complements perturbation: one checks what happens when a claimed mechanism is removed or isolated; the other checks whether the claimed mechanism carries enough information to predict behavior independently.

## A Unified Evidence Pipeline

The three mechanisms form a sequential and mutually validating workflow.

1. **Establish a measurement model.**  
   Collect item-level responses and fit a psychometric model that separates latent proficiency from task difficulty and discriminability. Filter invalid or uninformative items and, where useful, select the next task adaptively.

2. **Generate internal hypotheses.**  
   Use constrained probes on frozen activations to identify candidate concepts, factual signals, structural representations, layers of emergence, and possible steering directions. Compare what is latent internally with what is expressed externally.

3. **Intervene causally.**  
   Ablate or isolate candidate features and measure proportional changes in confidence and behavior. Reject interpretations whose predicted causal consequences do not appear.

4. **Reconstruct behavior independently.**  
   Give the explanation or extracted mechanism to an independent proxy and test whether it can reproduce the original decision. Reject narratives that explain the output rhetorically but not predictively.

5. **Triangulate the conclusion.**  
   A credible capability claim should align across the pipeline. The psychometric model should show stable, item-invariant proficiency; diagnostic probes should identify a plausible internal representation; and causal and reconstruction tests should show that the representation is actually used to generate the relevant behavior.

This division of labor prevents any single signal from being overinterpreted. IRT establishes that the measured capability is not merely an artifact of the evaluation set. Probing establishes that relevant information is available in the model’s internal state. Causal perturbation establishes that the proposed mechanism is not merely correlated with behavior, while simulatability establishes that the explanation is sufficiently informative to support the decision independently.

The methodology ultimately replaces a single benchmark score with a layered account of AI capability: a latent, test-invariant estimate; a map of where relevant concepts are represented; and a causal test of whether those representations explain what the system actually does. Together, these mechanisms provide a more defensible answer to the central evaluation question—not just whether a model can produce an answer, but whether it possesses the capability, whether that capability is internally represented, and whether the proposed account of its behavior is faithful.