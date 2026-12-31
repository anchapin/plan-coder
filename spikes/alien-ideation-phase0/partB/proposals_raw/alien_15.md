<think>
We need craft ~2 pages markdown only based atoms. Need infer unified methodology. Need ensure no unsupported specifics. Maybe title. Problem task-agnostic low-data NLP plus efficient model design. Approach cast NLP as cloze, unified extraction, optimize architectures/sparsity. Step by step.

Need connect arbitrary tasks to cloze, including IE? Atom 2 says unified semantically grounded frameworks. We can say choose unified generation format perhaps cloze prompts for all tasks; information extraction as joint multi-task seq2seq. Need be cautious: all natural language tasks transformed into cloze. The methodology could use prompt template and target span/token sequence. Joint architecture supports IE sub-tasks. Search operates on architecture and sparsity.

Could call methodology "cloze-first unified adaptive extraction"? Don't invent method names constraint means no specific method names likely okay descriptive title. Avoid claims beyond info.

Explain:
1 task adapter converts task/input to context with blanks, target answer.
2 model produces completion; no task specific classifier.
3 for structured extraction, convert entities/relations into spans/templates? Is that inferred from atom 1/2. We can concretely say use same generation interface, represent fields as missing spans, jointly train subtasks; shared decoder / semantic space, structural dependencies. Do not invent exact encoding? Fine.
4 architecture search: supernet weight sharing, early training dynamics, zero-cost proxies; search architecture and sparsity. Candidate supernet, evaluate candidates cheaply, identify efficient structure. Need "automated neural network structural optimization." Maybe jointly train search and model. Interaction: optimized architecture supports prompt/generative model; sparsity handles resource constraints.
5 why works.

Need about two pages maybe 1200 words. Plain markdown. No citations. Ensure all atom details.
</think>
# Unified Cloze Modeling for Resource-Efficient, Joint Information Extraction

## The Problem

Modern language models are often pretrained with broad objectives but adapted to downstream tasks through rigid pipelines. A typical information-extraction system might first classify tokens as entities, then classify entity pairs as relations, and finally pass each decision to the next stage. This design has three related weaknesses.

First, task-specific classification heads require additional labeled examples and often fail to exploit the linguistic knowledge already learned during masked-language-model pretraining. This is especially problematic in few-shot or zero-shot settings.

Second, isolated extraction stages discard useful dependencies. An entity detector that does not know which relations are plausible may produce errors that are impossible for the relation classifier to recover from. Hard label spaces also restrict the model from expressing semantic similarity or uncertainty.

Third, finding an architecture that balances accuracy, computation, and memory is expensive. Exhaustive training of every candidate design is infeasible, particularly when the desired model must support both autoregressive generation and structured extraction.

A coherent solution is to combine three mechanisms:

1. Express downstream tasks as cloze completion.
2. Replace isolated extraction pipelines with joint, semantically grounded generation.
3. Use automated architecture and sparsity search to identify an efficient model for the resulting objective.

The result is a methodology in which task formulation, model architecture, and resource optimization are designed together rather than treated as separate concerns.

## The Approach

### 1. Convert Every Task into Cloze Completion

The first step is to reframe an input-output task as a masked-token prediction problem.

Given an input \(x\) and task instruction \(i\), construct a contextual prompt \(c\) containing one or more missing positions. The desired output is represented by the tokens that fill those positions. During inference, the model generates the completion instead of producing a label through a newly trained task-specific classification layer.

For example, a task that would ordinarily be expressed as a direct answer can be expressed as a context in which the answer is missing. The surrounding instruction and input provide the semantics, while the model predicts the completion using representations learned during masked-language-model pretraining.

This formulation has two practical consequences:

- It provides a common interface across heterogeneous natural language tasks.
- It exposes the model’s pretrained linguistic and semantic knowledge directly at inference time.

The prompt can vary by task, but the prediction mechanism remains the same. A model can therefore be adapted without building and training a separate classifier for every task. This is particularly valuable when labeled data is scarce, because the task definition carries much of the required information and the model only has to learn how to complete the requested pattern.

### 2. Model Extraction Jointly Rather Than as a Pipeline

For information extraction, the methodology moves away from independent entity and relation classifiers. Instead, it casts extraction subtasks as compatible missing-token or missing-span prediction problems and models them within a shared generative framework.

The input describes the relevant text and asks for the fields to be extracted. The output contains the missing entities, relation arguments, or relation labels in a common sequence. Because entity recognition and relation mapping are predicted within the same semantic context, each subtask can inform the others.

This design supports several forms of integration:

- **Joint multi-task modeling:** Entity and relation objectives are optimized together rather than in isolated models.
- **Shared semantic representations:** The encoder and decoder represent the document, entities, and relations in one contextual space.
- **Generative sequence-to-sequence prediction:** Outputs are generated as structured sequences rather than selected from independent, rigid label sets.

The distinction matters. In a pipeline, an early entity error becomes an input error for every later stage. In a joint model, the same model retains the broader document context and can coordinate extraction decisions across subtasks. Semantic overlaps are also preserved: representations learned while identifying one kind of information can improve predictions for another.

The cloze formulation provides a natural bridge between generic task adaptation and structured extraction. A single prompt-based generation interface can be used for tasks with direct textual answers and for extraction tasks whose answers consist of multiple related fields. The model does not need to treat information extraction as a fundamentally different kind of learning problem.

### 3. Search for the Model Structure

The unified task formulation does not imply a fixed architecture. Because generative and multi-task models can differ substantially in width, depth, attention design, and parameter distribution, the methodology treats model structure as another optimizable component.

Candidate architectures are first embedded in an over-parameterized, weight-sharing supernet. Instead of fully training every candidate, the search procedure evaluates them using inexpensive signals:

- **Early-stage training dynamics:** How quickly and stably does a candidate begin to learn?
- **Zero-cost proxies at initialization:** Which mathematical properties of the candidate can be measured before expensive training?
- **Surrogate performance:** Can promising candidates be compared through partial or low-cost training?

These signals allow the search to navigate a much larger design space than exhaustive evaluation would permit. The search retains candidates that show favorable learning behavior and discards those that appear unlikely to become task-optimal.

### 4. Add Targeted Sparsity

After identifying promising structures, the same optimization process can target unnecessary parameters. Sparsity is not treated as a separate post-processing step; it is part of the structural search.

The search can therefore explore both:

- Which architecture is most effective for the unified cloze and joint extraction objectives?
- Which components or parameter patterns can be removed with minimal loss of task performance?

This interaction is important. A large shared model may make joint learning easier, but it can also be unnecessarily expensive at inference time. Targeted sparsity removes capacity that does not contribute meaningfully, producing a more efficient model without returning to the isolated, hand-designed pipelines that the methodology is intended to replace.

## Why the Components Work Together

The three mechanisms reinforce one another.

Cloze conversion makes downstream behavior accessible through a pretrained language-model interface. Joint extraction turns that interface into a general framework for coordinated, structured prediction. Architecture and sparsity search then find the model form best suited to both generic completion and multi-task generation under a deployment budget.

The shared semantic model is especially important for information extraction. Rather than learning entity boundaries and relation mappings in disconnected spaces, it can represent them in the same context and optimize them together. This reduces pipeline-style error propagation and avoids forcing semantically related outputs into unrelated classification decisions.

The resource-aware search closes the loop. Joint modeling often benefits from greater sharing and capacity, while practical systems require lower latency, memory use, and training cost. By evaluating candidates cheaply and considering sparsity during structural optimization, the methodology can retain the benefits of a larger shared model without accepting its full computational burden.

Ultimately, this approach solves a broader problem than task-specific model adaptation. It provides a unified path from arbitrary natural language instructions to structured outputs, while simultaneously optimizing how that capability is represented and deployed. The central claim is that task formulation, extraction design, and model efficiency should be co-designed: cloze prompting unlocks pretrained knowledge, joint semantic generation coordinates related predictions, and automated structural optimization makes the resulting system practical under strict resource constraints.