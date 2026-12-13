<think>
We need write blog ~2 pages methodology only, no experiments/results. Need markdown. Need explain intuitively, accurate. Probably 1200-1600 words. Mention single-step nuance: bridge latent source-target training, at inference what z_t? Paper inference says input x0 and mask, estimate target latent from intermediate z_t. Need explain perhaps one bridge evaluation. Avoid empirical evaluations entirely, including claims? We can describe design intent not results. Limitations maybe methodology-oriented? Probably include practical caveats. Need not discuss experiments/results. Let's draft structured headings, equations accessible. Clarify I-JEPA frozen encoder+predictor. Actually predictor perhaps frozen as training statement says context encoder and predictor frozen. Context patches from visible only; hidden set IDs. Spatial prior. Adaptor. Conditioning. Training objective. Inference. End-to-end workflow. Key intuition.

Potential issue source x0 contains object and x1 clean. At inference bridge matching normally stochastic, single step. They mention z_t perhaps selected intermediate. We shouldn't invent selection. Say starts from prescribed bridge latent / sampled bridge state according to LBM procedure. One velocity evaluation.

No results language. Approx 2 pages maybe 1300 words.
</think>
# SERO: Removing Objects by First Predicting What Is Hidden

Removing an object from an image is not merely a pixel-editing problem. If a person stands in front of a bicycle, deleting the person must also reconstruct the parts of the bicycle that were hidden. If the object casts a shadow or appears in a reflection, a convincing removal may need to erase those effects too.

Traditional inpainting approaches often treat this as: *given a masked region, generate texture that looks natural*. SERO takes a different approach. Before generating any pixels, it asks:

> What is probably behind the removed object, according to the visible scene?

The answer is represented as a **predictive semantic prior**, which then guides a latent generative model toward a coherent completion. By structuring this guidance in advance, SERO can produce the edit in a single generation step.

## The Core Idea

SERO combines two mechanisms:

1. **Semantic prediction** estimates the high-level content of the hidden region.
2. **Latent bridge matching** turns the original image into a plausible target image while preserving visible content.

The division of labor is important. Semantic prediction does not generate the final image. Instead, it supplies a structural plan: what kinds of objects, surfaces, or scene elements are likely to occupy the missing area. The generative model then turns that plan into pixels and textures.

In this sense, SERO treats object removal as a two-part problem:

- **Where should the edit happen?** The removal mask specifies the location.
- **What should exist there?** The semantic prior provides a prediction.

## 1. Formulating Object Removal

Let:

- \(x_0\) be the source image containing the unwanted object,
- \(m\) be a binary removal mask,
- \(x_1\) be the clean image in which the object and its visual effects have been removed.

The convention used in the paper is that mask value `0` identifies content to remove, while `1` identifies valid background.

At inference time, only \(x_0\) and \(m\) are available. The model must generate an edited image \(\hat{x}_1\) whose masked region contains plausible reconstructed content while leaving the rest of the source image intact.

This differs slightly from generic image inpainting. Ordinary inpainting may fill any requested hole. Object removal must reconstruct a scene in which the target object appears never to have existed—including associated shadows, reflections, and occlusion artifacts.

## 2. Starting in Latent Space

Instead of operating directly on RGB pixels, SERO uses a pretrained SDXL variational autoencoder to encode the source and target images:

\[
z_0 = E(x_0), \qquad z_1 = E(x_1)
\]

These latent representations are smaller than the original images—typically at one-eighth of their height and width—making the generative process more computationally manageable.

The backbone is based on **Latent Bridge Matching**, or LBM. Rather than repeatedly denoising from pure noise, LBM learns a transport path between two related image distributions: the distribution of images containing an object and the distribution of clean images without it.

During training, an intermediate “bridge” latent is constructed as:

\[
z_t = (1-t)z_0 + tz_1 + \sigma\sqrt{t(1-t)}\epsilon
\]

where:

- \(t\) controls the position along the bridge,
- \(\epsilon\) is Gaussian noise,
- \(\sigma\) controls the noise level.

A denoising U-Net learns the velocity field that transports \(z_t\) toward the target latent \(z_1\). This velocity prediction is the generative operation used at inference time.

## 3. Predicting the Hidden Scene

The paper’s central addition is a semantic predictor inspired by **I-JEPA**, a self-supervised representation-learning method designed to predict hidden visual representations from their surrounding context.

### Turning the image into patches

The source image is divided into a regular \(G \times G\) patch grid. The removal mask is mapped onto the same grid, separating it into:

- **context patches**, which remain visible,
- **hidden patches**, which correspond to the region being removed.

A frozen context encoder processes a resized version of the image and extracts embeddings for the visible patches:

\[
e_{\text{ctx}} = E_J(x_J)[I_{\text{ctx}}]
\]

The predictor then estimates embeddings for the masked patches:

\[
\hat{h} = P_J(e_{\text{ctx}}, I_{\text{ctx}}, I_{\text{hid}})
\]

These predicted embeddings are not pixels, textures, or an explicit segmentation map. They are learned semantic representations: a compact description of the structure that may plausibly occupy the hidden region.

This distinction is central to SERO’s design. The model is encouraged to infer scene-level relationships rather than merely extrapolate nearby colors and edges.

### Constructing a spatial prior

The predicted embeddings are scattered back onto the patch grid. Hidden locations receive their predicted embeddings, while visible locations are set to zero:

\[
T[I_{\text{hid}}] = \hat{h}, \qquad T[I_{\text{ctx}}] = 0
\]

This creates a spatial semantic prior \(T\).

Zeroing the visible positions avoids redundant conditioning—the bridge latent already carries the visible scene. The resulting tensor therefore concentrates on information about the missing region while retaining its original spatial arrangement.

## 4. Converting Semantic Features into Generator Conditioning

The spatial prior lives in the embedding space of a Vision Transformer, while the generative U-Net operates on SDXL latent tensors. A lightweight **Semantic Prior Adaptor** translates between the two representations.

The adaptor:

1. reduces the embedding dimension using a \(1 \times 1\) convolution,
2. applies two stages of bilinear upsampling with \(3 \times 3\) convolutions,
3. produces a feature map aligned with the latent resolution:

\[
f_J = D_{\text{adapt}}(T)
\]

Despite resembling a small decoder, the adaptor is not trying to reconstruct an image. Its role is to convert semantic predictions into a conditioning tensor that the generator can consume.

SERO then concatenates this feature map with the downsampled removal mask:

\[
c = [\hat{m}; f_J]
\]

This gives the U-Net two complementary signals:

- the **mask** tells it where to edit;
- the **semantic feature map** suggests what structure should replace the removed content.

The first convolution layer of the pretrained SDXL U-Net is expanded to accept the additional channels. The rest of the U-Net is initialized from the SDXL checkpoint.

## 5. Training the Model

The primary objective is the standard LBM velocity-matching loss:

\[
L_{\text{LBM}} =
\mathbb{E}_{t,\epsilon}
\left[
\left\|
\frac{z_1-z_t}{1-t}
-
v_\theta(z_t,t,c)
\right\|^2_{\Omega}
\right]
\]

Here, \(v_\theta\) is the velocity predicted by the conditioned U-Net, and \(\Omega\) defines the valid region associated with the removal mask.

SERO adds a multi-scale perceptual loss based on LPIPS:

\[
L_{\text{perc}} =
\sum_{s \in S} w_s
\operatorname{LPIPS}(\hat{x}_{1,s}, x_{1,s}, \Omega_s)
\]

The loss is evaluated at three scales, with greater weight placed on the largest scale. The complete training objective is:

\[
L = L_{\text{LBM}} + \lambda_{\text{perc}} L_{\text{perc}}
\]

The velocity term teaches the generator how to move from the source distribution to the clean target distribution. The perceptual term encourages reconstructed regions to remain structurally coherent at both coarse and fine resolutions.

During optimization, the SDXL-based diffusion backbone and the semantic adaptor are updated. The I-JEPA context encoder and hidden-region predictor remain frozen. This makes the semantic system a stable source of guidance rather than something that must be relearned from scratch alongside the generator.

## 6. Single-Step Inference

At test time, SERO receives the source image and removal mask. It then:

1. divides the image into context and hidden patches,
2. uses the frozen I-JEPA encoder and predictor to estimate hidden-region embeddings,
3. assembles those embeddings into the spatial semantic prior,
4. converts the prior into a latent conditioning map with the adaptor,
5. concatenates the semantic map and mask,
6. evaluates the U-Net’s velocity prediction once,
7. estimates the target latent and decodes it with the frozen SDXL VAE.

The target latent can be estimated directly from an intermediate bridge state:

\[
\hat{z}_1 = z_t + (1-t)v_\theta(z_t,t,c)
\]

and the final image is decoded as:

\[
\hat{x}_1 = D(\hat{z}_1)
\]

The important distinction from iterative diffusion is that SERO does not repeatedly refine the output. It relies on the semantic prior to provide much of the structural information in advance, allowing the generative backbone to commit to a completion after one velocity evaluation.

## 7. Prompt-Driven Operation

A removal mask is not always available. SERO therefore supports a text-driven route:

1. the user provides a prompt such as “Remove the yacht”,
2. a prompt-based segmentation model produces a mask for the referenced object,
3. the mask is passed into the same semantic-prior and bridge-matching pipeline.

This separates object selection from image reconstruction. The segmentation model decides *which object to remove*, while SERO decides *how to reconstruct the scene around and behind it*.

## The Full Pipeline in One View

Conceptually, SERO can be summarized as:

```text
Source image + removal mask
        │
        ├── Visible patches → Frozen context encoder
        │                         │
        │                         ▼
        │                  Hidden-region predictor
        │                         │
        │                         ▼
        │                  Semantic embeddings
        │                         │
        │                         ▼
        │              Spatial semantic prior
        │                         │
        │                         ▼
        │                  Semantic adaptor
        │                         │
        └── Removal mask ────────┤
                                  ▼
                         Combined conditioning
                                  │
                                  ▼
                    Latent bridge-matching U-Net
                       (one velocity evaluation)
                                  │
                                  ▼
                         Reconstructed image
```

## Why Separate Prediction from Generation?

The key design choice is to keep semantic reasoning and pixel synthesis in separate but connected systems.

The semantic predictor answers a coarse question: *What kind of structure belongs in the hidden region?* The generator answers a detailed question: *How should that structure look in this particular scene?*

This division allows SERO to incorporate scene context without forcing the generator to discover the entire hidden layout during iterative denoising. The mask handles spatial control, the semantic prior handles structural guidance, and bridge matching handles image transformation.

The approach also inherits a clear dependency: removal quality depends on the accuracy of the mask. A coarse mask may remove useful context or leave parts of the foreground behind. Large masked regions remain inherently uncertain because the surrounding scene provides limited evidence, and exact reconstruction of occluded text is especially difficult.

SERO’s central methodological contribution is therefore not a new kind of diffusion sampler. It is the introduction of a predictive semantic channel between scene understanding and latent generation—a channel that tells the generator what should be behind the object before the generator begins rendering it.