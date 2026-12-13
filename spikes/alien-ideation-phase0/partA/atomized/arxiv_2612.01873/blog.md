<think>
We need craft ~2 pages methodology only, no experiments/results/empirical evaluations. Need blog accessible. Need ensure not include validation results, leaderboard results, findings empirical. Describe framework, task books, unified vector, grading pipeline, dimensions, scoring. Mention human validation methodology perhaps but not results? Requirement excludes empirical evaluations, so can describe validation design without stats/outcomes perhaps omit. Approximately 2 pages maybe 1200-1600 words. Need markdown. Title. Explain intuition. No results. Include "what it measures" and limitations methodology. Avoid claims like performance. Let's compose ~1300 words.
</think>
# HouseBench: How Do You Evaluate a Floor Plan You Can’t Live In?

Generating a floor plan is easy in one sense: a model can draw rooms, walls, doors, and windows that look plausible at a glance.

But a floor plan does not need to resemble a particular reference to be **usable**. It may place every room correctly and still leave the bedroom inaccessible, give the bathroom a door that opens into the kitchen, or create a narrow recess that is technically “a room” but impossible to use.

HouseBench addresses this mismatch. It treats floor-plan evaluation less like image similarity and more like grading an exam: every plan is checked against explicit requirements, and every deduction should have a reason.

Its methodology has three main parts:

1. **PlanExam** supplies diverse, structured design tasks.
2. A unified representation makes outputs from different models comparable.
3. **PlanGrader** combines deterministic geometry checks with multimodal LLM review.

## PlanExam: Turning Real Buildings into Exam Questions

The benchmark begins with residential designs extracted unit by unit from printed collections of award-winning housing projects. These projects are not publicly available online, which reduces the possibility that a model has already encountered the same layouts during training.

The source drawings are converted into **metric vector annotations**, containing:

- Room polygons
- Walls
- Doors
- Windows
- Open partitions
- Room labels and areas

Each annotated dwelling becomes two linked artifacts:

- A **hidden reference plan**, retained as ground truth for evaluation
- A public **task book**, containing the conditions a generator is allowed to use

Keeping the two separate is important. Models never receive the reference geometry, and the task book exposes only design requirements rather than a single “correct” answer.

### What a task book contains

A task book records the information needed to generate a layout:

- Building outline
- Entrance location
- Required room types and counts
- Target room areas
- Approximate positions
- Required adjacencies

Positions are represented on a normalized **15×15 grid** over the outline’s bounding box. This gives models a compact, implementation-independent description. A system that expects point coordinates, a coarse grid, or a structured graph can convert the same task into its preferred input format.

The design is especially useful because many valid layouts can satisfy the same requirements. The benchmark therefore does not demand that a generator reproduce one reference arrangement. It asks whether the generated plan satisfies the supplied constraints and remains rational as a dwelling.

The 300 evaluation tasks are selected from 453 manually verified annotations, favoring diversity in topology, outline shape, layout, and room program. The set includes both orthogonal buildings and designs with oblique or curved exterior walls.

## A Common Language for Different Generators

Floor-plan generators do not all speak the same representational language. Some produce:

- Raster masks
- Room bounding boxes
- Polygons
- Wall graphs
- Token sequences
- JSON objects
- CAD-style DXF files
- Rendered plan images

Comparing these outputs directly is awkward. A raster mask may encode occupancy but not doors; a polygon may encode room boundaries but not openings; an image may look convincing while being difficult to inspect programmatically.

HouseBench therefore uses **model-side adapters** to translate each native output into one common metric vector representation containing room polygons, walls, doors, and windows.

This conversion is not intended to redesign the generated plan. It preserves the model’s output while making it available to the same geometric and topological checks. For image generators, for example, plan images are traced into vectors rather than rebuilt by a separate layout algorithm.

Before grading, required and generated rooms are matched one-to-one. The matching uses a constraint-programming solver to maximize satisfaction of the task’s room requirements. Once matching is fixed, all subsequent metrics can refer to the same room identities.

## PlanGrader: Six Views of a Floor Plan

PlanGrader assigns scores on a 0–5 scale across six dimensions. One dimension measures similarity to the hidden reference; the other five assess requirements and rationality.

### D1: Ground-Truth Fidelity

The first dimension is a conventional reference-similarity score. It combines representative metrics from common evaluation families:

- Semantic intersection-over-union for room regions
- Graph edit distance for room types and adjacencies
- Structural similarity for overall appearance
- Panoptic quality for room instances

This dimension is reported separately and is **not included in the rationality total**. The reason is straightforward: the reference is only one possible valid solution. A plan can differ from it substantially while still being coherent and usable.

### D2: Requirement Satisfaction

The second dimension checks only the requirements actually provided to the model.

For example, if the task book specifies three bedrooms, a living room, and a kitchen with target areas, the grader verifies whether those rooms exist, are matched correctly, and satisfy the stated constraints. Because only supplied conditions are tested, models with different input capabilities can still be compared under a common standard.

### D3: Room Rationality

This dimension examines each room as an individual usable space.

It checks:

- Minimum net area under residential design conventions
- Upper bounds for oversized main rooms
- Whether unusual room shapes contain enough practically usable floor area

For irregular rooms, the method uses morphological openings under translation and rotation. Intuitively, it asks whether a person-sized square can actually fit into the room’s floor area rather than merely whether the polygon has a large total area. This catches narrow corners, triangular slivers, and other “area exists only on paper” situations.

### D4: Functional Organization

Room rationality is local; functional organization is relational. Here, rooms are treated as adjacent only when they share a wall or an open interface.

The checks cover common residential relationships:

- Whether kitchens and dining areas support one another
- Whether living, dining, and kitchen spaces form a coherent public zone
- Whether private areas such as bedrooms are appropriately connected to that zone
- Whether bedrooms have sufficient visibility from public spaces

The goal is not to enforce a single rigid architectural style. It is to identify layouts in which the functions do not form a plausible household arrangement.

### D5: Circulation

Circulation evaluates whether a person can move through the dwelling.

The method models the passage envelope as a fixed-diameter disk and plans routes along actual wall boundaries and door openings. It then measures:

- The proportion of rooms reachable from the entrance
- The proportion of common routes, such as bedroom-to-bathroom journeys, that do not need to pass through another private room
- Whether doors provide enough clear width

This dimension applies only when the generated output includes doors.

### D6: Daylight and Ventilation

The final rationality dimension examines the connection between interior rooms and the outside. It considers:

- Window-to-floor ratios for daylight
- Openable area for ventilation
- Reference window heights
- Light entering through an enclosed balcony
- Windows shared by multiple rooms

A window shared by two rooms cannot fully benefit both. HouseBench allocates such capacity with linear programming so that the same daylight resource is not counted twice.

For borrowed light through an enclosed balcony, the usable contribution is limited by the smaller of the balcony’s two relevant openings.

As with circulation, this dimension is applied only to models that generate windows.

## Combining Rules and Multimodal Review

No single evaluator can cover every relevant defect.

Geometric rules are precise when a defect has an exact formulation. They can reliably detect overlaps, missing doors, unreachable rooms, insufficient area, and invalid openings. However, rules are difficult to write for every spatial-design problem.

An MLLM reviewer can notice broader contextual problems, but its assessment should not be trusted to perform exact geometry. HouseBench therefore combines the two rather than treating the language model as a standalone judge.

Each rationality dimension combines two or three objective checks with one MLLM review item. The reviewer receives an anonymized plan and its vector representation, but not:

- The generating model’s identity
- The hidden reference plan
- The objective metric scores

It must list every detected defect with:

1. Its location
2. A concise reason
3. A deduction of either one or two points

The final output resembles an annotated exam sheet. Instead of only saying “this plan scored 2.9,” it can identify that a bedroom has no door, a storage space has no opening, or a door is too narrow.

## Validity Comes Before Scoring

The grader first runs basic validity checks. If rooms overlap or self-intersect, the affected metrics are assigned zero. If the room geometry does not form a complete main dwelling body, dimensions that depend on the whole layout—functional organization, circulation, daylight, and ventilation—also receive zero.

This prevents a plan from receiving partial credit for otherwise unusable geometry. The scoring process is therefore:

1. Convert output to unified vectors.
2. Match generated rooms to required rooms.
3. Run geometric validity checks.
4. Compute objective metrics.
5. Obtain anonymized MLLM defect review.
6. Combine deductions into dimension scores.
7. Report the mean of the applicable dimensions from D2 through D6.

Scores are always interpretable because every deduction is tied to a measurable condition or a described defect.

## A Fair Protocol for Different Model Families

HouseBench separates models into three leaderboards according to the information they actually use:

1. No outline
2. Outline and entrance only
3. Outline plus room information

Models are also grouped by output level:

- Rooms
- Rooms and doors
- Rooms, doors, and windows

Comparisons are made only within groups with shared dimensions. A model that produces windows is not penalized for lacking daylight scores, nor is a room-only model credited for features it was never asked to generate.

This structure addresses one of the central problems in floor-plan research: identical metric names do not guarantee identical experimental settings. HouseBench standardizes both the task representation and the grading pipeline while respecting each model’s native capabilities.

## The Methodological Takeaway

HouseBench reframes floor-plan generation as a **constraint satisfaction and spatial reasoning problem**, not merely a distribution-fitting problem.

Its central methodological contribution is the separation of two ideas that similarity metrics tend to conflate:

- **Fidelity:** How closely does the plan resemble the reference?
- **Rationality:** Does the plan satisfy its requirements and function as a dwelling?

The second question is evaluated through a transparent pipeline: structured task books, unified vector outputs, one-to-one room matching, deterministic geometric checks, and targeted MLLM defect review. The final product is less like a leaderboard score and more like a design review—each deduction says what is wrong, where it occurs, and why it matters for livingability.