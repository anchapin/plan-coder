<think>We need produce blog ~2 pages methodology only, no results/evals. Need perhaps title, headings, intuitive. Must not mention empirical results. Focus benchmark methodology: curation, expert-led model-assisted question construction, dataset organization/difficulty, evaluation protocol/scoring, visual access interventions perhaps methodology. Exclude results and empirical evaluations means discuss intervention design but not performance/results. Approximately 2 pages maybe 1200-1600 words. Need avoid experimental results and model rankings. Can explain benchmark methodology includes how evaluation works; no results. Make clear "methodology only". Let's draft around 1300 words.

Need technical accessible. Sections:
- What LED-BENCH measures
- Four-stage reasoning pipeline
- Curating complete sheets
- Expert-led model-assisted construction
- Difficulty labels
- Evaluation and scoring
- visual access interventions as diagnostic methodology
- Why methodology matters (without results).

Could mention counts? Those are dataset composition, methodology, acceptable. "107 sheets 377 questions" not results. Domains breakdown maybe not necessary. Since "experiments, results, empirical evaluations" exclude evaluation outcomes; setup okay. Maybe title.

Explain four stages based Figure: local evidence understanding, object association, relation reconstruction, integrated reasoning. This is diagnostic failure-stage framework. Need mention questions independently fresh context. Scoring strict binary with 3 judges, blind source/model. Unweighted domain avg and three runs. This is methodology.

Question construction details: expert defines practical need, target, evidence, relations, complete answer; LLM assists candidate drafting, answers, wording; human verifies all criteria.

Dataset curation purposive need-driven. Legibility, unambiguous grounding, multiple determinate questions, exclude issues.

Difficulty Medium vs Hard based evidence breadth not recognition/reasoning split.

Visual access methodologies: fixed overlapping crops, locate then reread, search then reread. No results.

Let's formulate in markdown.</think>

# LED-BENCH: Teaching Multimodal AI to Read Entire Engineering Drawings

Engineering drawings are not ordinary images. A single sheet may combine geometry, dimensions, tolerances, section views, annotation symbols, schedules, notes, and spatial relationships. Some information is tiny and precise; other information is distributed across distant parts of the sheet.

For example, a question about a shaft’s keyways might require identifying the correct component in one view, matching it to a sectional view, finding dimensions in another region, and combining those dimensions with tolerances before producing a complete answer.

This makes engineering-drawing understanding a multi-stage problem rather than simple optical character recognition. **LED-BENCH** is a benchmark designed to evaluate how multimodal large language models handle complete, large-format engineering drawings in this setting.

## What LED-BENCH Is Designed to Measure

LED-BENCH focuses on the full drawing sheet. It covers three engineering disciplines:

- **Mechanical engineering**, where information is organized through orthographic views, sections, details, and dense technical annotations.
- **Architecture**, where drawings represent spatial layouts, rooms, doors, windows, grids, and dimensions across wide spatial extents.
- **Transportation engineering**, where drawings organize alignments, infrastructure, stations, corridors, and network relationships.

The benchmark contains **107 complete drawing sheets and 377 questions**. Questions are grounded in practical drawing-reading or engineering-analysis needs rather than being generated only to test generic image recognition.

Its reasoning structure can be understood as four stages:

1. **Local evidence understanding:** Read the relevant dimensions, identifiers, symbols, specifications, and geometric cues.
2. **Object association:** Determine which component, space, annotation, or view those pieces of evidence belong to.
3. **Relation reconstruction:** Recover connections, cross-view correspondences, directions, adjacency, ordering, or other engineering relations.
4. **Integrated engineering reasoning:** Combine the evidence, perform calculations where necessary, apply constraints, and produce a complete answer.

A model may recognize a number correctly but still fail if it attaches that number to the wrong component. Likewise, it may identify the correct views but fail to connect them. LED-BENCH therefore treats perception and reasoning as parts of the same continuous process.

## Selecting Complete Drawing Sheets

The dataset is built using a **purposive, need-driven curation strategy** rather than simple web scraping. Candidate drawings come from educational and technical sources, including engineering textbooks, handbooks, public drawing repositories, and released design documents.

Each candidate is inspected by annotators with engineering backgrounds. A drawing is retained only when it satisfies several conditions:

- It is sufficiently legible for reliable human interpretation.
- The evidence needed to answer a question can be grounded unambiguously.
- It contains detailed engineering information or meaningful relationships.
- It supports multiple distinct and determinate questions.

The final criterion is important. LED-BENCH is not intended to provide one superficial question per image. Instead, each drawing should expose several realistic information needs, such as identifying an object, connecting views, tracing a specification, or completing a calculation.

Candidates that are incomplete, corrupted, severely blurred, duplicated, or too difficult to interpret reliably are excluded. The goal is not maximum image volume; it is to create a controlled set of drawings in which the intended reasoning path is defensible.

## Expert-Led, Model-Assisted Question Design

Question creation combines human engineering judgment with language-model assistance. The process is shown in the paper’s “expert-led, model-assisted” framework.

### 1. Experts define the information need

For each drawing, an annotator identifies a practical task and specifies:

- The target engineering object or engineering task
- The visible evidence required
- The relationships or reasoning involved
- The fields that must be included in a complete answer

This specification acts as a blueprint. It prevents a question from becoming “interesting” merely because a model generated a plausible-looking prompt for it.

### 2. Models draft candidate questions

Language models assist with:

- Proposing candidate questions
- Suggesting reference answers
- Identifying possible evidence dependencies
- Refining wording and presentation
- Expanding the question set while preserving the expert-defined intent

Models are therefore used as drafting and language-support tools. They do not determine the final ground truth.

### 3. Engineers verify everything against the drawing

Every candidate question and answer is checked against the source drawing. The review covers:

- Whether the question is actually answerable from visible evidence
- Whether the answer is correct and complete
- Whether the target object is unambiguous
- Whether all required evidence is present
- Whether the wording introduces unintended answer cues
- Whether the question is engineering-relevant rather than merely visual
- Whether it is meaningfully distinct from existing questions

Candidates that fail these checks are revised or removed. This human verification step is what turns model-assisted drafts into drawing-grounded benchmark items.

## Defining Medium and Hard Questions

LED-BENCH uses two relative difficulty levels. The distinction is based on the **scope and interdependence of evidence**, not on a simple split between perception and reasoning.

### Medium questions

Medium questions generally require a bounded set of evidence. Typical operations include:

- Combining several nearby annotations
- Resolving a local structural or assembly relationship
- Establishing a straightforward correspondence between regions or views
- Performing a one-step engineering calculation

A Medium question still requires reasoning, but its evidence dependencies remain relatively contained.

### Hard questions

Hard questions require broader or more interdependent evidence. They may involve:

- Associating information across several regions or multiple views
- Reconstructing spatial or topological relationships
- Tracing an ordered chain of dependencies
- Performing multi-step inference or calculation
- Applying several engineering constraints jointly

These labels are assigned with reference to the actual drawing and the evidence needed for an answer. They describe the complexity of the reasoning path, rather than whether the task can be solved through visual recognition alone.

## A Strict, Drawing-Grounded Evaluation Protocol

Each question is evaluated independently in a fresh model context. The model receives the complete drawing and the question, but it does not receive demonstrations, retrieved regions, external references, or the reference answer.

The answering prompt explicitly asks the model to:

- Use only evidence visible in the attached drawing
- Avoid filling gaps with external standards or assumptions
- Preserve identifiers, numbers, units, tolerances, directions, and object-value bindings
- Include every required answer field
- Return a structured response containing the answer, answerability status, and confidence

The answerability and confidence fields are recorded for analysis but do not influence correctness.

### Strict binary scoring

Correctness is evaluated as a binary decision rather than with partial credit. A response receives a score of **1** only if all indispensable engineering content is correct. This includes the required object associations, values, relations, units, tolerances, and other mandatory fields.

Semantically equivalent wording and exactly equivalent unit representations are accepted. The following receive a score of **0**:

- Missing required information
- Incorrect numbers or units
- Swapped object-value bindings
- Wrong relations, directions, or identifiers
- Contradictory engineering statements

This strictness reflects the nature of practical engineering communication. A response with the right idea but the wrong tolerance or the wrong component is not a usable engineering answer.

### Blinded judge panel

Each response is evaluated independently by three language-model judges. Judges receive:

- The question
- The full reference answer
- The list of mandatory answer components
- The candidate response

They do **not** see the source drawing or the identity of the evaluated model. This reduces the chance that judging is influenced by model reputation or by information outside the textual answer.

Three valid votes determine the score by majority. Two agreeing valid votes also determine the outcome. Unresolved judge decisions are excluded from the scoring denominator, while missing terminal model answers count as incorrect.

### Repeated runs and domain-balanced aggregation

Each model is evaluated in three independent runs using the same request template. Runs are not combined by selecting the best answer or conducting majority voting across responses. Instead, response-level scores are pooled within each engineering domain.

The headline metric is an **unweighted average of three domain accuracies**:

\[
A_{\text{avg}}=\frac{A_{\text{mech}}+A_{\text{arch}}+A_{\text{trans}}}{3}
\]

Giving each domain equal weight prevents the number of questions in a domain from determining the overall score. The same aggregation is used for the Medium and Hard subsets.

## Studying Visual Access as a Methodological Variable

Because complete engineering sheets contain both fine details and widely separated evidence, LED-BENCH also defines several visual-access procedures. These are intended as diagnostic alternatives to direct whole-sheet answering.

### Whole-sheet direct answering

The model receives the complete image and answers in a single request. This represents the standard setting: the model must perceive and reason over the entire sheet simultaneously.

### Fixed overlapping crops

The complete drawing is accompanied by four predefined, overlapping high-resolution crops in the same request. The crops provide additional visual access to potentially relevant regions without changing the underlying question or answer requirements.

### Locate then reread

The model first identifies up to two likely target regions. It then rereads crops from those locations and answers using the full drawing together with the refreshed observations.

The key idea is a two-pass process: first decide *where* to look, then devote more visual processing capacity to *what* is there.

### Search then reread

This procedure begins by searching for multiple relevant regions. The model selects up to two of them, rereads those areas, and integrates the resulting observations into its final answer.

Unlike simple localization, search-then-reread explicitly allows the model to identify several disconnected evidence sites before committing to detailed inspection.

## The Core Methodological Idea

LED-BENCH treats engineering-drawing understanding as a pipeline of visual grounding, association, relational reconstruction, and engineering integration. Its dataset construction enforces a strict rule: every question and answer must be demonstrably grounded in a complete, legible drawing.

Its evaluation design follows the same principle. Models are tested on realistic sheets, judged against verified reference answers, scored strictly, and assessed across independently defined reasoning demands. By also treating visual access as an explicit part of the procedure, the benchmark provides a framework for asking not only *whether a model can answer*, but *how it must navigate the drawing to answer correctly*.