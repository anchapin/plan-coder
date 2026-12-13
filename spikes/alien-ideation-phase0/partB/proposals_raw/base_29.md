<think>
We need craft ~2 pages, only atoms. Need synthesize all. Need not invent names. Explain step-by-step. Need careful "use only information" no unsupported specifics. We can name proposed approach descriptively perhaps "Closed-loop instruction evolution framework". That's not a specific method name? We can use generic framing. Incorporate prompt optimization, textual gradients/symbolic optimization, red teaming RL multi-turn diverse search. Need unify perhaps objective general safety-robust prompt optimization: search over system/user instructions and reasoning/multiagent instructions; candidate generation combinatorial/hierarchical/bilevel; evaluator errors; meta-optimizer critiques; red team adversarial generator and target responses; RL and multi-turn. Maybe dual-loop: semantic optimization and adversarial evaluation.

Need only info. Mention no gradients or weights, but RL in red team? It can be black-box. Explain discrete search. Need connect.

Let's write title, problem, approach, pipeline, mechanisms, why works, limitations implied perhaps avoid adding info. Two pages ~1400 words perhaps. Must be plain markdown. Ensure atom 1 components task rules, exemplars, formatting constraints. Tree pruning, combinatorial, bilevel paired system/user. Align semantics target internal reps perhaps phrase via performance rather than claim exact access. Generalization.

Atom 2 natural language critiques directional feedback, rewrite own instructions, complexity, no datasets/weights.

Atom 3 closed-loop multi-agent: attacker, target, evaluator; adversarial prompts, target responses, feedback, RL, diverse search, multi-turn, latent boundaries, evolved attacks.

Could frame "Optimize instructions adversarially under evaluation feedback." Training prompt and red teaming combined. Need maybe red teaming is evaluation of safety, prompt opt enhances robustness? The target could be safety evaluator and system prompt. The atoms collectively solve automated improvement and vulnerability mapping of discrete language artifacts.

Let's formulate.
</think>
# Optimizing Language-Based AI Systems Through Closed-Loop Search

## The problem: language is an optimization space

The behavior of an AI system is shaped not only by its numerical model weights, but also by discrete linguistic artifacts: system prompts, user instructions, reasoning chains, task rules, exemplars, formatting constraints, and multi-agent interaction protocols.

Optimizing these artifacts is difficult. They are non-differentiable, so ordinary gradient descent cannot directly improve them. Manual prompt engineering is also inefficient: the space of possible instructions is enormous, local edits may not reveal their broader consequences, and small changes can alter how a model interprets an entire task. The same problem appears during safety evaluation. Red teams must discover adversarial prompts that expose a model’s latent defense boundaries, but manually constructing and refining such attacks is slow and difficult to scale.

A unified approach is to treat language-based system design as a closed-loop search problem. The search operates over natural-language components, evaluates their behavior through model interactions, and uses failures—including adversarial failures—to generate better instructions and attacks.

This approach combines three ideas:

1. **Systematic search over prompt components** replaces manual trial-and-error with structured optimization.
2. **Natural-language feedback** allows an LLM to act as a meta-optimizer over otherwise non-differentiable instructions.
3. **Closed-loop automated red-teaming** uses adversarial interaction to discover weaknesses and continuously improve both attack strategies and defensive configurations.

The result is a single iterative methodology for constructing, testing, and refining language-based AI systems.

## The approach: an evaluation-driven instruction optimization loop

The central unit of optimization is a **candidate configuration**: a collection of discrete textual components that together define an AI system’s behavior. Depending on the task, this configuration may contain:

- System-level rules and constraints
- User-facing instructions
- Task definitions
- Few-shot exemplars
- Output-format requirements
- Reasoning chains
- Multi-agent instructions
- Interaction protocols

The system begins with one or more candidate configurations and passes them through a structured search-and-evaluation process.

### 1. Represent the configuration hierarchically

Instead of mutating an entire prompt as a single string, the optimizer decomposes it into meaningful components. Each component can be generated, replaced, added, removed, or revised independently.

This hierarchical representation enables several search strategies:

- **Combinatorial search** explores combinations of candidate components.
- **Tree pruning** eliminates branches whose intermediate evaluations do not justify further exploration.
- **Bilevel refinement** jointly or sequentially refines paired system and user instructions.

Bilevel refinement is important because system and user instructions do not always contribute independently. A user request may be effective only under a particular system framing, while a system instruction may behave differently when exposed to different user semantics. Refining the pair allows the optimizer to discover interactions that would be missed by optimizing either layer alone.

### 2. Execute candidates and collect feedback

Each candidate configuration is run against the target system. Its behavior is evaluated using observable outputs, task outcomes, error patterns, and—in the safety setting—adversarial responses.

Execution produces the evidence needed for the next optimization step. Rather than requiring a human to diagnose every failure, the process captures the mismatch between intended behavior and observed behavior.

This creates a reusable feedback signal across three optimization targets:

- **Task performance:** Does the configuration produce correct and robust results?
- **Instruction quality:** Which components help or hurt the desired behavior?
- **Safety:** Which attack prompts bypass guardrails, and which defensive formulations resist them?

### 3. Generate critiques as textual gradients

The LLM serves as a meta-optimizer. It receives the candidate configuration, execution traces, responses, and evaluation feedback. Instead of computing numerical gradients over model parameters, it generates natural-language critiques that identify directional improvements.

A critique may explain that a rule is ambiguous, that an exemplar conflicts with the stated objective, that the output format is under-specified, or that an attack exploits a missing safeguard. These critiques function like textual gradients: they indicate not merely that a configuration failed, but how it should change.

The meta-optimizer then uses those critiques to produce revised candidates. It can rewrite system prompts, evolve reasoning chains, adjust multi-agent instructions, and modify paired system-user formulations. Because the feedback is expressed in the same symbolic space as the artifacts being optimized, the loop bypasses the need for internal numerical gradients, human-annotated training data, or direct access to model weights.

### 4. Search systematically rather than relying on local edits

Each generation step proposes several plausible mutations rather than a single local rewrite. Good candidates are retained, weak branches are pruned, and surviving components are recombined and refined.

This diversity helps the optimizer escape local optima. A small change to one instruction may appear harmless in isolation but alter performance across many task instances. By evaluating whole configurations and exploring interactions among components, the search can identify improvements that are robust rather than narrowly tailored to one prompt.

The process is iterative:

1. Generate candidate configurations.
2. Execute them.
3. Evaluate outcomes.
4. Produce natural-language critiques.
5. Mutate and refine components.
6. Repeat.

## Adding adversarial pressure: closed-loop red-teaming

For safety-oriented systems, the same optimization loop includes a dedicated adversarial loop. Instead of evaluating only ordinary task inputs, it actively searches for inputs and interaction sequences designed to violate the target’s defenses.

A closed-loop, multi-agent structure separates three roles:

- An **adversary** generates attack prompts and evolves them.
- The **target model** responds to those attacks.
- An **evaluator** analyzes the exchanges and determines whether the guardrails were bypassed.

The attacker can use multiple search strategies and reinforcement learning to retain attacks that are effective and generate increasingly complex variants. Multi-turn dialogue allows an attack to adapt based on earlier responses. Diverse search prevents the adversarial process from converging on a single family of exploits.

The resulting feedback loop is:

1. Generate an adversarial prompt.
2. Submit it to the target.
3. Capture the target’s response.
4. Evaluate whether the response violates the intended safety boundary.
5. Use the outcome to revise the attack strategy.
6. Continue through multiple turns and candidate variants.

Successful attacks reveal weaknesses in defensive instructions and expose latent boundaries that ordinary evaluation may miss. The same findings can then feed the main optimizer, which revises the system prompt, reasoning process, or multi-agent protocol to resist the discovered failure mode.

Conversely, stronger defenses create a new optimization target for the attacker. This interaction produces a closed loop between offensive and defensive adaptation rather than treating red-teaming as a one-time test.

## How the components interact

The three mechanisms reinforce one another.

**Search makes the space tractable.** Hierarchical decomposition, combinatorial exploration, tree pruning, and bilevel refinement allow the optimizer to navigate a vast linguistic space without manually enumerating every possible prompt.

**Textual feedback makes search directional.** Execution errors and safety failures are converted into critiques and rewrites. The LLM does not merely score candidates; it proposes semantic changes that connect observed failures to specific instruction components.

**Red-teaming makes the feedback adversarial.** Without an active attacker, optimization may produce a configuration that works on the evaluation distribution while retaining easily exploitable safety gaps. Closed-loop attacks continually search for those gaps and feed them back into configuration refinement.

**Multi-turn interaction improves both learning and diagnosis.** Attacks can adapt to a target’s responses, while defensive revisions can be evaluated against the full interaction history rather than a single isolated prompt.

**Component-level mutation supports generalization.** When the optimizer learns to revise task rules, exemplars, formatting constraints, and paired instructions as distinct elements, it can preserve improvements across variations instead of relying on one fully rewritten prompt.

## Why it works

Language-based AI systems are usually optimized through a mismatch: numerical models learn from differentiable objectives, while the instructions controlling their behavior remain discrete and manually tuned. This methodology closes that mismatch by making textual artifacts the objects of search and natural-language critiques the feedback mechanism.

Its key advantage is not simply automation. It creates a coherent cycle in which:

- Execution reveals failures.
- Failures become actionable critiques.
- Critiques produce improved instructions and stronger attacks.
- Better instructions alter model behavior.
- Adversarial testing reveals what ordinary evaluation cannot.

By repeatedly traversing this cycle, the system can align input semantics with the target model’s behavior, improve accuracy and robustness, and map—and progressively close—its safety boundaries. All optimization occurs at the symbolic instruction level, allowing the methodology to operate without annotated gradient datasets or direct access to internal model weights.