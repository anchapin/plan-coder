<think>
We need craft ~2 pages markdown, only info atoms. Need unify methodology. Need infer coherent contribution. Need be careful not invent unsupported specifics, but synthesize. Maybe title "Unified Controllable Multimodal Prompt Optimization via Continuous Relaxation and Semantic Alignment". Problem: optimize prompts and generation for multimodal retrieval, discrete instructions. Architecture: shared semantic space, prompt optimizer, continuous relaxation for sequence generation, discrete projection, hierarchical search, bilevel refinement, mutation. Need connect.

Could frame closed loop:
1 encode query/task multimodal into shared embedding.
2 search over prompt components, perhaps evaluate generated prompts.
3 continuous relaxation of discrete prompt/sequence optimization? Atom 1 generic discrete sequence generation, including tokens. Atom2 prompt optimization discrete. Need integrate perhaps outer discrete search and inner continuous optimization. Bilevel: outer prompt structure search, inner soft sequence optimization; evaluate target LM, robust generalizability.
4 multimodal retrieval retrieval feedback: candidates scores shared space, compositional query.

Need only atoms, but "bilevel refinement of paired system and user instructions" must mention. "dynamic translating visual features into rich textual descriptions" etc.

Potential ambiguity: continuous relaxation for prompt optimization and multimodal retrieval. State formulation as nested optimization: outer hierarchical combinatorial search over prompt components and paired instructions; inner continuous relaxation of prompt/response/output tokens; gradients through soft logits and embeddings; projection. Multimodal retrieval provides objective and feedback.

Need avoid claim details not in atom (e.g. gradient through retrieval yes reasonable). "complex constraints, sequential dependencies, targeted objective". Explain.

Could include algorithm pseudo steps in prose, not code. About 1500 words? Two pages maybe 1200-1500. We have desired 5. Let's draft clear.

Need distinguish prompt mutation evaluation discrete, continuous proxies. A unified methodology called perhaps "semantic-grounded relaxed prompt search" but method names invented? Constraint says don't invent specific method names—probably title conceptual okay, but perhaps avoid branded name. Say "a unified optimization loop".

Let's formulate objective generic: maximize task utility/retrieval relevance, robustness. No invented metrics. The system and user instructions paired, exemplars and formatting.

Mechanisms:
- semantic alignment layer: dual encoders shared space; visual-to-text bridge; alternatively instruction-following retrieval. Since methodology should incorporate mechanisms, perhaps say flexible alignment front end can operate via either of these. It outputs similarity scores.
- Prompt search layer: outer hierarchical tree pruning combinatorial, mutation system/user, rules/exemplars/formats.
- Continuous relaxation layer: treat candidate prompt and generated sequence variables continuous distributions. Forward use soft tokens/dense embeddings; backward gradients objective; projection via STE/Voronoi/gradient coordinate substitution. Constraints can be embedded objective. Does this inner optimization replace outer? Outer preserves semantic validity and combinatorial moves; inner handles local continuous refinements and sequence-wide update. Bilevel refinement paired instructions.
- Closed loop: query and media; retrieval feedback scores candidates; objective; optimize. Candidate ranking based on semantic relevance + target LM performance perhaps.
Need no invented mechanisms. "robust generalizability" from atom.

Need perhaps explain why not just one. Outer handles combinatorial prompt landscape, relaxation gradient efficiency, shared space bridges modalities.

Use only info above. "fine-tuning" no. No specific datasets/numbers.

Let's ensure all atom pieces present:
1 continuous probability distributions, soft logits/dense embeddings, gradient descent, projection straight-through, Voronoi, gradient-guided coordinate substitution, constraints sequential dependencies objective.
2 combinatorial, hierarchical pruning, bilevel paired sys/user, generate evaluate mutate, components rules exemplars formatting, bypass local optima, align semantics internal reps, robust gen.
3 dual encoders shared space, visual features to textual descriptions single modality matching, reframing search generative instruction following, similarity intent/localized visual patterns, compositional queries.

Potential problem: prompt optimization for multimodal retrieval—likely paper maybe "MMSearch?" Yet only atoms, okay.

Could include concrete implementation recipe with arrays? Plain technical, but only information. Maybe equation objective:
max_\theta score(q, media; pθ) and Lprompt. Continuous z, argmax/projection. Equation uses no invented details. Define \Pi. Bilevel:
outer θ discrete prompt components, inner z continuous; evaluate. But how exact objective? Use shared embedding score plus LM performance. The atoms say prompt optimizer maximize accuracy and retrieval. We can state "task-dependent score" abstractly.

Maybe output structure:
# From Discrete Prompt Search to Relaxed Multimodal Optimization
## Problem
## Approach: closed loop
1 semantic index
2 outer search
3 relaxed inner
4 projection and feedback
Then interaction, why works, limitations perhaps.

"Two pages similar original blogs" likely 1200 words. Ensure no unsupported claims like guarantees.

Let's write around 1400 words.
</think>
# From Discrete Prompt Search to Continuous Multimodal Optimization

## The problem

Modern language-model systems often require three capabilities at once:

1. **Retrieval across modalities.** A user may express an intent in language and retrieve an image, while another query may require combining language with localized visual patterns.
2. **Prompt optimization.** Manually rewriting system instructions, user prompts, exemplars, and output constraints is unreliable. The space of possible prompts is combinatorial, and local edits can lead to poor global solutions.
3. **Optimization over generated sequences.** Prompts and outputs contain discrete tokens, making direct gradient optimization difficult even when the objective—such as retrieval relevance or task accuracy—is differentiable with respect to intermediate representations.

Treating these as separate problems leaves the pipeline fragmented. Prompt search evaluates candidate instructions only after generation and retrieval, while multimodal retrieval operates independently of the instructions that determine how intent is represented.

A unified approach is to build a **closed-loop system in which multimodal relevance supplies the objective, prompt search explores the discrete instruction space, and continuous relaxation provides efficient gradient-based refinement within each candidate.**

## The approach

The methodology has three connected layers:

- a **shared semantic representation** for aligning language, images, and task instructions;
- an **outer discrete search process** for finding effective combinations of system and user instructions;
- an **inner continuous relaxation process** for efficiently optimizing token-level decisions under those instructions.

Each layer handles a different part of the difficulty. The semantic layer makes cross-modal relevance measurable. The discrete search layer changes the structure and wording of the prompt. The relaxed optimizer adjusts fine-grained sequence variables without being trapped by the inability to differentiate through token decisions.

### 1. Establish a shared semantic ground

The first step is to place language intent and visual content in a common representational framework.

One implementation maps the outputs of a language encoder and a visual encoder into a shared high-dimensional embedding space. A query is then compared with an image through their similarity scores. This allows abstract linguistic intent to be matched against localized visual patterns rather than requiring an explicit conversion between modalities.

An alternative alignment mechanism translates visual features into rich textual descriptions. Retrieval can then use single-modality matching: the query and the generated description occupy the same semantic space. The search process may also be reframed as a generative instruction-following task, where the model must produce or select content that satisfies a compositional request.

These mechanisms are complementary rather than requiring different task pipelines. Shared dual-encoder embeddings provide direct similarity computation, textual visual descriptions provide a language-mediated bridge, and instruction following supports queries whose meaning must be composed or executed rather than merely matched.

Crucially, this semantic score becomes part of the optimization objective. The system is no longer optimizing prompt text in isolation; it is optimizing instructions according to how well they connect language semantics to the relevant visual evidence.

### 2. Search the prompt as a structured discrete program

At the outer level, the prompt is decomposed into meaningful components:

- system instructions;
- user instructions;
- task rules;
- exemplars;
- formatting constraints.

The optimizer systematically **generates, evaluates, and mutates** these components. Candidate changes can revise wording, add or remove rules, alter examples, or modify formatting requirements. Because a prompt is treated as a structured collection rather than one indivisible string, the search can explore both global instruction structure and local phrasing.

The search uses **combinatorial exploration** to move beyond a single greedy edit, while **hierarchical tree pruning** discards unpromising branches before they require full evaluation. This is important because the linguistic search space is vast: testing every possible combination is infeasible, and accepting every small improvement makes it easy to become trapped in a local optimum.

The system and user instructions are refined in a **bilevel manner**. The system-level prompt establishes the behavior and constraints that should govern the interaction; the user-level prompt specifies the immediate query and its task-specific meaning. Refining the pair jointly allows the optimizer to resolve interactions such as whether a system rule should be made explicit, whether the user instruction should remain terse, and whether formatting changes the interpretation of the requested evidence.

For multimodal retrieval, each candidate prompt is evaluated through the shared semantic layer. Its generated or selected result is scored according to its correspondence with the user’s intent and the visual content. That score then drives further mutation and pruning. Prompt optimization therefore receives direct feedback from cross-modal relevance instead of relying only on manual judgment or surface-level fluency.

### 3. Relax discrete decisions into differentiable variables

Combinatorial prompt search is powerful at the component level, but token-level decisions remain awkward: a word is either present or absent, and a generated sequence consists of discrete choices. The inner optimization layer addresses this by replacing discrete variables with continuous proxies.

During the forward pass, each discrete position may be represented as:

- a probability distribution over vocabulary tokens;
- a soft logit vector;
- a dense embedding combining the possible token choices.

A target objective can then be optimized by gradient descent through this continuous representation. Constraints, sequential dependencies, and task-specific rewards can all contribute to the same differentiable signal. Instead of evaluating isolated token substitutions, the optimizer can update many positions across the entire prompt or output sequence simultaneously.

After each update, the continuous variables are projected back into discrete space. Several projection mechanisms are possible:

- a **straight-through estimator** can pass gradients through the discrete decision while using a hard token in the forward computation;
- **Voronoi partitioning** can select the valid discrete region associated with the current continuous representation;
- **gradient-guided coordinate substitution** can directly replace coordinates using gradient information.

This relaxation is not meant to eliminate discrete search. Rather, it gives the optimizer a local, gradient-based refinement mechanism inside the broader combinatorial exploration process.

## How the layers interact

A complete optimization cycle proceeds as follows:

1. **Encode the request and media.** Language intent and visual content are mapped into a common semantic framework.
2. **Propose a prompt configuration.** The outer search selects or mutates system instructions, user instructions, rules, exemplars, and formatting constraints.
3. **Relax the relevant discrete sequences.** Token variables and other discrete choices are represented as distributions, soft logits, or embeddings.
4. **Optimize against the task objective.** Gradients use feedback from the semantic similarity between the request and retrieved content, together with the target language model’s task performance.
5. **Project and evaluate.** Continuous updates are converted back to discrete tokens. The resulting candidate is evaluated as a complete prompt and retained, revised, or pruned.
6. **Expand the search selectively.** Promising branches are refined further, while unpromising ones are removed through hierarchical pruning.

The result is a nested search space. The outer level controls the semantic structure of the prompt; the inner level controls token-level and sequential details. Multimodal retrieval connects both levels to the actual task.

This division also avoids two opposite failure modes. Pure discrete search can be expensive and may settle for locally plausible prompts. Pure continuous optimization may produce high-scoring continuous proxies that decode into invalid or semantically weak instructions. Combining them preserves discrete validity while retaining gradient efficiency.

## Why the unified design works

The methodology succeeds by aligning three forms of optimization with the structure of the problem.

**Semantic alignment solves the modality gap.** Shared embeddings, visual-to-text translation, and instruction following make it possible to compare intent with visual evidence. This turns multimodal retrieval from a heuristic lookup into an objective that can guide prompt design.

**Structured search solves the combinatorial prompt landscape.** Treating system instructions, user instructions, exemplars, and constraints as separate components enables systematic generation, evaluation, mutation, and hierarchical pruning. Joint bilevel refinement recognizes that the two instruction roles influence one another.

**Continuous relaxation solves gradient-based sequence optimization.** Soft logits and embeddings expose the discrete sequence to gradient descent, allowing constraints and sequential dependencies to influence many decisions at once. Projection mechanisms return the result to a usable discrete form.

Together, they support a practical workflow: prompts are not merely rewritten by hand, and multimodal results are not merely ranked after prompt generation has already been fixed. Instead, semantic relevance, discrete instruction search, and differentiable sequence refinement form one feedback loop.

The central contribution is therefore a unified optimization principle: **represent multimodal intent in a shared semantic space, search over structured prompts according to task-level feedback, and use continuous relaxation to refine discrete sequence decisions efficiently.**