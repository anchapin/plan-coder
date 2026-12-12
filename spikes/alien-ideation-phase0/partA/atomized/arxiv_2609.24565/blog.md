<think>We need craft blog ~2 pages methodology only, exclude experiments/results/evaluations. Need not mention outcomes. Need explain architecture pipeline, motion, descriptor, matching, segmentation, controls methodological, fairness, protocols maybe no results. "Exclude experiments, results, empirical evaluations" so focus how works, avoid reported scores/results. We can discuss methodology and methodological safeguards, caveat mechanistic controls. Maybe mention comparisons only as design/matched baselines, not results. Need markdown headings. Approximately 2 pages maybe 1400-1800 words. Need intuitive technical blog.

Need ensure no empirical outcome statements. Can explain intent without saying findings. Title. Include:
- core idea move image through fly eye, convert spatial texture to temporal
- pipeline 64x64, 4 dirs x2 speeds, 8 trajectories, 12 frames 20ms, first 4 settling. Wait descriptor records eight trajectories? "four directions at two speeds, giving eight trajectories of twelve frames" likely per path stats. 721 receptors hex eye, 57 types.
- fixed summary mean, temporal SD, spatial variation =1368.
- hatch matching one-shot: legend strips windows, descriptors standardization per sheet, averaging? Query and legend standardized per sheet, averaged, L2 normalized cosine. area weighted not necessary as evaluation metric excluded but methodology can say aggregation by region area perhaps results-ish. Mention labels never update.
- wall seg: flyvis shared spatial readout 1876 trainable; MALECNS whole brain signed contact weighted over cells/edges, trainable physiology 23523. Frozen wiring.
- matched competitors identical receptor inputs. Feature baselines, task networks.
- active sampling rationale equation frequency dot product and multi dirs/speeds.
- controls: motion vs static, circuit vs receptors only, rewiring degree/type/null, knockout, T4/T5, decoder, length sweep, spectral bands.
- prereg and evaluation discipline maybe methodology: dev/test, cluster bootstrap, test once, thresholds, repair benchmark flaws, standardized once, synthetic generation.
- real doc handling annotation authorities, partial labels, split.
- caveats methodology.
Need avoid results: no scores, "receptor-only often..." We can say control asks whether. Don't say T4/T5 dispensable. Explicitly "The paper treats this as an open question rather than assumes." Good.

Let's draft ~1600 words.</think>

# Turning Architectural Drawings into Motion Signals: A Fly-Inspired Vision Pipeline

Architectural drawings present a deceptively difficult vision problem. A wall may be represented by diagonal hatching, dense parallel lines, cross-hatching, or a nearly solid fill. The average brightness of these regions can be similar even though their texture differs substantially.

The paper explores an unusual solution: instead of looking at a drawing once, move a simulated fly eye across it. The resulting sequence of receptor responses converts spatial texture into temporal motion signals. A connectome-constrained neural circuit then processes those signals without being retrained for architectural documents.

This is not a conventional “train a model to recognize drawings” approach. It is an exploration of **active vision**, **motion-based representation learning**, and **frozen biological computation**.

## The Core Idea: Let the Image Move

A stationary patch of hatching contains orientation and pitch information, but those properties are mixed together in space. If the patch is translated past a photoreceptor array, however, the pattern’s spatial structure becomes a temporal signal.

For a periodic texture,

\[
I(x)=a+b\cos(2\pi k\cdot x+\phi),
\]

moving it at velocity \(v\) produces a temporal frequency proportional to

\[
f_t \propto |k\cdot v|.
\]

The dot product between texture direction \(k\) and movement direction \(v\) determines how quickly each receptor encounters the pattern. Importantly, a single movement direction cannot fully separate orientation from pitch. Sweeping several directions and speeds provides a set of temporal measurements from which those properties can be disentangled.

This is the conceptual bridge between the drawing and the fly model: **space becomes time, and a static texture becomes a sequence of signals**.

## From Drawing Patch to Connectome Output

The descriptor pipeline has five main stages.

### 1. Extract a drawing window

The system begins with a \(64\times64\) crop from either:

- a material swatch in a drawing legend, or
- a candidate wall region in the plan.

### 2. Move the patch across a simulated eye

The crop is resized to the model eye and translated along eight prescribed trajectories:

- four movement directions,
- two movement speeds per direction.

Each trajectory contains twelve frames sampled at 20-millisecond intervals. The first four frames are treated as settling frames and are excluded from later temporal comparisons.

The simulated eye has a hexagonal arrangement of **721 photoreceptor columns**. Thus, every model in the main comparison receives exactly the same sensory samples.

This information-matching step is central to the methodology. A fly descriptor and a convolutional network are not merely evaluated on the same image; they are evaluated on the same underlying receptor lattice.

### 3. Pass the signals through a frozen visual circuit

The receptor outputs enter a connectome-constrained model of the fly optic lobe. Its wiring has been fitted to reproduce measured neural activity, and the network is frozen before it sees architectural drawings.

Two circuit families are used for wall segmentation:

- A **flyvis optic-lobe model** with a shared spatial-type readout and 1,876 trainable parameters.
- A **whole-brain MALECNS model**, which compresses a graph containing 166,700 cells and roughly 6.06 million edges into a signed, contact-weighted operator. Its trainable components are physiological gains, time constants, and readout weights.

In both cases, the graph remains fixed. Only a small set of readout or physiological parameters is fitted to the downstream task.

### 4. Summarize the neural response

For each of 57 non-input cell types, the pipeline records:

1. mean activity,
2. temporal standard deviation,
3. spatial variation.

Each cell type contributes three numbers for each of the eight trajectories, producing a descriptor of

\[
57 \times 3 \times 8 = 1{,}368
\]

dimensions.

This summary is deliberately compact. It retains information about how each cell population responds over time and across the receptive field without allowing the task-specific head to access the complete high-dimensional neural simulation.

### 5. Compare or decode the descriptor

For texture matching, legend and query descriptors are standardized using unlabeled queries from the same sheet, averaged, L2-normalized, and compared with cosine similarity.

For wall segmentation, the circuit instead feeds a trainable readout that emits one wall logit per receptor column.

No hatch or wall label is ever used to update the frozen circuit itself.

## One-Shot Hatch Matching

The hatch-matching task is designed as a within-sheet matching problem. A drawing may contain several material classes, but the model does not need to know their names.

For each class, the system receives one physical legend strip. Four windows are sampled from that strip, while three windows are sampled from each candidate wall region. The task becomes:

> Which legend texture is most similar to this wall texture?

This removes conventional material recognition from the setup. The model must use visual correspondence rather than memorize labels such as “concrete,” “wood,” or “insulation.”

The protocol is also **transductive within each sheet**: unlabeled query regions can be used to normalize the sheet’s descriptor distribution before matching. That makes the benchmark realistic as a document-reading task, but it also means it should not be interpreted as isolated single-window classification.

The synthetic development data combines floor-plan geometry with procedural hatch patterns. Material assignment is decoupled from geometric properties such as wall thickness and piece size. Every pair of material classes is checked for rendered distinguishability, avoiding accidental equivalences between classes.

## Wall Segmentation

The segmentation pipeline follows a similar logic but changes the final stage:

1. A sheet or crop is rendered through the same 721-receptor eye.
2. The receptor signals pass through a frozen connectome-constrained circuit.
3. A trainable spatial readout predicts whether each receptor column lies on a wall.

Two levels of adaptation are possible. The simpler optic-lobe configuration trains only a small shared readout. The whole-brain configuration learns physiological parameters such as connection gains and time constants while retaining the underlying graph.

Synthetic floor plans are rendered with exact wall masks for fitting and model selection. The threshold used to turn logits into wall masks is fixed on a calibration set before the final test set is opened.

## Why Include Matched Baselines?

The methodological question is not simply whether the fly pipeline works. It is whether any advantage comes from the specific representation and circuit being proposed.

For hatch matching, the comparison set includes:

- simple pixel statistics,
- Gabor filters,
- local binary patterns,
- frozen large-image encoders,
- small task-trained convolutional networks.

For segmentation, it includes:

- a pixel-darkness threshold,
- linear and perceptron readouts,
- convolutional networks operating on the same receptor lattice.

The most important control is the **receptors-only descriptor**. It uses the same moving photoreceptor signal as the fly pipeline but removes the connectome. This separates two possible sources of utility:

- information already available in the moving retina;
- additional computation performed by the biological circuit.

Another control places the fly circuit in front of the same convolutional decoder used with raw receptor samples. This asks whether the circuit adds information that a task-trained decoder cannot recover by itself.

A full-image convolutional network is included only as a ceiling, since it receives substantially more information than models operating on the fixed receptor lattice.

## Probing What the Circuit Actually Does

The paper combines several structural controls rather than relying on a single ablation.

### Motion versus static input

Replacing the drifting sequence with repeated static frames isolates the contribution of temporal sampling. Related controls reorder or reverse the frames, separating the presence of motion from its direction.

### Observation-length sweep

The motion trajectories are extended while the pooled receptor area is held fixed. At each length, the descriptor can use simple activity statistics or additional spectral features.

This design matters because a short sequence can contain phase shifts without containing a complete temporal cycle. Varying duration and pooling area independently prevents an apparent temporal-processing gain from being confused with a change in effective image resolution.

### Connectivity null models

The exact connectome is compared with rewired graphs that preserve selected structural properties:

- edge count,
- node in- and out-degrees,
- type-pair counts,
- transmitter signs,
- contact summaries.

An Erdős–Rényi graph provides an additional topology-matched null. Hashes, rewiring seeds, and verified invariants make it possible to determine whether a particular graph—not just the presence of some graph—is responsible for the computation.

A positive control deliberately alters a component with a known structural role. Without such a control, a failed rewiring test could simply mean that the evaluation was insensitive to meaningful circuit changes.

### Cell-type silencing

Selected cell populations are disabled in turn. T4 and T5, the motion-output types associated with the fly’s direction-selective pathways, are examined separately from earlier input and medulla stages. Random multi-type knockouts act as controls for the magnitude of a generic perturbation.

This allows the analysis to ask not just whether the circuit matters, but whether the part commonly associated with motion coding is necessary for the downstream task.

## Protecting the Evaluation Protocol

The methodology places unusual emphasis on avoiding accidental information leakage.

- The development split is grouped by source plan, so bootstrap resampling does not treat repeated versions of the same plan as independent.
- The final test split is opened once under a preregistration.
- Comparison sets, verdict rules, and abstention thresholds are fixed before test access.
- Standardization is performed once rather than at multiple nested stages.
- A unified evaluation library and unit-tested metric code are used for every measurement.
- Run records include configuration, graph, and result hashes.

The benchmark itself was also revised after identifying several design defects. Class pairs that rendered indistinguishably were removed, material identity was decoupled from geometry, and a redundant standardization step was eliminated. This is a useful reminder that a biologically themed pipeline can still produce misleading conclusions if the data generator quietly encodes the answer.

## Handling Real Drawings

Real documents introduce several annotation problems. Some provide dense vector CAD layers; others provide only PDF fill regions; quantity-survey takeoffs may annotate selected areas while leaving others unknown.

The methodology therefore keeps annotation authorities separate rather than treating every sheet as equivalent:

- CAD layers can define wall geometry directly.
- Fill-derived masks omit line-only partitions.
- Sparse takeoff annotations support recall-oriented analysis, not ordinary negative-label training.
- Closed production sheets are treated as a single examination set opened only once.

This design avoids pretending that partial annotations and complete geometry masks represent the same kind of ground truth.

## The Methodological Takeaway

The paper’s pipeline can be understood as three separable ideas:

1. **Active sampling:** moving the drawing turns spatial texture into temporal signals.
2. **Frozen connectome processing:** a biologically constrained circuit transforms those signals without task-specific retraining.
3. **Matched evaluation:** every comparator receives the same receptor input, and controls isolate motion, sampling, wiring, and readout contributions.

The interesting methodological lesson is that “fly-inspired” can mean very different things. The moving retina may supply the crucial representation. The complete connectome may be necessary for the circuit’s own computation without adding task-relevant information. Or task-trained networks may remain preferable when the deployment domain is stable.

Rather than choosing among those interpretations in advance, the paper builds a pipeline designed to separate them.