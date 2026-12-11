<think>
We need craft ~2 pages, only atoms. Need unify methodology. Need be careful "provenance forensically determined" possibly detection. Architecture: decision framework with separate verification capability, generation, provenance via divergence. We can call maybe "evidence-gated sequential intelligence" but names invented? Constraint don't invent specific method names. General terminology okay. Need concrete implementation based only atoms. Explain states actions rewards, belief state POMDP. Latent competencies separate modules, evaluate and invoke. Generation trajectory and provenance scoring. Could combine: agents generate plans, outputs assessed for generated/human, maybe provenance as state/reward and verification confidence. Need not claim textual provenance solves factual truth. Distinct channels.

"Use only information" means no additional techniques beyond listed perturbation, proxy mapping, local variance, entropy, prompt sensitivity, RL/search. Mention state/action/reward.

Structure. Problem: generated text indistinguishable, latent knowing not reliably deployed, one-shot generation no delayed goals. Approach three coupled layers perhaps: capability verification, trajectory planner, forensic evaluator. A coherent methodology.

Implementation:
- Represent task as POMDP/MDP. State includes interaction context, evidence, verifier outputs, uncertainty. Actions include tokens, cognitive strategies/tool calls; delayed reward task success.
- Build architecture separating latent assessor from expressive generator and execution controller. Assessor internal truth/factual/rule signals. Generator conditioned on assessor signals? Structural uncoupling means cannot assume; bridge via calibrated explicit interface and challenge tests. Abstract recognition benchmark. Controller selects whether answer/regenerate/tool etc.
- For forensic provenance, score each candidate text / segments based distributional divergence from optimal predictability. Baseline optimal/proxy model. Features: entropy, low-entropy smoothness, syntactic invariance, prompt hypersensitive, perturbation probability curvature, proxy distribution mapping, local variance. Compare human burstiness/hierarchical logic. Perhaps sequence score accumulated in state, update action policy and rewards. Need phrase not absolute? Atom says reliably distinguish. We can say provenance estimate.
- interaction: assessment and forensics provide observations; planner updates belief, chooses action. Reward delayed success and constraints perhaps cannot add integrity reward? ultimate task success. Can say reward includes defined task success; no add provenance unless objective? Goal maybe all together. Forensics can route text or flag. Need connect.

Why works: each solves layer; latent capacities exposed and routed; long horizon; fingerprints.

Maybe "competence-performance gap": Have verifier analyze candidate independent from generator, then generator must use signal. Need acknowledge this doesn't guarantee prose quality. Feedback loop.

Concrete walkthrough maybe:
1 task and environment.
2 initialize belief state.
3 generate candidate.
4 assessment.
5 forensic.
6 controller action.
7 update.
8 terminate/reward/train.

Could describe two passes: runtime and training. RL/search update policies over trajectory. State not only raw context but cumulative interaction and assessments. POMDP uncertainty. Actions intermediate.

Need not invent names. No specific numbers. No unsupported metrics. "calibrated" might be technical but not directly in atoms. Could use evidence. Don't mention supervised labels etc.

Potential issue using only info from atoms means no new claims. Keep close.

Title generic. Around 1300 words perhaps two pages. Plain markdown.

Need ensure "causal application" and contextual robustness represented in latent vs overt. Include all latent truth discrimination factual encoding abstract rule recognition, and expressive mechanisms text generation, causal application, contextual robustness.

"syntactic invariance" perhaps invariance under syntactic perturbation? Atom says characterized by low-entropy smoothness, syntactic invariance, hypersensitivity to prompt constraints. Explain probe formatting? We can say vary prompts/perturb and see probability response.

Forensic mechanism mathematical: Define log probability under reference model, divergence D(p_ref || p_text?) Optimal language model probability. Text distribution divergence. We can state token-level surprisal and curvature. Proxy map. local variance. Compare to human. Avoid exact formula maybe concrete enough: compute average negative log likelihood, entropy, variance. "distributional divergence" needs concrete implementation. Candidate token sequence x: reference probabilities q, compute average negative log-likelihood and divergence between q and empirical token distribution; proxy-model mapping; perturb sequence and reference logits; track local variance across windows. Entropy smoothness and prompt sensitivity. We can provide equations but no invented method names. Is formula okay? Yes. "optimal language-model predictability" represented by strong LM? "reference/proxy". Don't specify stronger.

Could avoid calling reference "optimal" because LLM. Mention optimum-like distribution from reference LM.

Use forensic score not just raw NLL because human can low probability. Combine features. Segment-level local variance catches bursts. This is reasonable synthesis from atom.

How planner uses provenance? In tasks requiring provenance, can set delayed reward only once classification correct? Not stated. Could state provenance observation can be added to state and influence action selection (e.g. flag, re-generate). Does this fit all? yes. Or two coupled applications: provenance analysis of generated outputs and agent decision making. But "could have produced all together" wants unified. Use state observation.

Could explain provenance not proof of human authorship? The atom asserts forensic. Avoid caveat beyond atoms.

"agents workflows as MDP/POMDP" all good.

Maybe title "A Decision-Theoretic Approach to Reliable Generative Systems" with sections. No invented method name. Don't imply named.

Let's draft clear.

Need no JSON/code block.

Approach:
- Three representations: epistemic state, trajectory, provenance.
Maybe use a single POMDP with latent assessment and forensic observation.

At each turn:
A state s_t includes prompt/history, intermediate computations, verifier judgments, provenance observations, current uncertainty.
Action includes token, strategy, tool.
Transition updates.
Reward only at terminal.

Capability layer:
Independent verifier operates on candidate/context and returns latent signals. Generator produces expression. Bridge ensures controller receives signals and can regenerate etc. "Internal verifier must not be inferred from fluent output". Good.
Provenance:
Compute model distribution p_theta for text under proxy. NLL and divergence. For each segment/perturb:
- entropy, local log-prob variance
- perturb text/syntactic variants, compare induced probability vector; curvature
- map output under proxy distributions
- prompt constraints variations
Generated signature. Human burstiness hierarchical logic.
Potential concern proxy model mapping text's likelihood isn't distribution mapping. Fine.

Interaction:
Planner receives latent truth etc and provenance. Tool invocation action if uncertain. Could selecting "tool invocation" be based on assessment. Search/RL.
Training objective delayed reward.

Potential "causal application": verifier may recognize rule but controller uses rule to choose actions. To close competence-performance, route assessment to action controller and require separate challenges. "contextual robustness" test across paraphrases/perturbations, stable inference. Again no specific method names.

Why works section mapping atoms.

Need include all mechanisms exact: perturbation-induced probability curvature, proxy-model distribution mapping, local variance tracking. Yes.

Could have forensic computed for outputs at checkpoints, not just final. As text grows, score updates and state; agent can flag. Good.

"human authorship high entropy burstiness and hierarchical logic" compare.

Maybe no caveat that forensic detector false positives; not required. But methodology needs responsibly distinguish; atom says reliably. Fine.

Let's answer.
</think>
# Decision-Centric Intelligence with Latent Verification and Forensic Provenance

## Problem

Modern generative systems expose three related failures.

First, fluent text does not necessarily reflect what a model internally understands. A network may discriminate true from false statements, encode facts, or recognize an abstract rule without being able to express those judgments reliably. Conversely, a fluent response may hide a weak or absent internal capability. This is a competence–performance dissociation: recognition and verification are structurally separated from generation and action.

Second, machine-generated and human-authored text can be difficult to distinguish because both are judged primarily through surface-level plausibility. Yet machine generation leaves statistical traces. Sequential optimization favors locally probable continuations, producing characteristic smoothness, low entropy, and sensitivity to prompt-level constraints. Human writing tends to exhibit more burstiness, variability, and hierarchical organization.

Third, treating generation as isolated next-token prediction removes the temporal structure of real work. Useful behavior often requires a sequence of intermediate decisions, tool use, verification, recovery from errors, and delayed feedback.

A unified approach is needed that treats generation, internal assessment, provenance analysis, and long-horizon control as parts of one decision process.

## Approach

Represent the overall system as a Markov Decision Process, or a POMDP when the state is incomplete or uncertain.

The state at step \(t\), denoted \(s_t\), contains more than the prompt and generated history. It includes:

- The cumulative interaction context.
- Intermediate reasoning or computational results.
- Internal verification signals for truth, factual consistency, and rule recognition.
- Evidence about the provenance of candidate text.
- The current uncertainty about both task state and the system’s own capabilities.

An action \(a_t\) may be a generated token, an intermediate cognitive strategy, a verification step, or a tool invocation. The environment transitions to \(s_{t+1}\), and terminal task success produces a delayed reward. This framing allows reinforcement learning and search to optimize an entire trajectory rather than rewarding only an isolated next token.

The methodology connects three mechanisms:

1. A latent assessment layer that identifies what the model knows or can verify.
2. A forensic provenance layer that measures the statistical signature of a text.
3. A decision controller that uses both layers to choose the next action.

The critical design choice is to keep assessment, expression, and control functionally distinct while allowing them to exchange explicit signals.

## Separating Internal Competence from Overt Output

The system should not infer internal competence merely from the quality of its own prose. Instead, it runs a separate assessment process over candidate claims, factual encodings, inferred rules, or contextual interpretations.

This assessment layer produces internal signals for:

- Truth discrimination.
- Factual encoding.
- Abstract rule recognition.
- Whether a proposed action is supported by the available evidence.
- Whether recognition remains stable under changes in context.

The expressive layer then produces text, while the controller decides how to use the assessment results. This prevents a fluent generator from masking an unreliable internal judgment.

To reduce the competence–performance gap, assessment information must cross the separation explicitly. When the verifier recognizes a valid rule but the generated answer fails to apply it, the controller can continue generation, invoke another strategy, verify the candidate again, or use a tool. When the verifier cannot establish a claim, the system can treat that uncertainty as part of the state rather than confidently presenting the claim.

Contextual robustness is evaluated in the same way: recognition should persist across altered contexts, and failure to maintain a recognized fact or rule becomes evidence that must update the trajectory.

## Measuring Textual Provenance

For every candidate output—or for intermediate segments when attribution matters—the forensic layer estimates whether the text reflects sequential language-model optimization or more idiosyncratic human authorship.

Let \(x\) be a candidate sequence and \(p\) the token distribution of a reference language model. The layer combines several complementary measurements.

### Distributional divergence

The system computes how closely the text follows highly probable continuations under \(p\), rather than relying only on surface stylistic cues. Relevant signals include token-level negative log-likelihood and the divergence between the reference distribution and the distribution observed in the text.

Machine-generated text should align more closely with the model’s statistical preferences, while human-authored text is more likely to contain lower-probability choices that still form coherent, hierarchical arguments.

### Perturbation-induced probability curvature

The text is perturbed, and the resulting changes in model probability are measured. Curvature captures how sharply likelihood responds to small changes in wording or structure.

A statistically optimized passage tends to remain highly probable under limited syntactic and semantic variation. Its likelihood profile is therefore comparatively invariant. Human passages can contain locally surprising choices whose meaning remains stable even when their exact realization changes. Prompt constraints provide another probe: machine-generated output is expected to react strongly to instructions that constrain form, style, or content, whereas human authorship need not follow the same optimization path.

### Proxy-model distribution mapping

The candidate is mapped through one or more proxy models, and the resulting probability distributions are compared. Agreement between proxy models indicates that the text occupies a broadly accessible region of language-model probability space. Systematic disagreement or unusual local structure provides evidence for non-machine composition.

### Local variance tracking

Likelihood and entropy are tracked over local windows rather than only across the full document. This exposes burstiness and abrupt variation that global averages can hide.

The resulting provenance representation combines distributional divergence, entropy smoothness, syntactic invariance, prompt sensitivity, perturbation curvature, proxy-model agreement, and local variance. The forensic state then reflects a profile characteristic of optimized generation or human authorship, including the burstiness and hierarchical logic associated with human text.

## Closing the Decision Loop

The three layers operate iteratively.

1. The controller initializes a state from the prompt, environment, available context, and prior assessments.
2. The expressive component produces a candidate response or intermediate result.
3. The latent assessment layer evaluates truth sensitivity, factual consistency, rule recognition, and contextual stability.
4. If needed, the forensic layer computes distributional and perturbation-based provenance signals for the candidate.
5. The controller updates its state with both kinds of evidence.
6. It selects the next action: continue generation, alter the cognitive strategy, invoke a tool, regenerate a segment, or terminate.
7. Terminal task success supplies the delayed reward, allowing reinforcement learning or search to improve the full policy.

Provenance evidence can therefore alter behavior within the same trajectory. An output that appears plausible but carries a strongly machine-optimized profile can be treated differently from one with the burstiness and structural irregularity of human composition, depending on the task’s objective. Likewise, a recognized rule that the generator failed to apply can trigger further deliberation rather than immediate termination.

This design makes the system’s hidden capacities observable through a dedicated assessment channel and makes textual provenance measurable through distributional analysis. The decision framework then determines how those observations affect future actions.

## Why It Works

The approach addresses each failure at the level where it originates.

Internal assessment prevents competence from being conflated with expression. By evaluating recognition independently and routing the results back into the controller, the system can detect when it knows something it has failed to say or apply.

Forensic analysis avoids judging authorship solely by style. Distributional divergence identifies alignment with optimized token prediction, while perturbation curvature, proxy mapping, and local variance reveal the corresponding mathematical fingerprints. Comparing these measurements also preserves the distinctive burstiness and hierarchical structure of human writing.

Finally, the MDP/POMDP formulation supplies the missing temporal structure. Tokens, cognitive strategies, and tool calls become actions in a trajectory; assessments and provenance measurements become state updates; and task success becomes a delayed reward. Search and reinforcement learning can then optimize error recovery and long-term viability rather than merely local fluency.

Together, these mechanisms yield a single methodology: generate within a sequential decision process, independently verify internal competence, measure the distributional provenance of candidate text, and let those signals govern the next action.