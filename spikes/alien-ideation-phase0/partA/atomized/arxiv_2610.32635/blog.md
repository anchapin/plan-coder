<think>
We need produce blog ~2 pages methodology only, no experiments/results/empirical evaluations. Need not mention results. Need intuitive clear technical. Markdown headings. Need accurately explain System One, offline construction, pairwise ranking, inference speed score, training details maybe LoRA and backbone but methodology only implementation choices okay, though exclude eval. Approximately maybe 1200-1600 words. Need avoid result claims/numbers. Explain workflow.

We should note "one forward pass" perhaps backbone plus linear head. Structured vector. MLLM prompt includes candidate models. Last nonpadding token. Pairwise quality derived via evaluator. Semantic min and perceptual min, geometric mean. Gap filter delta. Loss. Speed normalization formula and beta. End to end sequence. Maybe implementation notes frozen backbone LoRA. Distinguish no candidate execution at inference except selected.

Need perhaps title. Let's draft about 1400 words. Ensure no experimental results. "Why routing" is methodology framing. No experiments. No empirical evaluations. Could mention offline candidate generation is training methodology. No benchmarks/results. Avoid "results show". Fine.

Need perhaps not overdo.
</think>
# EditJev: A Fast Router for Choosing the Right Image-Editing Model

Modern image-editing models are increasingly specialized. One may excel at precise object removal, another at changing text, and a third at preserving details during complex style transfers. They also differ widely in inference time: a lightweight editor may handle simple requests quickly, while a larger model may be necessary for difficult edits.

Deploying one fixed model therefore creates two problems:

1. It may use an expensive model when a faster one would suffice.
2. It may use the wrong specialist for a particular image and instruction.

**EditJev** addresses this with a *System One* router: a multimodal model that inspects the source image and editing request, predicts how suitable each candidate editor is, and selects one model to execute. Rather than generating a model name as free-form text, it produces a fixed-length vector of scores in a single forward pass.

This structured approach makes routing both fast and easy to integrate into a production editing pipeline.

## The Routing Problem

Suppose the candidate editor pool contains \(K\) models:

\[
M = (M_1, M_2, \ldots, M_K).
\]

For an incoming request consisting of a source image \(x\) and editing instruction \(c\), a routing policy chooses one candidate:

\[
\hat{i} = \pi(x,c).
\]

The selected model \(M_{\hat{i}}\) then generates the edited image.

Each candidate has two relevant properties:

- Its expected editing quality for this particular request.
- Its average end-to-end generation latency \(t_i\).

The key difficulty is that a candidate’s output quality cannot be known until that candidate has run. Running every model to find the best one would defeat the purpose of routing. EditJev must instead estimate, from the image and instruction alone, which model is most likely to produce a satisfactory edit.

This requires the router to reason jointly over:

- The visual content that must be preserved.
- The requested change.
- The relative strengths of the available editors.
- The latency cost of using each editor.

## A System One Router

The paper’s “System One” framing comes from the idea of separating **structured decision-making** from open-ended language generation.

A conventional multimodal LLM router might be prompted to respond with something like:

> The best model for this request is FLUX.2 Klein 9B.

That requires autoregressive decoding, output parsing, and safeguards against malformed or unexpected responses. EditJev instead treats routing as a fixed-dimensional prediction problem.

Given the image, instruction, and ordered list of candidate models, a multimodal backbone encodes the request into hidden states. The hidden state of the final non-padding token is used as a compact representation:

\[
h = F_\theta(R(x,c,M)).
\]

A lightweight preference head then maps that representation to one score for every candidate:

\[
\hat{u} = G_\phi(h)
= (\hat{u}_1,\hat{u}_2,\ldots,\hat{u}_K).
\]

The vector \(\hat{u}\) is the router’s final structured output. It can be passed directly to a selection rule without generating text or parsing a model name.

In the paper’s implementation, the backbone is a Qwen3-VL-4B-Instruct model. Its pretrained weights are frozen, while LoRA adapters and the linear preference head are trained.

## Building Training Preferences Offline

The router cannot learn which editors are suitable without observing their behavior. EditJev therefore constructs supervision through an offline data-generation process.

### 1. Generate outputs from every candidate

For each training request \((x,c)\), every candidate editor is executed:

\[
y_i = E_i(x,c).
\]

This produces one edited image per candidate model.

Running all candidates is acceptable during offline dataset construction because routing saves computation at deployment time, where only one selected model needs to run.

### 2. Evaluate each output

A multimodal evaluator judges each edited image along several dimensions:

- Whether the requested edit was performed.
- Whether content that should remain unchanged was preserved.
- Whether the result looks natural.
- Whether the image contains visible artifacts.

These dimensions are combined into two higher-level scores.

The **semantic-consistency score**, \(SC_i\), is the minimum of the editing-success and preservation scores. Taking the minimum makes this score conservative: a candidate cannot receive a high semantic score if it succeeds at the edit but damages important source content.

The **perceptual-quality score**, \(PQ_i\), is similarly the minimum of the naturalness and artifact-free scores.

The final aggregate quality for a candidate is the geometric mean:

\[
O_i = \sqrt{SC_i \cdot PQ_i}.
\]

The geometric mean prevents one very weak dimension from being hidden by a strong one.

### 3. Convert scores into reliable preference pairs

The evaluator produces numerical quality scores, but the router does not need to reproduce those exact values. It only needs to understand which candidates are preferable.

For each pair of candidates \((a,b)\), EditJev creates a preference pair only when the quality gap is sufficiently large:

\[
O_a > O_b + \delta.
\]

Here, \(\delta\) is a minimum score-gap threshold. Pairs with nearly equal scores are discarded because their ordering may reflect noise or uncertainty in the evaluator.

This produces a set such as:

\[
P(x,c)=\{(a,b)\mid O_a-O_b\geq\delta\},
\]

where each pair \((a,b)\) means that model \(M_a\) is preferred over model \(M_b\) for the current request.

## Learning Relative Rankings

The router is trained with a pairwise ranking loss. For every reliable preference pair, the loss encourages the preferred candidate to receive a higher score:

\[
\ell_{\text{rank}}(x,c)
=
\frac{1}{\max(1,|P(x,c)|)}
\sum_{(a,b)\in P(x,c)}
\operatorname{softplus}(\hat{u}_b-\hat{u}_a).
\]

The `softplus` function provides a smooth penalty. If the preferred model already has a higher predicted score, the penalty becomes small. If the ordering is wrong, the penalty grows.

The objective is averaged across requests in a minibatch:

\[
\mathcal{L}_{\text{rank}}
=
\frac{1}{|B|}
\sum_{(x,c)\in B}
\ell_{\text{rank}}(x,c).
\]

This formulation has two useful properties.

First, it preserves more supervision than a multiple-choice label. Rather than learning only the single best model, the router can learn several meaningful comparisons for the same request—for example, that model A beats model B, and model B beats model C.

Second, it avoids asking the router to predict calibrated absolute quality scores. The evaluator’s numbers do not necessarily form a stable, transferable scale across requests. Relative rankings are easier to learn and more directly aligned with the actual routing decision.

## Making the Selection Latency-Aware

Preference scores estimate editing suitability, but they do not account for computational cost. EditJev therefore adds a model-level speed score.

Let \(t_{\min}\) and \(t_{\max}\) be the minimum and maximum mean generation latencies in the candidate pool. Each model receives a normalized speed score:

\[
s_i = \frac{t_{\max}-t_i}{t_{\max}-t_{\min}}.
\]

The fastest model receives \(s_i=1\), the slowest receives \(s_i=0\), and other models fall between them.

The final selection maximizes a combined score:

\[
\hat{i}
=
\arg\max_{i\in[K]}
\left(\hat{u}_i+\beta s_i\right).
\]

The parameter \(\beta\) controls the trade-off:

- A smaller \(\beta\) places more emphasis on predicted editing quality.
- A larger \(\beta\) favors faster models.
- Intermediate values allow a slower model to win when its predicted quality advantage is meaningful.

Importantly, \(\beta\) changes the deployment policy without retraining the router. The same learned preference predictor can therefore support different latency budgets.

## End-to-End Workflow

The complete system has two stages.

### Offline preparation

1. Run every candidate editor on the training requests.
2. Evaluate the resulting images with a multimodal judge.
3. Combine the evaluations into aggregate quality scores.
4. Retain only preference pairs separated by a reliable gap.
5. Train the router using the pairwise ranking objective.

### Online inference

1. Read the source image and editing instruction.
2. Construct a fixed routing prompt containing the request and candidate list.
3. Run the multimodal backbone once.
4. Apply the linear preference head to obtain \(K\) quality-preference scores.
5. Combine those scores with the candidates’ normalized speed scores.
6. Execute only the selected editing model.

The router itself never generates an edited image and does not run the candidate editors during selection. It produces a compact score vector, after which the actual editor performs the work.

## Why the Structured Design Matters

EditJev’s central idea is that routing does not need to be treated as another form of conversational reasoning. The system knows the candidate set in advance, so it can learn the decision boundary directly.

That design provides three practical advantages:

- **Low routing overhead:** the expensive multimodal computation happens once, followed by a lightweight scoring head.
- **Reliable integration:** downstream code consumes numeric scores rather than parsing model names from generated text.
- **Flexible cost control:** operators can adjust the quality-latency balance at inference time through \(\beta\).

Overall, EditJev turns image-model selection into a supervised ranking problem. It learns from offline comparisons among candidate outputs, predicts request-specific preferences from both visual and textual inputs, and combines those predictions with latency information before sending the request to a single editor.