<think>
We need craft blog ~2 pages, methodology only, exclude experiments/results empirical eval. Need markdown. Need be careful not mention results. Summarize benchmark construction, checklist eval, dimensions aggregation maybe methodology, diagnosis construction feedback. Accessible technical. Approximately 2 pages perhaps 1200-1500 words. No experiments/results. Paper title perhaps "From Scores to Training Signals..." Mention 2740 instances etc methodology metadata not results. Avoid empirical evaluations language, model comparisons. Could discuss method only. Need maybe equations. Ensure no results claims. The intro can state problem. Exclude experimental setup and outcomes. Discuss evaluation and evolutionary harness.

Need not include citations perhaps. Let's compose 1300-1600 words.
</think>
# From Image-Editing Scores to Targeted Training: A Methodology for Closing the Feedback Loop

Evaluating an image-editing model is more difficult than it first appears.

A request such as *“Replace the background with a snowy landscape, but keep the product’s packaging text and metallic finish unchanged”* contains several requirements. A model might change the background perfectly while leaving the text in the wrong place, alter the product’s color, or introduce reflections that were not requested. A single overall score can acknowledge the successful background replacement while hiding these local failures.

The central methodological idea behind **WeGenEditBench** and **WeGenEvoStudio** is to make evaluation more diagnostic—and then use that diagnosis to decide what training data the model needs next.

The overall workflow is:

```text
Evaluation records
      ↓
Requirement-level diagnosis
      ↓
Model-specific data prescription
      ↓
Retrieval-grounded task construction
      ↓
Supervised model adaptation
      ↓
Re-evaluation and updated priorities
```

Let’s walk through each part.

## 1. Build benchmarks around compound editing requests

Most image-editing benchmarks focus on relatively short instructions that ask for one or two operations. Real-world requests are often denser. They may combine multiple transformations, preservation constraints, layout instructions, typography requirements, and references to multiple source images.

WeGenEditBench is organized around three settings:

- **Single-image editing:** Modify one source image while preserving unspecified content.
- **Text-intensive editing:** Edit both textual content and the visual layout surrounding it.
- **Multi-reference editing:** Transfer or preserve attributes across two to four input images, with each image assigned a specific role.

The benchmark contains 2,740 instances spanning 148 task types. Its taxonomy was derived from more than 16,000 real-world requests and examples collected from public web sources, model documentation, and open-source projects.

### Source-grounded instruction synthesis

The benchmark does not simply combine random editing operations. Instructions are constructed around visible subjects in their source images so that each requested change is visually actionable.

For example, a generated instruction can specify:

- which visible object should change;
- what property should change;
- where the change should occur;
- which attributes must remain untouched;
- which reference image supplies a required style, identity, or scene.

Automated construction is followed by human calibration to remove unsupported or contradictory combinations. This creates a useful distinction between **instruction complexity** and **instruction impossibility**: adding more operations is useful only when those operations can be performed coherently on the selected source image.

## 2. Decompose each request into atomic requirements

The main evaluation unit is not a broad dimension such as “instruction following.” Instead, each instance receives a **sample-specific checklist** containing independently verifiable requirements.

A checklist item identifies a target, the relevant attribute or location, and the expected state. A composite request may therefore become a set resembling:

```text
- The product logo is fully visible.
- The logo text remains unchanged.
- The product color is unchanged.
- The background has been replaced with a snowy landscape.
- No extra objects appear in the foreground.
- The product remains consistent in scale and perspective.
```

The checklist is generated before model evaluation, fixed within an evaluation version, and shared across every model being compared. This is important: all models are judged against the same interpretation of the request rather than receiving independently generated criteria.

Checklists are tailored to the editing setting. Text-intensive tasks separate **text-side** requirements from **image-side** requirements. Multi-reference tasks explicitly bind attributes to designated source images, making it possible to identify when an identity or style has been attached to the wrong input.

## 3. Evaluate evidence before assigning aggregate scores

A fixed vision-language model judge receives the instruction, source image or images, edited output, and checklist. It must first inspect the visual evidence and record:

1. a rationale for each checklist item;
2. an item-level deduction on a scale from 0 to 5.

Only after this requirement-level verification does the judge assign broader dimensional scores.

The method evaluates four dimensions where applicable:

- **Edit Goal (EG):** Whether the requested transformations were performed.
- **Preservation (PR):** Whether content that should remain unchanged was preserved.
- **Visual Quality (VQ):** Whether the result is visually coherent and artifact-free.
- **Domain-specific Capability (DS):** Whether specialized rules for the task family were followed.

This ordering—evidence first, score second—is designed to reduce **salience bias**. A striking transformation can dominate a holistic judgment even when a small but important requirement was ignored. Item-level deductions make that omission visible.

For example, an output might change both boots to silver while leaving a ceramic ornament untouched. If the request only concerned the boots, preservation and visual quality could still be strong. The checklist, however, reveals the omitted target directly.

### Subset-specific aggregation

The method does not use one universal formula for every task. Single-image editing combines edit goal, preservation, and visual quality, while subtracting the mean domain-specific penalty across applicable task types:

\[
S_{\text{single}}
=
\operatorname{clip}_{[0,5]}
\left(
0.6S_{EG}
+0.2S_{PR}
+0.2S_{VQ}
-\frac{1}{|T|}\sum_{t\in T}\frac{5-S_{DS,t}}{4}
\right).
\]

Here, \(T\) is the set of applicable task types.

Text-intensive editing evaluates the text and image sides separately. When both sides contain requirements, they are combined as:

\[
S_{\text{text-edit}}
=
0.75S_{\text{text}}
+0.25S_{\text{image}}.
\]

If there are no image-side requirements, the text score is used directly.

Multi-reference editing combines goal fulfillment, reference-attribute preservation, and visual quality:

\[
S_{\text{multi}}
=
0.4S_{EG}
+0.4S_{PR}
+0.2S_{VQ}.
\]

The item-level evidence remains available even after aggregation. That distinction—retaining a compact score while preserving the reasons behind it—is what makes the evaluation actionable.

## 4. Turn failures into model-specific data prescriptions

A category average tells us that a model is weak in, say, background replacement. It does not tell us what kind of background-replacement supervision is needed.

WeGenEvoStudio addresses this with two coordinated agents.

### The Diagnosis Agent

The Diagnosis Agent combines:

- category-level scores;
- item-level rationales and deductions;
- visual comparison of representative failures and successes.

When an anchor model has been evaluated under the same protocol, the system compares the target model against it:

\[
\Delta_{\text{rel},c}
=
\bar S_c(\theta_{\text{anchor}})
-
\bar S_c(\theta_t).
\]

This relative deficit is useful because an absolute score alone may reflect the difficulty of a category rather than the target model’s unique weakness. The initial selection gives approximately 60% of the available slots to categories with the largest relative deficits and 40% to categories with the lowest absolute scores. Duplicate categories are removed, and reciprocal-rank ordering fills any unused slots. At least one category selected by absolute weakness is retained.

The agent then performs cross-case visual review to identify recurring patterns, such as:

- requested operations being omitted;
- changes being applied to the wrong object;
- preservation boundaries being ignored;
- reference attributes being bound to the wrong source image;
- domain rules being violated even when the result looks plausible.

This produces a **capability profile** \(\Phi_t\) and a structured **data prescription** \(T_t\). Each prescription entry contains:

- an internal taxonomy label;
- the category score;
- an edit requirement;
- a preservation requirement;
- a quota specifying how many training examples to construct.

For example, recurring background-replacement failures might yield a prescription for source images with clearly visible products, explicit rules for preserving product shape and material, and a fixed allocation of the training budget.

### Preventing benchmark leakage

Failure cases remain in the diagnostic report so that conclusions can be traced back to visual evidence. They are not passed directly into the data-construction stage.

Instead, the downstream agent receives only:

- task labels;
- quotas;
- abstract category notes;
- generalized editing and preservation requirements.

This separation allows the diagnosis to be informed by benchmark examples without training directly on the benchmark’s original scenes.

## 5. Construct targeted experiences with retrieval grounding

The Construction Agent receives the prescription and allocates its quota across categories.

### Editing branch

For image-editing tasks, the agent retrieves unedited source images from a library or through web search. Queries are derived from the target category and its abstract notes.

Retrieved images undergo checks for:

- valid format;
- acceptable resolution;
- exact duplicates;
- perceptual duplicates.

A source image is then paired with a generated editing instruction. The instruction explicitly identifies visible edit targets, intended transformations, and preservation conditions. Sources incompatible with the requested operation are rejected.

A VLM performs a feasibility review and rewrites the instruction into a natural user request. This separates semantic validity from stylistic realism: an instruction must be both visually possible and phrased the way a person might actually ask for the edit.

### Text-to-image branch

For text-to-image generation, the system retrieves web text to expand long-tail concepts. This reduces dependence on entities already familiar to the language model and broadens the conceptual coverage of generated tasks.

## 6. Create paired supervision and adapt the model

For each approved source and instruction, a high-capability generation backend produces candidate target images.

The candidates pass two types of filters:

- **Visual-quality filtering:** rejects structural artifacts and incoherent rendering.
- **Task-alignment filtering:** rejects targets that do not fully implement the requested transformation.

The surviving examples form a supervised training set \(D_t\), and the target model is updated:

\[
\theta_{t+1}
=
\operatorname{Train}(\theta_t,D_t;\lambda_t).
\]

In the reported implementation, adaptation uses LoRA adapters, although the framework itself is written in terms of a generic supervised update.

The important division of responsibility is:

- the teacher-generation pipeline supplies rendering quality;
- the diagnostic prescription determines **what capabilities to train**;
- retrieval grounding determines **which new contexts to use**.

Thus, the system is not merely generating a large pile of synthetic examples. It allocates a limited training budget toward requirements associated with the model’s current weaknesses.

## 7. Close the loop by re-evaluating

The updated model is evaluated again through the same interface. The resulting records replace the previous capability profile and can produce a new set of prescriptions.

Conceptually, each cycle is:

\[
\theta_t
\rightarrow E_t
\rightarrow (\Phi_t,T_t)
\rightarrow X_t
\rightarrow D_t
\rightarrow \theta_{t+1}
\rightarrow E_{t+1}.
\]

This makes the framework compatible with recursive self-improvement: each round of experience acquisition is conditioned on the model’s latest diagnostic profile rather than a fixed dataset.

The harness also supports different levels of external feedback. Pluggable adapters can translate coarse category scores, native judge rationales, or fine-grained checklists into a shared internal taxonomy. Tool access is controlled through isolated contexts and restricted allowlists, while fingerprints connect evaluation records, prescriptions, and checkpoint lineage.

## The key methodological takeaway

The paper’s central contribution is not a new image-generation architecture. It is a more complete pipeline for connecting **evaluation evidence to model improvement**.

The important design choices are:

1. Evaluate compound requests against sample-specific atomic checklists.
2. Require visual rationales and item-level deductions before aggregate scoring.
3. Preserve evidence rather than reducing every failure to a single number.
4. Diagnose recurring failure conditions across cases.
5. Express those diagnoses as structured data prescriptions.
6. Ground new training examples in fresh retrieved contexts.
7. Re-evaluate after adaptation to refresh the next learning priorities.

In short, the methodology turns image-editing evaluation from a leaderboard exercise into a feedback mechanism: each failed requirement can become a traceable instruction for what the model should learn next.