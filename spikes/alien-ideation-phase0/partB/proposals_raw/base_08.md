<think>We need craft ~2 pages markdown. Must use only atoms. Need coherent methodology. Need not invent names. Explain steps concrete. Perhaps title. Problem unstructured data, causal discovery hybrid LLM + formal stats, then counterfactual evaluation. Need be careful causal discovery from unstructured data with LLM latent vars, topological order, logical priors, constraint-based CI tests. Then SCM, interventions, adjustment criteria, perturb variables/reasoning/training data hold contexts/latent noise, compare baseline. Faithfulness, confounders.

Need ensure only info atoms. No unsupported specifics. Can describe implementation conceptually. Mention validation perhaps verified directional structures. LLM semantic extraction then stats relationship validation. Counterfactual framework overriding facts laws sequences; logical/physical delta. Formal causal inference integrated ML workflow, perturb targeted inputs/intermediate reasoning/training data, hold background/latent noise constant. What if scenarios expose confounders and evaluate algorithmic faithfulness.

Could articulate two stages: build causal model from unstructured corpus; stress-test with counterfactuals. Need avoid claiming interventions generate ground truth? Say evaluate.

Let's compose ~1500 words? "about two pages" maybe 1100-1400. Clear structure.

Need maybe clarify how LLM and formal methods interact: LLM proposes latent variables/order/priors, not final authority. Formal algorithms validate conditional independences. Causal direction? Constraint based generally CPDAG, but atoms says directional verified. Avoid specifics not in atoms. Topological ordering helps pruning.

Counterfactual reasoning framework: override established facts/physical laws/sequential events. calculate delta baseline to hypothetical intervention. Cascading outcomes. Counterfactual interventions SCM. Statistical adjustment criteria. Perturb targeted variables, intermediate reasoning, training data; hold contexts/noise constant. Expose hidden confounders, faithfulness.

Let's answer only markdown.</think>

# Hybrid Semantic Causal Discovery and Counterfactual Evaluation

## The problem: causal structure hidden in unstructured data

Most causal discovery methods assume that the variables under study are already available in a structured numerical dataset. In practice, however, much of the relevant evidence appears in text: descriptions of events, observations, mechanisms, dependencies, and physical relationships. Language models can extract this information, but a language model alone is not a reliable causal reasoner. Its outputs may reflect correlations learned from training data, unsupported assumptions, or plausible-sounding narratives rather than verified causal relationships.

The opposite problem also arises once causal assumptions have been encoded. A formal causal model may be precise about its variables and dependencies while failing to represent the world described by the data. It can encode correlations without identifying which relationships are genuinely causal, and it can be evaluated only on the factual trajectory it was designed to represent.

A unified methodology therefore needs two connected capabilities:

1. **Discover a causal structure from unstructured evidence while separating semantic understanding from mathematical validation.**
2. **Evaluate that structure through counterfactual interventions that reveal whether the model can reason beyond memorized correlations.**

The resulting approach combines a language model with formal causal discovery, and then uses structural causal reasoning, intervention, and statistical adjustment to audit the learned system.

## The approach: propose semantically, validate formally, test counterfactually

The methodology proceeds in three stages:

1. A language model converts unstructured data into a candidate causal representation.
2. Formal statistical algorithms validate or reject the proposed relationships and construct a causal graph.
3. Counterfactual interventions and controlled perturbations test whether the resulting model captures causal dependencies rather than surface correlations.

The separation of responsibilities is central. The language model supplies semantic hypotheses; formal methods establish whether those hypotheses are consistent with conditional independence evidence. Counterfactual evaluation then determines whether the resulting causal logic behaves correctly when facts or trajectories are changed.

## Stage 1: Semantic extraction into latent causal variables

The first step is to use a large language model's pretrained world knowledge to read unstructured evidence and identify meaningful variables.

For each source, the model extracts:

- Relevant entities and measurable or describable concepts.
- Events and outcomes associated with those concepts.
- Statements that imply a possible parent–child relationship.
- Conditions that may alter the relationship between two variables.
- Candidate logical or physical constraints on those relationships.

These semantic concepts become **latent variables**, even if they were not originally supplied as columns in a numerical dataset. The language model is also used to propose a topological ordering among the variables. Such an ordering is valuable because it reduces the set of graph structures that the formal discovery procedure must consider.

The model can additionally generate logical priors: relationships that should be preferred because they follow from explicit domain statements, known mechanisms, or basic constraints. These priors do not replace statistical testing. Instead, they prune the search space of candidate relationships and direct the discovery algorithm toward hypotheses that are semantically plausible.

This architecture prevents a common failure mode in which an LLM is asked to infer causality directly from text and returns an apparently confident graph. Here, the LLM is treated as a proposal mechanism, not as the final judge.

## Stage 2: Formal validation of the candidate causal structure

The candidate variables and semantic priors are passed to a constraint-based causal discovery algorithm.

The formal algorithm then performs conditional independence tests using the available evidence. Its role is to determine which candidate relationships are compatible with the observed dependency patterns. When the evidence is transformed into the numerical representation required by the tests, relationships that looked plausible in language can be rejected because they imply dependencies that are not supported, or fail to explain dependencies that are present.

The process is iterative:

1. The LLM proposes a latent-variable representation, ordering, and plausible constraints.
2. The formal algorithm evaluates candidate relationships with conditional independence tests.
3. Rejected or unsupported relationships are removed or revised.
4. The remaining graph is refined using the semantic priors and the verified statistical structure.

The language model and formal algorithm therefore have complementary roles. The model contributes world knowledge and search-space reduction; the statistical layer contributes mathematical relationship validation. Together they enable causal discovery without requiring the original evidence to begin as a structured numerical dataset.

The output is a validated causal graph whose variables were extracted semantically and whose relationships have been checked by formal conditional independence criteria.

## Stage 3: Convert the graph into an intervention-ready causal model

Once a candidate graph has been validated, it is expressed as a structural causal model. In this representation, each relevant variable is linked to its causes through a mechanism, and the graph specifies the pathways through which an intervention can propagate.

This conversion is important because counterfactual reasoning requires more than asking a language model to imagine a different scenario. It requires a model of how outcomes change when a targeted cause is overridden and all downstream consequences are recomputed.

For an intervention, the methodology:

1. Selects a factual baseline containing the observed values or descriptions of the modeled variables.
2. Identifies the target variable to override.
3. Replaces that variable with the intervention value while retaining the mechanisms governing other variables.
4. Recomputes affected intermediate variables and final outcomes along the causal pathways.
5. Compares the resulting counterfactual state with the factual baseline.

The difference between the two states is the counterfactual delta. For example, the same diagnostic outcome can be evaluated under an altered upstream condition, with the model explicitly propagating that change through every relevant intermediate mechanism. The evaluation does not merely ask whether the output changes; it checks whether it changes in the direction and manner required by the causal structure.

## Counterfactual stress tests beyond simple input changes

The framework supports several kinds of intervention:

- **Variable interventions:** Override a targeted input or upstream cause.
- **Mechanism interventions:** Replace the relationship between a variable and its parent.
- **Sequential interventions:** Alter an event so that subsequent events unfold differently.
- **Context-preserving interventions:** Hold background context or latent noise constant so that the causal effect is not confounded with unrelated variation.
- **Training and reasoning perturbations:** Modify targeted training data or intermediate reasoning steps while preserving the surrounding context.

These perturbations serve two purposes.

First, they expose hidden confounders. If an apparent effect disappears when a common cause is controlled, the original association was not the causal relationship it appeared to be. Statistical adjustment criteria provide the formal basis for selecting the variables that must be held constant or conditioned on.

Second, they evaluate algorithmic faithfulness. A model is not faithful merely because it predicts the factual outcome correctly. It should respond consistently with the causal mechanism: when the relevant cause is changed, the expected downstream variables should change, while causally irrelevant variables should remain stable.

## Overriding facts, laws, and sequences

The counterfactual evaluation layer can deliberately replace an established fact, a physical law, or an event in a sequence. This forces the system to calculate the consequences of the hypothetical world rather than retrieve the factual continuation.

For a factual baseline \(X \to Y \to Z\), an intervention on \(X\) should produce a counterfactual trajectory consistent with the mechanisms for \(Y\) and \(Z\). If the system simply recalls that \(Z\) followed \(Y\) in the original narrative, it fails the test even if its factual prediction was correct.

An intervention that replaces an assumed law is handled similarly. The baseline follows the established mechanism; the counterfactual replaces that mechanism and recomputes the affected pathway. Comparing the two outcomes isolates whether the system understood the mechanism or merely memorized its usual result.

## Why the components work together

Each component addresses a limitation of the others.

The **LLM** makes causal discovery possible when variables and relationships are embedded in unstructured data. Its world knowledge provides candidate concepts, topological orderings, and logical priors, but it does not unilaterally certify causality.

The **formal discovery layer** supplies that certification. Conditional independence tests validate proposed relationships and prevent the final graph from being a collection of merely plausible LLM assertions.

The **structural causal model** turns the validated graph into an executable account of causal mechanisms. It provides the pathways needed to propagate interventions and compute counterfactual outcomes.

The **counterfactual evaluation layer** tests the entire pipeline under conditions that distinguish causal reasoning from statistical matching. Controlled perturbations reveal confounders, adjustment violations, unstable dependencies, and unfaithful behavior.

The collective contribution is therefore an end-to-end methodology for moving from unstructured evidence to causally grounded reasoning. It separates three questions that are often conflated:

- What variables and mechanisms are relevant?
- Which relationships are formally supported?
- Does the system produce the correct consequences when the world is changed?

A successful system must satisfy all three. It must extract meaningful causal variables from language, validate their relationships through formal statistical constraints, and demonstrate through counterfactual interventions that its predictions follow causal logic rather than surface-level correlations or memorized factual sequences.