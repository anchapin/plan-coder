<think>
We need craft ~2 pages markdown. Need only info atoms. Unified methodology: perhaps structured grounded constrained generative agents with prompt optimization. Need carefully avoid invented specifics beyond reasonable synthesis. Explain steps.

Need not name methodology perhaps title generic. Problem: probabilistic agents fail constraints, prompts heuristic, semantic physical gap. Approach closed-loop optimize prompts, constrained decoding, hierarchical grounding. Interactions: automated prompt optimizer evaluates components under downstream structured generation + embodied outcomes. Formal constraints perhaps schemas and automata. Grounding constraints feed finite-state etc. Need be cautious: atom 1 says formal language structures FSM PDA prefix trees; invalid paths; deterministic structural/factual guarantees (factual oddly grammar). We can say specified constraints.

Two pages perhaps 1300 words. Plain markdown. Structure. Explain mechanisms concrete.

Need use only atom info. We can elaborate logical implications but no unsupported claims. Specific implementation core possible: represent grammar/state, mask logits, optimizer enumerates/mutates system/user, hierarchy shared embeddings etc. Automated optimization evaluation requires target metrics accuracy/generalization and execution success? Derived. Need state fitness perhaps evaluate prompts against tasks using constrained generation and physical constraints. Bilevel refinement paired system/user instructions. Hierarchical tree pruning. Need articulate pipeline.

Potential issue combining grounding with constrained decoding: upper planner output language generated constrained by task grammar, lower grounding maps it. Formal grammar of action schema and physical constraint profiles. Factual constraints? Maybe knowledge grounding represented as language structures? Atom says schemas, hallucinations. Could say guarded content constraints, but not invent mechanisms. Use "where representable by guardrail". Factual guarantees from formal structures maybe finite vocab etc.

Let's draft title and sections.

"From Unconstrained Models to Reliable Grounded Agents" methodology.

Problem:
Three failure surfaces:
- invalid outputs despite fluency
- prompt brittleness
- abstraction/action disconnect.

Thesis co-design semantic interface. A language model operates inside explicit formal and physical interfaces; optimizer discovers interface prompts.

Architecture:
1 formal task/action language. FSM/PDA/trie. State.
2 prompt optimizer.
3 hierarchical grounding planner/controller.
4 closed loop perhaps evaluation.

Step-by-step:
- Define task schema and constraints
- initialize prompt fragments
- sample system/user components, hierarchical search prune
- for each prompt, model generation with mask based on current automaton. Prefix tree exact? PDA stack state. Token candidate leads invalid path masked; valid remain. No parameter updates.
- Score candidate on task metric; perhaps downstream. Bilevel refine.
- generated high level plan converted via shared embedding, predictive visual state, affordance filter, hardware profile into motor. Verify dynamically and revise.
- feedback for optimization? Atom doesn't explicitly say optimizer feedback from grounding, but coherent methodology can say evaluation measures eventual accuracy/execution and feeds search. Is that invented? It is synthesis. likely okay.
- output generated semantically constrained plan, lower execution.

Key mechanisms details:
constrained decoding pseudocode perhaps.
- Maintain state q, stack sigma if PDA
- mask logits: allowed = union transitions labels, ensure extension exists in trie
- select argmax/sample among allowed. Transition.
- termination accepts.
Would be concrete.

Prompt optimization:
system rules/exemplars/format; population; mutation; tree prune; paired roles bilevel. Evaluation criteria accuracy robustness; no need numbers.

Grounding:
semantic planner, translator, controller. Shared multimodal embedding aligns concepts and observations; predictive visual state; affordance filters remove infeasible interactions; hardware profiles enforce kinematic limits. dynamic verify and replan/translate.

Interactions:
Prompt opt shapes semantic interface but formal masks ensure hard guarantees; grounding narrows semantics further. Important distinguish hard vs soft. Prompt-level constraints soft, decoding hard; physical hard at execution layer perhaps motor profiles.
Language goal -> grammar-compliant actions -> grounding.

"Why works": divide concerns, formal guarantees not learned, search, hierarchy. Avoid claim facts? constrained ensures predefined guarantees.

Need mention prevents logical hallucinations and syntactic correctness as per atom. "factually invalid content" perhaps formal factual schema.

Could mention "without parameter updates" strongly.

Potential concern only information from atoms means not introduce training, datasets, numbers. Fine.

Let's ensure all components explicitly:
atom1 all formal language examples, logit masking, current state, no updates.
atom2 combinatorial, hierarchical tree pruning, bilevel paired system/user, discrete components.
atom3 hierarchical grounding all intermediate translation frameworks and layers.
Connect.

Use around 1400 words. Markdown only.
</think>
# From Fluent Models to Reliable Grounded Agents

Large generative models can express sophisticated reasoning, yet three gaps prevent their outputs from becoming dependable autonomous behavior:

1. **Generation is probabilistic, but many tasks require exact compliance.** A fluent answer may violate a schema, contain an invalid action sequence, or assert something excluded by the task.
2. **Prompts are optimized by intuition rather than search.** Rules, examples, and output-format instructions are difficult to tune because their effects interact across many possible configurations.
3. **Abstract plans do not automatically become physical actions.** A semantic goal such as “move the object” must be translated into commands that respect perception, object affordances, and hardware constraints.

A unified methodology addresses these gaps as one closed-loop system: **optimize the model’s semantic interface, enforce formal validity during decoding, and ground high-level plans through hierarchical physical control**.

## Approach: Constrained, Prompt-Optimized, Hierarchical Generation

The system has three coupled layers:

- A **prompt optimization layer** searches for effective system and user instructions.
- A **constrained decoding layer** turns formal task rules into hard generation-time guards.
- A **hierarchical grounding layer** translates semantically valid plans into dynamically verified motor commands.

The layers divide responsibility according to the kind of constraint they enforce. Prompt optimization improves how well the model understands and expresses the task. Constrained decoding guarantees that the resulting language follows predefined structural rules. Grounding ensures that the language corresponds to actions that can be executed in the current physical environment.

This separation is central: prompt quality is no longer responsible for producing absolute correctness, and physical feasibility is no longer left to a language model’s implicit knowledge.

## 1. Define the Task as a Formal Language

Before generation begins, the task’s allowable structure is represented using formal-language machinery. Depending on the task, this may include a finite state machine, a pushdown automaton, or a prefix tree.

Each permitted object, action, field, or continuation is represented as a vocabulary transition. The current generation state captures what remains valid:

- A finite state machine records the current task phase.
- A pushdown automaton additionally maintains the stack needed for nested structures.
- A prefix tree records whether a partial sequence can still be completed.

These structures encode predefined schemas and constraints. They make invalid paths explicit rather than hoping that the model will reproduce them reliably from examples.

## 2. Constrain Decoding at Every Token

Constrained decoding integrates the formal guardrails directly into autoregressive generation. For each generation step, the decoder computes the current formal state and masks the logits of every token that would move the model onto an invalid path.

Concretely, the procedure is:

1. Maintain the current state of the relevant formal automaton or prefix tree.
2. Determine the set of vocabulary tokens whose transitions preserve validity.
3. Mask all other token logits.
4. Select or sample a model output only from the remaining valid tokens.
5. Advance the formal state and repeat.
6. Accept only a complete sequence that reaches an accepting state.

For a finite state machine, validity can be checked through ordinary state transitions. For a pushdown automaton, the transition check also includes the stack. For a prefix tree, a token is admissible only when it extends a valid prefix with a possible completion.

Because invalid continuations are removed before selection, the model cannot emit them under the defined grammar. This provides deterministic adherence to the schema, prevents logically or factually invalid outputs covered by the formal guardrails, and guarantees syntactic correctness. Crucially, none of the underlying model parameters need to change: the constraints are applied through decoding-time state tracking and logit masking.

Formal validity is therefore a hard guarantee, not merely another instruction in the prompt.

## 3. Optimize the Prompt as a Discrete Search Problem

Hard constraints prevent invalid outputs, but they do not by themselves ensure that the model interprets a task effectively. The methodology therefore treats prompt construction as an explicit optimization problem.

A candidate prompt is decomposed into discrete components such as:

- Task rules
- System-level instructions
- User-level instructions
- Exemplars
- Formatting constraints

The optimizer systematically generates and evaluates combinations of these components. It can use combinatorial search to explore distinct arrangements, hierarchical tree pruning to discard unproductive branches, and mutation to escape local optima.

The system and user portions are refined in a bilevel process rather than tuned independently. The higher-level system instruction can define the task’s general behavior while the user instruction specifies the concrete request or output form. Their interaction is evaluated as a pair, allowing the optimizer to discover configurations in which the two roles reinforce one another.

Each candidate is tested by running the target model and measuring its task performance and robustness. The search retains, mutates, or refines prompt components according to those results. This replaces manual trial-and-error with a repeatable procedure for aligning the prompt’s semantics with the model’s learned statistical representations.

The optimizer does not need to discover hard guarantees on its own. Its role is to maximize accuracy and generalizable task performance while the constrained decoder supplies formal guarantees.

## 4. Ground Plans through a Hierarchical Control Architecture

For embodied tasks, a grammar-compliant plan is still an abstract description. The grounding layer bridges the modality gap between semantic reasoning and physical execution through explicit intermediate representations.

At the highest level, the language model plans the task while constrained decoding enforces the structure of valid plans. The plan is then passed to a translation layer that connects linguistic concepts to the current environment.

Several grounding mechanisms operate together:

- **Shared multimodal embedding spaces** align abstract concepts with perceptual information.
- **Predictive visual states** provide an intermediate representation of what the environment is expected to look like as execution proceeds.
- **Object affordance filters** restrict interactions to actions supported by the objects involved.
- **Hardware-specific constraint profiles** encode the spatial, temporal, and mechanical limits of the target platform.

This creates distinct semantic and physical layers. The semantic layer decides what should be done, expressed in the task’s formal action language. The translation layer maps those decisions into environment-specific possibilities. The physical layer converts feasible possibilities into continuous motor commands.

Execution is checked dynamically rather than treated as a one-time translation. As the environment changes, the system can reject infeasible actions, update its predictive visual state, and revise the remaining plan. The formal decoder continues to ensure that any revised plan remains structurally valid.

## How the Components Interact

The three layers form a pipeline:

1. The prompt optimizer finds instructions that elicit accurate and robust task behavior.
2. The constrained decoder generates output that always follows the predefined formal language.
3. The grounding hierarchy translates the output into affordance-compatible and hardware-valid commands.
4. Execution feedback and task evaluation inform further prompt search.

This arrangement prevents any single layer from carrying an inappropriate burden. Prompt optimization handles soft semantic alignment; formal decoding handles hard structural correctness; hierarchical grounding handles physical feasibility.

The same distinction also explains how the components complement rather than duplicate each other. An exemplar may encourage the model to produce the right kind of answer, but only logit masking guarantees that no invalid field or action is generated. Likewise, a valid symbolic action such as “grasp” is not enough to command a real gripper; it must pass through affordance and hardware constraints before execution.

## Why the Methodology Works

The approach works by coordinating three forms of control.

**Search replaces heuristic prompt editing.** Discrete prompt components are explored, evaluated, and refined systematically. Bilevel refinement accounts for the interaction between system and user instructions, while pruning and mutation help the search move beyond locally plausible configurations.

**Formal state turns correctness into a decoding property.** At every step, the decoder knows which continuations are admissible. Invalid tokens are masked before they can be selected, so adherence to predefined structures does not depend on model cooperation or parameter updates.

**Hierarchy bridges reasoning and action.** Semantic plans, multimodal grounding, affordances, predictive visual state, and hardware limits are handled in separate but connected layers. This keeps high-level reasoning general while grounding its outputs in the physical realities of a particular environment.

Together, these mechanisms produce a coherent reliability stack: **optimize how the task is expressed, guarantee the validity of what is generated, and verify that it can be grounded in action**. The result is a generative model that is not only fluent and semantically aligned, but also formally compliant and physically responsible.