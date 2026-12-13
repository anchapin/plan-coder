<think>
We need answer blog post approx 2 pages, methodology only, exclude experiments/results/evaluations. Need not mention metrics or empirical findings. Need use paper. We can explain intuitive. Markdown headings. Need be careful paper contains contradictions re ablations vs methodology; methodology says ECA all C2f backbone and neck, SPPF unmodified. The related says parameter-free incorrectly though ECA has k params. We can accurately explain.

Likely 1200-1500 words? 2 pages maybe 1000-1300. Focus how it works. No results. We can mention training pipeline but exclude experimental specifics? Methodology could explain labeled floor plans, training. Requirements exclude experiments/results/evaluations, not training methodology perhaps. Include architecture, data handling perhaps. Main ideas. Avoid performance claims. Let's formulate title, overview, why floorplans hard, architecture, ECA ResECA, placement, backbone/neck/head, end-to-end, limitations/design rationale. Mention datasets? Since exclude experiments, perhaps no. Could say training labels. Don't include empirical eval. Two pages.

Need avoid saying boundary-aware perhaps the actual ECA only channel, and paper claims more discriminative spatial/semantic through multi-scale. Intuitive distinction: ECA doesn't explicitly model room topology or boundaries, but preserves geometric cues. Good technical blog audience. Methodology only.

Let's create ~1300 words.
</think>
# FloorYOLO: Adding Lightweight Attention to a Real-Time Floor Plan Detector

Floor plans are not ordinary photographs. They are mostly white space interrupted by thin lines, compact symbols, and repeated architectural elements. A bathtub, a sink, a window, and a table may all be represented by simple outlines, while subtle differences in shape determine their class. Traditional image-processing systems rely on handcrafted rules such as line detection and morphological filtering, but these rules struggle with overlapping symbols, broken lines, varying drawing styles, and densely packed objects.

FloorYOLO takes a different approach. It starts with YOLOv8n, a lightweight single-stage object detector, and inserts **Efficient Channel Attention (ECA)** into its feature-processing blocks. The result is a detector designed to recognize small, visually similar floor plan elements while retaining the efficiency needed for large-scale processing.

This post focuses on the method: how FloorYOLO is organized, what the attention module does, and why it is inserted throughout the network.

## The Basic Detection Pipeline

At a high level, FloorYOLO accepts an unlabeled floor plan image and produces bounding boxes and class labels for architectural symbols. Its processing path has three main stages:

1. **Backbone:** Extracts increasingly abstract features from the image.
2. **PAN-FPN neck:** Combines features from different spatial scales.
3. **Detection head:** Predicts object locations and class probabilities.

The input image is first resized to \(640 \times 640\) pixels. The backbone then creates feature maps that represent progressively larger portions of the image:

- Small, high-resolution maps preserve fine symbols and thin boundaries.
- Deeper maps contain broader semantic and contextual information.
- The neck exchanges information between these scales.
- The head converts the fused maps into final object predictions.

FloorYOLO retains YOLOv8’s anchor-free detection design. Instead of comparing predictions against a predefined set of anchor boxes, the network predicts object locations directly. This is helpful for floor plans, where symbols can appear at many different sizes.

## Why Standard Feature Extraction Is Not Quite Enough

A conventional convolutional network treats the channels in a feature map as equally important during early processing. That assumption is less suitable for floor plans.

Consider two sink symbols that differ only in a small contour detail. One feature channel may respond strongly to the shared sink structure, while another may react to the distinguishing line or corner. Likewise, a channel that detects generic edges may be more useful than one responding to irrelevant background texture.

FloorYOLO therefore uses attention to **reweight the feature channels before they are passed to the next layer**. The goal is not to generate a separate spatial heat map. Instead, it is to decide which internal feature detectors deserve greater influence at each stage.

This distinction is important for FloorYOLO’s design. In a natural image, spatial position can identify an object: a face usually appears near the top of a photograph, for example. Floor plan symbols are position-independent. A door can appear anywhere, and its identity comes from its shape and context rather than its absolute coordinates. The authors therefore focus on lightweight channel attention rather than more elaborate spatial-attention branches.

## Efficient Channel Attention

The ECA module operates on a feature tensor with dimensions

\[
F \in \mathbb{R}^{C \times H \times W},
\]

where \(C\) is the number of channels and \(H\) and \(W\) are the spatial dimensions.

Its operation has three main stages.

### 1. Compress the spatial dimensions

Global average pooling converts the feature map into a one-dimensional descriptor:

\[
z_c = \frac{1}{HW}\sum_{i=1}^{H}\sum_{j=1}^{W} F_{c,i,j}.
\]

For each channel, the descriptor summarizes how strongly that channel is active across the entire image.

The result has shape \(C \times 1 \times 1\): spatial information is collapsed, but the channel dimension is preserved.

### 2. Model interactions between neighboring channels

The descriptor is passed through a one-dimensional convolution:

\[
\omega = \sigma(\operatorname{Conv}_{1D,k}(z)).
\]

The convolution does not mix every channel with every other channel. Instead, its small kernel considers local neighborhoods along the channel dimension. This lets the module learn relationships such as “boost this detector while slightly reducing its neighbor” without introducing a large projection network.

The kernel width is selected adaptively from the number of channels:

\[
k = \left|\frac{\log_2 C}{\gamma} + b\right|_{\text{odd}},
\]

with common settings of \(\gamma=2\) and \(b=1\). The kernel remains small, and the convolution preserves the number of channels.

A sigmoid converts the convolution output into channel weights:

\[
\omega_c \in (0,1).
\]

### 3. Recalibrate the original features

Each weight is broadcast across the spatial dimensions and multiplied with the corresponding feature map:

\[
\hat{F} = \omega \odot F.
\]

This changes the strength of each feature channel without changing the tensor’s shape. Channels that contain more useful evidence for the current detection task can contribute more strongly, while less informative responses can be suppressed.

## ResECA: Preserving Thin Structural Cues

Multiplying the features by attention weights alone has a potential weakness: useful but weak signals may also be attenuated. That is particularly risky in floor plans, where essential details often take the form of thin, low-energy strokes.

FloorYOLO therefore uses a residual variant called **ResECA**:

\[
F_{\text{out}} = F + \hat{F}.
\]

The original feature map is added to the recalibrated version. This creates a direct bypass for information that might otherwise be weakened by channel gating.

The residual path is especially useful in shallow layers, where the network is still working with fine geometric details such as:

- Wall lines
- Door-swing arcs
- Window outlines
- Hatching patterns
- Small differences between symbol contours

Even if attention assigns a low weight to a boundary-sensitive channel, the identity path preserves some of its original contribution. The module can therefore emphasize useful features without completely discarding weak structural evidence.

ResECA also has a practical architectural advantage. Its output has the same dimensions as its input, so it can be inserted directly after a YOLOv8 C2f block without reshaping or projection.

## Why Attention Is Applied to Every C2f Block

The most distinctive design choice is the **placement** of ECA.

FloorYOLO adds a ResECA module after every C2f block in both:

- The YOLOv8n backbone
- The PAN-FPN neck

This differs from designs that add attention only to the deepest layers.

### Backbone placement

Early and intermediate backbone layers retain relatively fine spatial information. They are the layers that can distinguish a particular door arc, a window recess, or a subtle difference between two sink symbols. Applying attention throughout the backbone lets the network recalibrate these low-level detectors rather than waiting until the spatial details have already been mixed together.

The backbone follows a standard progression:

1. A convolutional stem reduces the input resolution.
2. Four C2f-based stages extract features at increasing depths.
3. Each stage downsamples the feature maps and increases the channel count.
4. Within every C2f block, local features are extracted and then recalibrated by ResECA.

The final **SPPF** block is left unchanged. Its role is to expand the receptive field using multi-scale pooling, providing broad contextual information before the features enter the neck.

### Neck placement

The PAN-FPN neck is responsible for exchanging information between semantic and spatial feature maps.

In the top-down path, deep features are upsampled and concatenated with shallower maps. For example, a 128-channel P4 feature may be concatenated with an upsampled 256-channel feature, producing a 384-channel tensor before further processing.

In the bottom-up path, shallower features are downsampled and merged with deeper ones.

These concatenations combine channels with different semantic levels. Some describe high-level room or object structure; others carry fine spatial information. Without recalibration, less useful channels can dilute the more informative ones.

FloorYOLO therefore places C2f-ResECA blocks at the fusion points in both directions of the pyramid:

- The top-down path passes semantic context toward higher-resolution maps.
- The bottom-up path returns spatial detail toward deeper maps.

Attention in both paths allows each fused representation to be refined after cross-scale mixing.

## The Detection Head

The neck produces three feature maps with spatial dimensions of:

\[
80 \times 80,\quad 40 \times 40,\quad 20 \times 20.
\]

These are passed to YOLOv8’s decoupled detection head, which uses separate convolutional branches for:

- **Classification:** Predicting the category of each object
- **Bounding-box regression:** Predicting the object’s location and extent

Keeping these tasks separate allows classification and localization to be optimized without their gradients directly competing.

The regression branch uses **Distribution Focal Loss** to represent bounding-box edges as probability distributions rather than direct point offsets. This gives the detector a more detailed way to describe uncertain boundaries.

For FloorYOLO, this is especially relevant to compact architectural symbols whose small bounding boxes may differ by only a few pixels.

## End-to-End Methodology

The complete method can be understood as a sequence of five operations:

1. **Resize and encode the floor plan** into the detector’s input tensor.
2. **Extract hierarchical features** with C2f blocks in the backbone.
3. **Recalibrate channels with ResECA** after each C2f block.
4. **Fuse multi-scale features** through the bidirectional PAN-FPN, recalibrating channels at each fusion point.
5. **Predict classes and bounding boxes** with separate branches at three output scales.

The resulting network remains a conventional end-to-end detector. The attention mechanism does not impose explicit architectural rules such as “doors must lie on walls” or “furniture must lie inside a room.” Instead, it makes the learned feature representations more selective while preserving the geometric information carried by the original features.

## The Core Idea

FloorYOLO’s contribution is not a new detector family or a complex structural-reasoning system. It is a carefully placed, lightweight recalibration mechanism.

The central design principle is:

> Preserve fine geometric evidence in the feature extractor, then selectively emphasize the channels most useful for distinguishing architectural symbols.

ECA provides the channel selection without the heavier fully connected bottleneck of SENet-style attention. ResECA protects weak boundary signals that might otherwise be lost. Applying these modules throughout both the backbone and neck ensures that feature selectivity is maintained before and after multi-scale fusion.

For floor plan analysis, that combination offers a practical balance: a model remains capable of operating as a fast, single-stage detector, while gaining a more refined mechanism for separating the small, visually similar, and densely packed symbols that make architectural drawings distinctive.