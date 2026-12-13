<think>
We need produce blog ~2 pages methodology only, no results. Need accurate intuitive. Need perhaps title and sections. Don't mention experiments/results. Can mention dataset construction methodology. Approximately maybe 1300-1700 words. Need avoid empirical claims/results. Explain core representation, stages, flow matching, relations, BIM conversion, training data, editing limitations perhaps methodology. No results. Let's craft markdown. Clarify point cloud features color, downsample 2.5cm up to 800k, max 200 cuboids. Relation-aware flow matching. Human in loop. IFC conversion. Maybe centered axis endpoints and thickness/height. Opening parameters? Their cuboid semantic. Need be accessible.

Approximately 2 pages perhaps 1500 words. Ensure no evaluation/results language. Title.
</think>
# CRAB: Turning Indoor Point Clouds into Editable BIM Components

A point cloud captured inside a building is easy to mistake for a finished digital twin. It contains coordinates, colors, and surfaces—but not the abstract building elements that construction teams actually work with. It does not directly tell us which points belong to a wall, how thick that wall is, which window sits inside it, or how the pieces connect.

CRAB addresses this gap by treating Scan-to-BIM reconstruction as **semantic cuboid assembly**. Its pipeline first proposes building components from the scan, then refines their geometry and structural relationships before converting them into editable BIM elements.

The central idea is simple: represent buildings in the same kind of objects that a BIM model expects.

## From Points to Building Components

A conventional Scan-to-BIM pipeline often works backward from raw geometry. It may segment surfaces, fit primitives, extract planes, pair parallel surfaces, and infer wall thickness through geometric rules. Those rules can be brittle when scans contain clutter, occlusion, or missing surfaces.

CRAB reverses the process. It learns to generate explicit architectural components directly from the point cloud:

- Walls
- Doors
- Windows
- Beams
- Columns

Each component is represented as a **semantic cuboid**: a volumetric primitive paired with a category such as `Wall` or `Window`. Rather than using a generic box defined by its center and three side lengths, CRAB uses a centerline-based parameterization.

A wall cuboid contains:

1. The endpoints of its bottom central axis  
2. Its thickness  
3. Its height  
4. Its semantic category  

This distinction matters for architectural components. A wall is long and thin, so its longitudinal extent and cross-sectional thickness play very different roles. By storing length and thickness separately, the representation makes wall thickness an explicit, editable parameter rather than something inferred later from a pair of surfaces.

Doors and windows use the same general cuboid structure. Their vertical dimensions provide information such as opening height, while separate relationships identify the wall that hosts each opening.

## The Two-Stage Architecture

CRAB separates reconstruction into two stages:

```text
Point cloud
    ↓
ProposalNet: generate coarse components
    ↓
AssemblyNet: refine geometry and infer relationships
    ↓
Editable IFC/BIM model
```

The division reflects two different tasks. ProposalNet learns what components exist and approximately where they are. AssemblyNet then considers those components as a structure, refining their shapes and determining how they connect.

### Stage 1: ProposalNet

ProposalNet is responsible for producing the initial set of semantic cuboids. It is intentionally focused on component detection and geometry rather than relationship reasoning.

The pipeline begins with **Sonata**, a pretrained point cloud encoder. CRAB fine-tunes it to produce features that describe not only local geometry but also cuboid-level targets.

To control the size of the input, the scan is voxel-downsampled at 2.5 centimeters, and at most 800,000 points are retained. These points are encoded into a sequence of point features.

Because the generator used by CRAB is an autoregressive transformer, the point features first need to enter the same token space as the cuboid decoder. A lightweight multilayer perceptron adapter performs this translation:

```text
Point cloud → Sonata encoder → MLP adapter → decoder tokens
```

The decoder then generates cuboids one at a time. Each generated element includes its semantic category and centerline-based geometric parameters. Generation continues until an end-of-sequence token is produced, with a maximum of 200 cuboids per scene.

Autoregressive generation is useful here because the sequence itself acts like a compact scene description. The model learns common architectural ordering and component patterns while still allowing each cuboid to be grounded in the encoded scan.

At this point, however, the output is only a proposal set. Cuboids may be slightly misplaced, incorrectly sized, or inconsistent with their neighbors. ProposalNet does not attempt to resolve every one of those issues by itself.

## Stage 2: AssemblyNet

AssemblyNet takes the initial cuboids, the original point cloud, and optional user edits. It jointly performs two tasks:

- Refining cuboid geometry
- Predicting relationships between cuboids

The key mechanism is **relation-aware Flow Matching**, which treats refinement as an iterative update process rather than a single correction.

### Cuboid Tokenization

Each cuboid is converted into several types of tokens:

- Explicit parameter tokens for geometry and semantic type
- A relation-aware token representing the component’s structural role
- A change flag indicating whether the cuboid is fixed or editable

These tokens are embedded with parameter-specific linear layers, along with an embedding for the current refinement timestep.

The change flag makes the model suitable for human-in-the-loop editing. A user can mark selected components as editable while preserving the rest of the reconstruction. During refinement, the system updates the editable cuboids while treating fixed ones as anchors.

### Three Forms of Attention

AssemblyNet then applies three attention mechanisms.

#### Intra-Cuboid Attention

Intra-Cuboid Attention operates within each component. It lets the parameter tokens exchange information so that related dimensions—such as length, thickness, and height—are refined consistently.

The change flags are also interpreted at this stage, helping distinguish elements that should remain unchanged from those serving as refinement targets.

#### Inter-Cuboid Attention

Inter-Cuboid Attention operates across the scene. Each cuboid can use information about neighboring components, including their:

- Positions
- Scales
- Semantic categories
- Potential structural dependencies

This context helps make the reconstruction architecturally coherent. A door should remain associated with a plausible wall, and connected walls should meet consistently rather than being refined independently in isolation.

#### Cuboid–Point Cross Attention

The final attention mechanism connects each cuboid to the input point cloud. This grounds refinement in observed geometry instead of allowing relationships alone to determine the final shape.

In effect, the three modules ask three complementary questions:

- **Intra-Cuboid:** Is this component internally coherent?
- **Inter-Cuboid:** Does it fit with the surrounding architecture?
- **Cuboid–Point:** Does it agree with the scanned evidence?

## Refining Geometry with Flow Matching

AssemblyNet uses a velocity head to predict geometric updates. Starting from the ProposalNet cuboids, these updates are accumulated over multiple refinement steps:

\[
C_K = C_{\text{init}} + \sum_{k=0}^{K-1}
\text{VelocityHead}(Z_k)\Delta t
\]

Here, \(C_k\) is the intermediate cuboid state and \(Z_k\) contains the geometry-aware token features at step \(k\). The timestep tells the network where it is in the refinement trajectory.

This formulation provides a continuous way to move from coarse proposals toward more precise component geometry. It also allows the network to refine only the designated editable elements, keeping fixed components stable.

Flow Matching is particularly useful in this context because local edits often need coordinated changes. Moving or resizing one wall may require another cuboid, such as an attached door or adjacent wall, to remain consistent with it.

## Learning Structural Relationships

Geometric refinement is only half of the assembly. CRAB also predicts a graph of pairwise structural relations.

A separate relation head uses the encoded relation tokens of each cuboid pair. It combines:

- Their summed features
- Their absolute difference
- Their element-wise product

The resulting prediction can encode relationships such as:

- A door belongs to a wall
- A window belongs to a wall
- Two walls are adjacent

Because the feature construction is order-invariant, the relationship graph is undirected. This avoids manually encoding brittle geometric rules at inference time.

The relation-aware token participates throughout the attention stack, so relationship information is not merely appended after geometry estimation. Instead, the model uses structural context while refining the components themselves.

## Human-in-the-Loop Editing

CRAB supports an optional editing stage between proposal and assembly. Users can add, delete, move, or anchor coarse cuboids before AssemblyNet runs.

This creates a useful division of labor:

- The model handles repeated geometric correction and relationship reasoning.
- The user handles semantic interventions that cannot be recovered from sparse scan evidence.

For example, a user might add a rough cuboid for a completely missing wall or open a door. AssemblyNet can then align that manually initialized component with the scan and integrate it into the surrounding structure.

The approach does not make every editing task fully automatic. Components that are entirely absent from the scan may still require coarse user initialization, while curved or highly irregular geometry can be oversimplified by a cuboid representation.

## Converting the Assembly into BIM

The final output is not merely a set of boxes. CRAB uses the refined cuboids and their relation graph to instantiate editable IFC elements.

For walls, adjacency relations determine how wall segments meet. Each wall may be trimmed or extended along its longitudinal direction while preserving its thickness, orientation, and centerline offset. The wall graph can then be searched for closed cycles containing at least four wall segments; these cycles become rooms.

Doors and windows are attached to their host walls through opening–wall relations. Based on the same graph, the system can instantiate different junction conventions, including:

- Corner-joint structures
- Cross-joint structures
- Wall-integrated structures

This final conversion is what makes the representation BIM-ready. A wall is not just a cluster of points or a pair of planes; it is a named, parametric building element with editable dimensions and explicit connections.

## Building Component-Level Training Data

Learning this representation requires supervision that goes beyond floor plans and point-level labels. CRAB therefore introduces **CrabSet**, a collection of point clouds paired with component-wise cuboids and pairwise relations.

Each annotation records a cuboid’s category, instance identity, position, orientation, and dimensions. The dataset combines several sources of variation:

- **Structured3D-derived scenes:** Existing residential layouts are converted from planar faces, normals, semantic labels, and contours into volumetric wall, door, and window cuboids.
- **Boundary-varied scenes:** Outer contours, wall thicknesses, and non-Manhattan boundaries are varied.
- **Scale-varied scenes:** Larger spaces introduce service shafts, columns, and more complex component sizes.
- **Corridor-centered scenes:** Straight, bent, notched, H-shaped, T-shaped, and ring-like corridors broaden the range of architectural circulation patterns.

Synthetic scenes are scanned virtually to produce the corresponding point-cloud observations.

The important contribution is not the size of the dataset alone. It is the supervision format: every scene provides the same semantic and structural information required at inference—component geometry plus relationships.

## Why This Representation Matters

CRAB’s methodology can be understood as a move from **describing a building’s appearance** to **describing the building itself**.

Point clouds, floor plans, and planes are useful geometric observations, but none is naturally aligned with editable BIM components. CRAB inserts a semantic cuboid layer between raw scans and IFC modeling. ProposalNet identifies the likely components, AssemblyNet refines and connects them, and a graph-based conversion step turns the result into building elements.

That design also establishes a practical editing interface. Instead of editing polygons or manipulating disconnected planes, a user can move a wall cuboid, resize an opening, lock selected elements, and ask the assembly model to preserve structural consistency.

In short, CRAB frames Scan-to-BIM not as a one-shot shape reconstruction problem, but as a process of **proposing components, assembling them coherently, and converting the resulting structure into editable BIM**.