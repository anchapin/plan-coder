<think>
We need craft blog only from atoms, 2 pages. Need unified methodology. Must avoid invented specifics. We can structure problem, approach, mechanisms, validation, workflow, why works. Use SAE learned dictionary, causal interventions, steering vectors, faithfulness. Need distinguish SAE reconstruction and steering perhaps. We must not claim unsupported details too much. Need only info. Can infer methodology. Concrete implementation core.

Potential methodology: "Causal concept engineering pipeline": discover/interpret SAE features, validate explanation causally, derive steering vectors, deploy steering and audit preserving capabilities.

Need perhaps mention train SAEs on activations, reconstruction objective? Sparse dictionary learning specifics inferable. Need not invent loss formula perhaps can state optimize reconstruction + sparsity. Use only atoms means formulas might be okay direct elaboration, but no invented specifics. Could give conceptual objective.

Explain SAEs project dense vectors x into z=... sparse, reconstruct. Each active dim feature. Audit examples, identify feature correlations. Structural faithfulness: necessity/sufficiency via ablation/isolation, measure confidence; simulatability proxy trained? Independent proxy model reproduces decision solely generated explanation. We can say explanation as sole input. Then steering vectors from concepts: direction in latent space. But SAE feature could be vector? Inference steering usually difference-of-means direction in original hidden state. Superatom says concepts directional vectors within latent space. It connects with SAEs perhaps derive vector corresponding to feature. Need avoid unsupported method names. Could suggest identify latent direction associated with feature and intervention. Does "surgical interventions" imply feature ablation.

Workflow:
1 collect activations across inputs.
2 train SAEs dictionary W decoders, sparse codes.
3 interpret dimensions, group correlated dimensions into concept? Superatom says each active single concept. For truthfulness etc select candidate.
4 causal audit: necessity ablate feature, sufficiency isolate/activate feature; proportional confidence shifts. Simultatability generated explanation to proxy. Combine.
5 construct steering vector from validated feature's activation geometry/direction. During inference add scaled vector to hidden states, perhaps along concept axis. Calibrate strength per model/input to preserve fluency/foundation capabilities. Don't overstate exact method. Dynamic intervention.
6 test behavior and capabilities. Re-audit downstream.

Could mention steering is not validated by verbosity only. The unified contribution is "validated concept control": representation decomposition -> causal evidence -> intervention.

Need maybe caveat SAE latent directions high dim vs original hidden. Could say "translate the validated feature into the direction used by the intervention (for example, the decoder vector associated with that feature)" Is that inventing? SAE decoder feature direction is mathematically natural but atom only says SAE higher-dimensional latent and steering concept directional vectors latent. We can phrase "use the feature's associated direction" without decoder. Activation steering likely in model hidden space. Need concrete enough. We can say train SAE, retrieve vector. If using decoder direction, conceptual.

"High-level concepts as specific directional vectors within model's latent space." A SAE feature itself sparse scalar; decoder column vector in activation space is a direction. Could derive. This is standard and reasonable but constrained use only info. We can articulate conceptually, not invent.

"bypassing vulnerabilities of external prompt manipulation while preserving foundation capabilities" mention.

Need plain markdown title. About ~1200 words maybe two pages. Ensure all atoms explicitly covered. Let's draft technical blog style.

Maybe title "From Superposition to Causal Control: A Validated Feature-Steering Pipeline". Sections:
- problem: three failures: polysemanticity, plausibility trap, prompt fragility.
- approach in one sentence.
- mechanisms:
1 representation: train SAEs on dense activations; x ~ D z + maybe residual? Don't specify residual. sparse z, reconstruction. Dictionary. feature maps.
2 validation:
   - necessity: ablate candidate feature and observe confidence/output.
   - sufficiency: isolate feature and observe restoration.
   - simulatability: produce explanation; proxy only explanation to reproduce decision; compare.
  Structural faithfulness means causal and predictive agreement, not just readable labels.
3 steering:
   - derive direction from validated concept feature; identify activation pattern across examples? We can say "represent concept by direction associated with feature" and at inference h' = h + alpha v. That's concrete and directly implied. Dynamic alpha. Avoid claim exact.
   - Feature ablation for surgical diagnostic; steering to behavior.
- end-to-end recipe numbered.
- why works component interactions.
- limitations/principles perhaps no unnecessary caveats but methodology coherent.

Only information from atoms: calibration to preserve foundation capabilities and fluency explicitly. Independent proxy model "attempt to reproduce original decision using solely generated explanation". Need perhaps outputs labels.

Potential issue "concept-specific feature may not be one direction" But atom claims each active dimension single concept, and steering uses concepts directional vectors. We can connect.

"SAEs resolve superposition" claims dictionary higher dimensional sparse. Train with objective balancing reconstruction and sparsity. This is concrete.

"map causal feature circuits" mention.

"without opaque fine-tuning" mention.

Need not invent names or datasets/numbers. We can say no fine-tuning of original network; proxy training perhaps independent. Fine.

Let's ensure output no preamble.
</think>
# From Neural Superposition to Causal Control

Large language models often appear to contain clear, modular concepts—truthfulness, safety, particular reasoning styles—while internally representing them in tangled, polysemantic activations. This creates two connected problems.

First, a neuron’s activation rarely corresponds to one interpretable idea. Because neural networks reuse the same dimensions for many concepts, reading raw activations or individual neurons does not provide a dependable account of the model’s computation.

Second, an explanation can sound plausible without being faithful to the mechanism that actually produced an output. A feature may correlate with a desirable behavior in observational data, yet have little causal effect when the model makes its decision. Prompt-based control has a similar weakness: it can change behavior without reliably changing the underlying representation.

A unified solution is to build a **causally validated concept-control pipeline**:

1. Decompose internal activations into sparse, interpretable features.
2. Verify that those features are genuinely involved in model decisions.
3. Convert validated concepts into activation-steering vectors.
4. Intervene on those vectors at inference time and monitor the resulting behavior.

The central idea is that interpretability should not end with naming a feature. It should continue until the named concept can be causally tested, predict behavior, and be deliberately controlled.

## 1. Build an interpretable representation with sparse autoencoders

The first stage addresses neural superposition directly. Collect dense hidden-state activations from the model and train a Sparse Autoencoder as a dictionary learner.

Conceptually, the SAE maps an activation \(\mathbf{x}\) to a high-dimensional latent code \(\mathbf{z}\):

\[
\mathbf{z} = \operatorname{Encoder}(\mathbf{x}),
\]

where \(\mathbf{z}\) is constrained to activate only a small number of dimensions. The SAE is trained to reconstruct the original activation while keeping the latent code sparse. The resulting dictionary learns directions associated with recurring internal concepts.

This produces an important change in the unit of analysis. Instead of asking what a dense neuron represents—which may be several concepts at once—we can ask:

- Which sparse feature activates?
- Which inputs activate it?
- Does the feature appear in the computation of a particular output?
- Does manipulating it change that output?

Each active latent dimension is intended to correspond to a comparatively monosemantic feature. This makes it possible to inspect the model’s internal computation as a collection of distinguishable primitives rather than an opaque activation vector.

SAEs also provide the representational substrate for causal analysis. A candidate feature can be ablated, isolated, or selectively amplified, making it possible to move from correlation to intervention without modifying the model’s weights.

## 2. Establish causal faithfulness, not merely a plausible story

A readable feature label is not enough. A model may activate a “truthfulness” feature on truthful answers, but that observation does not establish that truthfulness causes the answer. To avoid the plausibility trap, the methodology evaluates candidate features through two complementary forms of causal perturbation.

### Necessity

Test whether a feature is required for the model’s behavior by ablating it from the activation and replacing it with an uninformative value. If the model’s confidence or decision changes in the expected direction, the feature has demonstrated causal necessity.

For example, if a concept associated with truthfulness is removed from a decision-relevant representation, the model may become less likely to produce a truthful answer. The key evidence is not merely that the output changes, but that confidence shifts proportionally with the intervention.

### Sufficiency

The complementary test asks whether activating the feature in isolation can account for the relevant behavior. If isolating the feature is sufficient to recover or strongly restore the model’s original decision, it has demonstrated causal sufficiency.

Necessity and sufficiency should be interpreted together:

- Necessity shows that the model relies on the feature.
- Sufficiency shows that the feature carries behaviorally important information.
- Together, they connect an interpretable concept to the model’s actual parametric pathway.

This turns “the model appears to use this feature” into a measurable claim about the mechanism driving its output.

## 3. Test whether the explanation can reproduce the decision

Causal perturbation is necessary but not sufficient for a complete interpretability claim. A faithful explanation should also be predictive. The methodology therefore introduces a simulatability test.

For a given model decision:

1. Generate an explanation from the sparse features and causal evidence associated with that decision.
2. Give that explanation, without access to the original model’s hidden state, to an independent proxy model.
3. Ask the proxy to reproduce the original decision.
4. Compare the proxy’s prediction with the source model’s output.

The proxy must rely solely on the generated explanation. If it cannot recover the decision, the explanation may be linguistically plausible while omitting the information that actually matters. If it can, the explanation contains a predictive account of the model’s behavior.

Simulatability complements necessity and sufficiency by testing a different property. Necessity and sufficiency ask whether manipulating a feature changes the system. Simulatability asks whether an independent system can use the explanation to model the same decision. Together they provide a structural account of faithfulness: the explanation is causally involved and predictively informative, rather than merely post hoc.

## 4. Turn validated concepts into steering vectors

Once a feature has survived causal and predictive validation, it becomes a candidate control point for inference-time activation steering.

The associated concept is represented as a directional vector in the model’s latent activation space. During a forward pass, the vector is added to the hidden state along the concept’s axis:

\[
\mathbf{h}' = \mathbf{h} + \alpha \mathbf{v},
\]

where \(\mathbf{v}\) is the steering direction and \(\alpha\) controls the strength of the intervention. The intervention can be applied dynamically during inference rather than encoded into the model through weight fine-tuning.

This mechanism supports two related forms of control:

- **Surgical ablation:** suppress a validated feature to test or disable its behavioral contribution.
- **Targeted steering:** add the concept’s direction to promote a behavior such as greater truthfulness, stronger safety behavior, or a desired reasoning style.

Because steering acts on the internal representation rather than relying only on an external instruction, it is less vulnerable to the failure modes of prompt manipulation. The prompt may request a behavior without stably changing the relevant internal feature; steering directly alters the conceptual axis that has been causally tied to that behavior.

Intervention strength should be calibrated to produce the intended behavioral shift without degrading the model’s foundational capabilities or linguistic fluency. Over-steering along a concept direction may force the feature too strongly, causing unrelated behavior to collapse. The goal is therefore not maximal activation, but a controlled shift that preserves the rest of the model’s competence.

## 5. Put the pipeline into practice

A complete implementation follows a repeatable sequence.

### Discover candidate concepts

Run the model on representative inputs and collect internal activations. Train a sparse autoencoder over those activations and examine which latent dimensions activate across contexts. Use activation examples and feature labels to identify candidate concepts such as truthfulness, safety, or a particular reasoning style.

### Select decision-relevant features

Identify features that participate in meaningful outputs rather than features that merely correlate with broad input statistics. The same feature should have a coherent interpretation across a range of activations before it becomes a candidate control point.

### Test causal necessity and sufficiency

Ablate each candidate feature in decision-relevant cases and measure the resulting shift in model confidence or behavior. Then isolate or activate the feature to test whether it can restore the relevant behavior. Reject concepts whose causal behavior does not support their labels.

### Test explanatory simulatability

Construct an explanation from the validated feature account. Give it to an independent proxy model as the only available information and compare the proxy’s prediction with the original model’s decision. Use failures here to refine which features or interactions the explanation omits.

### Derive and calibrate steering vectors

Represent the validated concept by its associated latent direction. Apply the direction during inference at a controlled magnitude. Evaluate whether the targeted behavior changes while the model retains its baseline capabilities and fluency.

### Re-audit after intervention

Activation steering changes the computation that interpretability is meant to explain. Re-run feature analysis and causal checks after steering to confirm that the intended pathway changed and that unexpected effects have not been introduced.

## Why the Components Work Together

The three components solve distinct but linked problems.

**Sparse autoencoders provide the vocabulary.** They replace dense, polysemantic activations with sparse features that can be inspected and manipulated.

**Causal validation establishes that the vocabulary is real.** Necessity and sufficiency testing identify features that participate in the model’s decision mechanism, while simulatability verifies that the resulting explanation is predictive rather than merely plausible.

**Activation steering operationalizes the validated account.** A concept that has been decomposed, causally tested, and predictively verified can be promoted from an interpretation into a reliable control surface.

The resulting methodology is stronger than either feature extraction or steering alone. SAEs without causal tests may produce convincing but spurious interpretations. Causal tests without sparse decomposition can identify important neurons while leaving their semantics opaque. Steering without validation may alter behavior through an unidentified pathway, making the intervention difficult to explain or trust.

By connecting all three, the approach creates a closed loop:

\[
\text{representation} \rightarrow
\text{causal verification} \rightarrow
\text{predictive explanation} \rightarrow
\text{targeted intervention} \rightarrow
\text{re-audit}.
\]

The collective goal is to move from **seeing internally meaningful features** to **knowing which features cause behavior** and finally to **controlling those features deliberately**. That yields an interpretability method in which human-readable concepts are simultaneously auditable, testable, and usable for precise inference-time alignment.