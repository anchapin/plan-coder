<think>
We need craft ~2 pages, only info atoms. Need unify. Need be careful not invent. A methodology privacy provenance and unlearning? Maybe "representation-aware machine unlearning with privacy auditing and scalable influence attribution." Explain steps: establish membership via calibrated behavioral signals; scalable influence attribution approximates inverse Hessian to trace sample effects; localize restricted knowledge in weights/hidden reps; erase with saliency targeted gradients and hidden-state misdirection; verify structural and behavior including reconstruction from aux data. Collective problem: auditable forgetting that prevents latent memorization and supports provenance without retraining.

Only info. Don't imply invented specifics beyond logical connections. Mention black-box restricted baseline variants. Need concrete enough implementation. Can offer pseudocode? Plain markdown. About 1200-1500 words perhaps. "two pages" maybe 1000-1300. No method names. Need use only atom info, but synthesis naturally adds.

Need distinguish MIA evaluates provenance, influence estimation traces. Approach maybe dual audit loop:
1 candidate records/reference baselines
2 MIA scores
3 scalable attribution rank sample influence
4 localize representations
5 unlearning optimization
6 verify outputs, internal structural, inference from auxiliary.
Need describe inverse Hessian approximations concrete:
For training example z, influence on parameter update? Equation influence I ≈ -H^{-1} ∇L. Approx via iterative optimization, gradient dot products, one-step Newton. But atom says simplified gradient dot products, single-step Newton. We can present generic. Must avoid inventing precise formulations? Use conceptual equations allowed.

Saliency-guided weight updates: estimate saliency of parameters/neurons wrt target records, apply localized weight updates. Targeted gradient interventions, hidden-state misdirection. "Misdirection" potentially route internal states away from target representations, but shouldn't assert exact objective beyond.

MIA calibrated baselines, likelihood ratio, perturbations. Structural tests weights/internal probabilities and auxiliary reconstruct.

Could title. Ensure unified contribution.

Let's formulate with sections. Maybe clarify output-only metrics insufficient. "The central object is an audit-and-erasure loop." MIA not identify all memorization, attribution provides direction and verification. Influence approximation gives efficiency, not direct erasure.

"Why works": first distinguishes training membership vs predictability; attribution estimates causal influence; surgery; hidden; structural tests; iterative loop.

Need mention privacy and provenance collectively, restricted black-box. "Could be deployed in black-box, but structural erasure requires access" perhaps acknowledge deployment tiers. The atoms say MIA restricted black-box and structural testing weights. Unified methodology can say black-box phase works with outputs, privileged phase for erasure verification. This is useful and no invention. The model has to be white-box for unlearning naturally.

Could explain baselines reference models same task maybe "calibrated reference models". No specific claims.

Use only info from atoms, but words like causality perhaps reasonable from influence. Avoid claiming exact guarantees.

Let's answer.
</think>
# Auditable Machine Unlearning Through Influence Attribution and Membership Inference

Machine unlearning is often evaluated as a behavioral problem: after a requested deletion, does the model stop producing the target information? Unfortunately, output-level suppression is not sufficient. A model may retain the deleted record as an internal representation, then reconstruct it when prompted with related or auxiliary information. Conversely, simply determining whether a record influenced a prediction is prohibitively expensive for large models because conventional influence estimates require expensive curvature computations.

A unified approach is needed to connect three objectives:

1. Establish whether a record was actually part of training.
2. Trace which parts of the model and predictions were influenced by that record.
3. Erase the record’s internal representations and verify that the erasure is genuine.

This can be implemented as an **audit–attribute–erasure–verification loop**. Membership Inference Attacks provide the initial audit, scalable influence approximation identifies where the record’s influence is concentrated, targeted unlearning removes the corresponding parametric pathways, and intrinsic verification tests whether any latent traces remain.

## 1. Audit training membership before attributing influence

The first stage answers a basic question: was the candidate record present in the model’s training set?

For a candidate record, collect behavioral signals from the target model, such as:

- Prediction loss
- Perplexity
- Output confidence
- Changes in behavior under input perturbations

These signals must be calibrated against a reference model or a statistical baseline. Without calibration, a confidently predictable record may appear to be memorized even when it was never trained on. The audit should therefore compare the target model’s behavior with expected behavior on non-member records and use a likelihood-ratio-style test to separate membership evidence from natural predictability.

This is especially important in restricted or black-box settings. When model weights are unavailable, the membership audit can still provide a probabilistic assessment of provenance using observable outputs and calibrated reference behavior. When internal access is available, later stages can go beyond behavioral evidence and examine the model’s representations directly.

The membership result also prevents over-attribution. A record that is unlikely to have been a member should not trigger aggressive modification of the model merely because it has high predictive similarity to the training distribution.

## 2. Approximate influence without full retraining

Once a record has meaningful membership evidence, the next step is to determine which parts of the model and predictions it influenced.

A direct influence computation typically depends on a large inverse Hessian, which describes second-order curvature around the training objective. Explicitly constructing and inverting that matrix is impractical for models with billions of parameters.

The methodology therefore approximates the inverse-Hessian operation using one or more of the following:

- Iterative optimization that converges toward the required inverse-Hessian action
- Simplified gradient dot products
- Single-step Newton updates
- Other scalable approximations that replace explicit matrix inversion

Conceptually, the objective remains the same: estimate how an update for the candidate record would alter nearby parameters and predictions. Only the computation changes. This reduces the practical cost of attribution from quadratic dependence on parameter count toward linear scaling, making it possible to evaluate many candidate records and model regions.

The resulting influence scores serve two purposes. They identify parameters whose updates are unusually sensitive to the target record, and they reveal predictions that are disproportionately shaped by it. The scores are not treated as erasure mechanisms themselves; they are navigational evidence for the next stage.

## 3. Localize the target’s internal representation

The influence analysis is combined with saliency analysis over model weights and hidden-state behavior. The goal is to construct a localized description of where the restricted knowledge is encoded.

For the target record or restricted set of records:

1. Compute parameter saliency with respect to the target loss.
2. Use approximate influence estimates to prioritize parameters and predictions affected by the record.
3. Inspect hidden-state behavior to identify internal pathways that carry target-specific information.
4. Compare these signals with behavior associated with general utility, so that the intervention can remain localized.

This combination matters because a target’s influence is rarely represented by one cleanly isolated parameter. It may be distributed across weights, reinforced through hidden-state transformations, and reflected in the model’s confidence structure. A purely output-focused update might remove the immediate prediction while leaving those internal pathways intact.

## 4. Perform localized parametric unlearning

The erasure stage applies targeted updates to the parameters identified by the preceding analysis. Rather than retraining the entire model, the method performs a restricted optimization whose objective is to reduce the model’s access to the target knowledge while preserving general computational behavior.

Three complementary mechanisms can be used together.

### Saliency-guided weight updates

Parameters with the highest estimated relevance to the target are updated first. This concentrates computational effort on the internal representation most likely to encode the target and limits disruption elsewhere in the model.

### Targeted gradient interventions

Gradient signals associated with the restricted data are introduced directly into the update. These interventions pull the relevant parametric pathways away from configurations that support the target information while avoiding a broad rewrite of the model.

### Hidden-state misdirection

The optimization also alters internal activations so that the network no longer develops or propagates the target-specific hidden representation. This addresses a failure mode that weight updates alone may miss: even if the final output changes, the model may continue to construct the target representation internally and expose it through another query, related prompt, or auxiliary inference path.

These mechanisms form a coordinated intervention. Saliency determines where to act, targeted gradients define the direction of erasure, and hidden-state misdirection reduces the usefulness of residual internal pathways.

## 5. Verify true erasure, not merely output suppression

Verification must include both behavioral and intrinsic tests because output metrics cannot detect latent representations.

### Behavioral verification

The updated model should:

- Lose the target-specific behavior
- Retain general utility
- Resist reconstruction from related or auxiliary information
- Remain stable under input perturbations

### Intrinsic structural verification

With access to weights and internal probabilities, the audit checks whether the targeted pathways have actually been altered. Relevant saliency patterns, hidden-state responses, and internal probability structures should no longer support the target representation.

The reconstruction test is particularly important. A model that merely refuses to answer directly but can logically recover the deleted information from auxiliary data has not achieved parametric erasure. The auxiliary-data test therefore probes whether the target remains inferentially accessible rather than merely visible in the original output format.

For black-box deployments, the available verification is necessarily weaker and must rely on calibrated behavioral membership signals and reconstruction-oriented probes. In privileged settings, structural tests complete the verification.

## Why the Components Work Together

The methodology separates three questions that are often conflated:

- **Membership:** Was the record trained on?
- **Influence:** Where and how did that record affect the model?
- **Erasure:** Have the responsible internal pathways been removed?

Membership inference supplies calibrated provenance evidence. Scalable influence approximation turns that evidence into a tractable map of affected parameters and predictions. Saliency localization and targeted interventions use that map to erase the relevant representation, while hidden-state misdirection blocks residual internal reconstruction. Finally, behavioral, structural, and auxiliary-data checks distinguish genuine forgetting from superficial masking.

Together, these components provide a coherent approach to machine unlearning in which deletion is both **auditable** and **intrinsic**. The model is not judged only by what it stops saying. It is examined, modified, and tested at the level where memorized knowledge and inferential pathways actually reside.