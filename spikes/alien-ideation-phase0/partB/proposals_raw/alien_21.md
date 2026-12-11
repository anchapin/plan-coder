<think>
We need craft ~2 pages markdown, only atoms info. Need coherent methodology. Need ensure no invented specifics. Three atoms: attention masks structural priors, RoPE length generalization, RL relative calibration. Need unify perhaps "structurally constrained, length-robust, preference-optimized transformer" methodology for isolated contexts/unordered sets/pipelines, long sequence, sparse/noisy feedback. Explain step by step, interactions, implementation core. Avoid overclaiming. Mention training perhaps RL objective. Need only info from atoms; can infer connections but not invent names. Need distinguish attention mask and RoPE. Could frame unified system.

Need perhaps say problem: standard transformer assumes homogeneous sequence, absolute? Long context and sparse rewards. Approach:
1 define task graph/structure, construct visibility matrix per segment/item/pipeline; mask blocks cross contamination, permutation invariance perhaps use shared encoding? Atom says mask emulate item independence/permutation invariance, evaluate unordered sets. We shouldn't add positional sorting. Explain.
2 positional encoding RoPE with frequency scaling dynamic interpolation for longer sequences; high freq local preserve, low freq stretch/compress; angles within learned distribution.
3 feedback calibration: collect raw environmental feedback, dynamic baselines advantages, pairwise differences, normalization; optimize relative objective, stable gradients.
4 joint loop: masked forward pass with RoPE coords, outputs action/score, reward, normalize and update; perhaps RL updates model and maybe positional frequencies? "without full retraining" RoPE scaling. Don't claim jointly train all if unsupported? methodology could.
Need note mask doesn't encode ordering itself? It enforces allowed interactions. RoPE relative distance within allowed graph. Relative calibration.

Could include equations. Attention mask M_ij: -inf disallowed, 0 allowed; softmax. RoPE angle theta_m(d)=d/lambda? Base frequencies omega_m, scaled omega'_m=omega_m / s_m, then position pair relative angle (i-j)*omega'_m. Dynamic interpolation: low-frequency dimensions stretched; mathematically angles compressed into learned angular range. Need be careful scaling relation. Atom says stretching low-frequency dimensions to accommodate broader distances while preserving high-frequency local signals, extended coords mathematically compressed back learned angular distribution. We can state frequencies scaled selectively, no exact formula perhaps implementation enough.

RL: r_i raw, baseline b(context), A_i=r_i-b, pairwise diff r_i-r_j, normalize. Need not conflate. Context-aware comparative metrics. Could formulate loss over sampled actions; objective sum A * log pi? That's standard but based atom says relative signal calibration. Use generic. Mention avoid absolute reward maximization.

Need plain markdown. About 2 pages likely 1200 words. Ensure only info. No invented specifics names/datasets/numbers. "single forward pass" from atom. "text spatial biological modalities" can mention since atom explicitly says.

Let's compose with title, sections. Maybe methodology name invented? Constraint don't invent specific method names; title generic "A Unified..." okay. Explain unified contribution: structural routing + calibrated positional generalization + relative credit assignment.

Need not say all tasks necessarily RL? Methodology naturally incorporates all. Say for tasks with generated candidates and feedback.

Let's ensure no unsupported details like item representations pooled; atom says evaluate unordered sets. We can say mask makes item tokens independent, aggregate outputs at readouts—readout perhaps inference. Permutation invariance if identical treatment. Avoid claim guarantee if positions? Masking alone plus no ordering structure perhaps.

Detailed step sequence:
- Represent inputs as tokenized units and annotate group boundaries/topology.
- Build mask.
- assign positions and apply RoPE. For each allowed relation, relative rotation. Need length robust scaling.
- generate candidate/action outputs; obtain feedback.
- calibrate reward:
 dynamic baseline by context
 pairwise differences among candidates
 normalize distribution
- optimize using calibrated advantages.
Potential combine: mask applies during candidate scoring and policy generation; RoPE coordinates generated according to graph-aware linear order? For arbitrary topology, RoPE typically sequence positions, but atom says complex topological pipelines. We can phrase assign coordinates along permitted traversal/order, use relative distances where meaningful, while mask controls interactions. Do not invent graph RoPE. "For a structured sequence or traversal, retain linear positional coordinates" perhaps.

Length generalization: mask ensures boundaries regardless length; scaling avoids OOD angles. Relative calibration ensures optimization.

Potential issue "relative signal calibration" and "pairwise differences between generated samples" perhaps use pairwise preference. Explain three complementary forms, not all needed? Include.

End why works and limitations? Only info. State masking addresses information routing; RoPE coordinate distribution; calibration signal. Together solve structural contamination, long context, noisy optimization.

Let's draft polished.
</think>
# Structurally Routed, Length-Robust, Relatively Calibrated Learning

A standard Transformer often treats every token as if it belongs to one homogeneous sequence, every position as equally familiar, and every reward as equally informative. That assumption becomes problematic when the input contains isolated contexts, unordered collections, or explicit processing stages; when the sequence is longer than those seen during training; or when optimization depends on sparse and noisy feedback.

A unified approach addresses these issues by separating three concerns:

1. **Structural control** determines which tokens may interact.
2. **Positional generalization** keeps attention stable when sequence lengths increase.
3. **Relative feedback calibration** converts noisy environmental signals into more reliable learning targets.

The resulting system uses attention masks as programmable routing, RoPE as a length-adaptive coordinate system, and calibrated comparative advantages as the optimization signal.

## 1. Encode the task structure before learning

The first step is to identify the intended interaction graph among input tokens. This graph may include separate sequences, independent items, boundaries between processing stages, or other explicit topological relationships.

Rather than allowing the model to discover these constraints from data, construct a binary visibility matrix \(M\), where

\[
M_{ij} =
\begin{cases}
0 & \text{if token } i \text{ may attend to token } j,\\
-\infty & \text{otherwise}.
\end{cases}
\]

The mask is applied inside scaled dot-product attention before the softmax:

\[
\operatorname{Attention}(Q,K,V)
=
\operatorname{softmax}\left(\frac{QK^\top}{\sqrt{d}} + M\right)V.
\]

This turns the mask into a programmable routing mechanism. A token can receive information only from explicitly permitted predecessors, preventing leakage across unrelated contexts. Separate sequence segments can be evaluated independently in the same forward pass, while their representations remain isolated until a later, explicitly permitted aggregation or transition.

The same mechanism can encode different structural priors. Blocking interactions between items makes item processing independent, which is useful for unordered sets. If the representation of an item depends only on that item and not on its position among the other items, the resulting item-level computation is permutation invariant. A staged pipeline can be represented by allowing interactions within a stage and selectively permitting connections between designated stages.

The important point is that the model does not need to infer the task topology from the token stream alone. The topology is supplied as a constraint on the visibility matrix. Attention still learns the content transformations, but it cannot use disallowed information paths.

## 2. Make positional coordinates safe for longer contexts

Masking controls *who* can attend to whom, but it does not solve the problem of unfamiliar positions. A Transformer using rotary positional embeddings applies a position-dependent rotation to query and key vectors. For a pair of positions separated by distance \(d\), the relative interaction is represented through an angle such as

\[
d\theta_m,
\]

where each dimension \(m\) has a base frequency \(\theta_m\). High-frequency dimensions provide fine-grained local information, while low-frequency dimensions encode broader positional relationships.

The difficulty appears when inference sequences are longer than the training sequences. The required rotations can then fall outside the angular ranges observed during training. Even if the attention mask is correct, attention may become poorly calibrated simply because the positional coordinates are out of distribution.

The approach therefore scales the RoPE frequencies adaptively rather than replacing the architecture. Frequencies associated with broad, low-frequency positional variation are stretched or interpolated so that a longer span is mapped into the range of angles the model originally learned. Higher-frequency dimensions, which carry precise local relationships, are preserved or adjusted less aggressively. In effect, the extended positional coordinates are compressed back into the familiar angular distribution:

\[
\theta'_m = \frac{\theta_m}{s_m},
\]

with the scale \(s_m\) chosen according to the frequency band and the extension in sequence length. The exact scaling can be applied dynamically according to the current context length, so the same model can handle both ordinary and extended inputs.

This component complements the mask directly. The mask specifies the permitted dependency structure; RoPE specifies the relative geometry of positions along the permitted sequence or traversal. A long context can therefore remain structurally isolated while retaining meaningful local and global position information. Because the adjustment changes the positional frequencies rather than the network's fundamental architecture, length generalization does not require a complete architectural redesign or full retraining.

The same principle is modality-independent: the relevant notion is a set of relative positions and their frequency bands, not a particular token type. Thus the same positional strategy can support extended textual, spatial, or biological sequences.

## 3. Calibrate feedback relatively before optimizing

The final component addresses a different failure mode: optimization against sparse, noisy, or highly variable feedback. Absolute reward values can contain large sample-specific fluctuations. If the policy is optimized directly against those values, the gradient may reflect accidental properties of a particular environment interaction rather than the quality of the decision.

Instead, transform raw feedback into context-aware comparative signals.

For an action or generated sample \(a_i\) with reward \(r_i\), compare it against a dynamic baseline \(b(c)\) for the same context \(c\):

\[
A_i = r_i - b(c).
\]

The baseline can track the expected quality of the current policy in that context, so an action receives positive credit when it outperforms the current context-specific reference and negative credit when it underperforms. This removes the constant component of the reward and isolates the action's relative contribution.

When multiple candidates are generated, their rewards can also be compared pairwise:

\[
\Delta_{ij} = r_i - r_j.
\]

Such differences emphasize which candidate is preferable rather than treating every candidate's absolute score as an independent target. Finally, the resulting reward or advantage distribution can be normalized, reducing changes in scale and making the optimization signal less sensitive to outliers.

These operations can be combined: dynamic baselines provide context-conditioned advantages, pairwise comparisons provide finer distinctions among alternatives, and normalization stabilizes the resulting numerical range. The policy is then updated using the calibrated signal rather than the raw environmental score. The gradient reflects comparative performance within a relevant context, which improves credit assignment and makes it less likely that the model over-optimizes idiosyncratic noise or collapses onto a shortcut that happens to correlate with absolute reward.

## 4. A joint training and inference loop

The three mechanisms form a coherent pipeline:

1. **Construct the structural mask.** Identify sequence boundaries, independent items, unordered-set relations, and permitted pipeline transitions. Encode them in the token-to-token visibility matrix.
2. **Assign and adapt RoPE coordinates.** Use relative positional rotations for the positions in each permitted context. When the context exceeds the familiar length, selectively scale the lower-frequency components so that the required angles remain within the learned distribution.
3. **Run the masked Transformer.** Execute content processing and candidate generation under the same structural constraints. The mask prevents cross-contamination between unrelated regions, while the adapted positions preserve meaningful local and long-range relationships.
4. **Collect environmental feedback.** Obtain raw rewards for the generated actions, samples, or decisions.
5. **Calibrate the feedback.** Subtract a dynamic context-specific baseline, compare candidates pairwise where multiple candidates are available, and normalize the resulting signal.
6. **Optimize with the calibrated objective.** Use the relative advantages or differences to update the model, so that learning emphasizes genuinely better decisions within comparable situations.

During inference, the first three steps provide structurally valid, length-robust predictions. During training, the last three steps ensure that those predictions are refined using signal that is less dominated by reward noise and context-independent scale.

## Why the combination matters

Each component solves a distinct problem, but the combination is more powerful than applying them independently.

Attention masking supplies the **information-routing prior**: it prevents irrelevant or forbidden dependencies from contaminating a representation. RoPE scaling supplies the **coordinate-distribution correction**: it prevents extended contexts from producing positional angles the attention mechanism has never learned to interpret. Relative reward calibration supplies the **optimization correction**: it prevents noisy absolute feedback from being mistaken for genuine decision quality.

Together, they support a single research objective: learning and evaluating complex, extended, or feedback-driven representations without losing their structural guarantees or their numerical stability. The architecture remains recognizably Transformer-like, but its interaction graph, positional coordinates, and learning signal are all adapted to the structure of the problem.