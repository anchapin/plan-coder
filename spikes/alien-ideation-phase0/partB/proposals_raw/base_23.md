<think>
We need craft ~2 pages markdown, only atoms. Need unify methodology. Need be careful no invented specifics. Could name approach ourselves? "Culturally situated semantic evolution..." likely. Need include contextual embeddings, temporal distributions divergence, clustering, taxonomy synthesis LLM/formal ontology, canonicalization, in-group datasets region taxonomies authentic distractors benchmarks evaluation decoupled translation. Step by step implementation concrete.

Need ensure all atom details. Explain problem collective: cultural concept evolution + native localization. Pipeline perhaps corpus collection culturally situated, contextualize, temporal slices, embeddings, detect shifts, cluster across evolving concepts, synthesize taxonomy, localize using in-group annotations and distractors, evaluate models against cultural benchmark plus temporal metrics and taxonomy quality. Is evaluation an inferred methodology reasonable. Only atom info. Don't invent names/metrics/numbers. We can mention generic metrics (aggregate pairwise distance, distribution shift) explicitly. Need perhaps distinguish geometric clustering taxonomy from semantic drift. Explain interaction: historical vectors expose shifts and senses; clustering provides abstractions; LLM verbalizes; cultural native annotation provides ground truth/local taxonomy and benchmark. Circular concern use cultural taxonomies to guide synthesis, avoid Western defaults. We need not claim paper.

Two pages maybe 1200 words. Technical blog style. Plain markdown.

Let's formulate with headings. "From Semantic Change to Culturally Situated Intelligence" maybe methodology name not specific method names? Constraint says do not invent specific method names likely means paper-specific methods/datasets. We can label proposed methodology descriptively. Fine.

Need be explicit step sequence:

1 construct culturally situated temporal corpus with in-group annotators, region taxonomies, authentic distractors. Contextualize occurrences.
2 Map embeddings; compare across temporal slices using distribution geometry aggregate pairwise distance/shift, clustering to identify drifts/senses.
3 Automated taxonomy induction: density/hierarchical clustering dense embeddings, LLM/ontology verbalization categories. Canonicalize synonyms. Need account polysemy maybe temporal/cluster dimensions.
4 Localize taxonomy perhaps annotate incoming concepts with region-specific taxonomy? Atom 3 says benchmark ground up in-group annotators region taxonomies authentic distractors. We can integrate the taxonomy induction with region-specific labels? "use region-specific taxonomies as constraints or reference during synthesis" reasonable. Avoid assuming they are part of original. Methodology naturally does.
5 Evaluation cultural intelligence separate from literal translation. Benchmark tasks native localization. Temporal metric and taxonomy quality. Models assessed on tacit norms historical contexts institutions and distractors. Need avoid specifying tasks.

Could mention high dimensional vectors and vector geometry. "topological clustering" atom says. Use density-based or hierarchical. Pairwise distances.

Let's write maybe 1300 words. Ensure no unsupported claims. No numbers except enumerated steps perhaps okay. No invented specifics. "large-scale". Use terms from atom.

Let's produce.
</think>
# From Semantic Drift to Culturally Situated Intelligence

## The problem

Most methods for studying the evolution of language treat words as stable labels. They either rely on static dictionary definitions or compare surface forms across time, overlooking the fact that meaning is contextual, contested, and culturally embedded. The same expression may acquire new senses, lose old ones, or divide into several culturally specific meanings. A literal cross-lingual model can also appear culturally competent while reproducing dominant, often Western-centric interpretations of social norms, history, and institutions.

A unified methodology must therefore solve two connected problems:

1. **Detect how concepts change over time** at a scale where manual semantic annotation is impractical.
2. **Ensure that the resulting semantic structure reflects the concepts and categories recognized by the communities concerned**, rather than imposing a universal taxonomy from outside.

The approach combines contextual vector representations, temporal distribution analysis, automated taxonomy induction, and culturally grounded evaluation. Its central idea is that semantic change can be discovered geometrically first and then interpreted linguistically and culturally.

## The approach

### 1. Build culturally situated temporal data

The pipeline begins with corpora containing word occurrences across time and social or regional contexts. Context is preserved rather than reduced to isolated dictionary strings, because the meaning of an occurrence depends on its surrounding text.

For cultural-intelligence evaluation, the data is constructed from the ground up with in-group annotators. Annotators supply region-specific taxonomies and identify authentic cultural distractors: items that are locally meaningful but may look equivalent, irrelevant, or interchangeable to a model trained on dominant cultural assumptions.

This stage establishes both the evidence used for semantic analysis and the standards used to judge cultural fluency. It prevents later interpretation from defaulting to externally imposed categories.

### 2. Map contextual meanings into vector space

Every contextualized occurrence is transformed into a dense vector representation. The collection of vectors for a word, concept, or candidate category in a given temporal slice forms a semantic distribution.

This representation replaces a static definition with a spatial model of usage. Nearby vectors indicate contextual similarity, while separated or internally divided regions can reveal polysemy: distinct senses may form coherent clusters around different usages.

The vector space is therefore not merely an auxiliary feature for classification. It becomes the geometric substrate for detecting both global drift and the emergence or decay of individual senses.

### 3. Quantify diachronic semantic change

To compare temporal slices, the method measures how their vector distributions move apart. Two complementary views are useful:

- **Aggregate pairwise distance** captures the overall separation between semantic distributions across time.
- **Distribution shift** measures changes in the locations or shapes occupied by those distributions.

These comparisons reveal subtle semantic drift that may not produce obvious changes in word frequency or surface form. If a usage divides into multiple dense regions, the analysis can track the emergence of a new sense. If one region contracts or disappears, the same process can expose semantic decay. The distributional view also supports large-scale historical vocabulary analysis without requiring every shift to be manually labeled.

Temporal movement should not be interpreted in isolation, however. The distributions must eventually be connected to names, categories, and local interpretations. That is the role of the next stage.

### 4. Induce structured taxonomies from latent geometry

The contextual vectors are clustered using unsupervised density-based or hierarchical methods. Clustering discovers natural groupings according to the geometry of the embeddings rather than according to a predefined keyword list.

A single clustering pass can organize concepts within a corpus or temporal slice, while comparisons among slices can show which groups persist, split, merge, or move. This makes the taxonomy sensitive to both synonymy and polysemy. Terms expressing substantially the same concept can be unified, while usages occupying different regions can remain separate as distinct senses.

The clusters are initially abstract: they are sets of high-dimensional points, not yet human-readable categories. To turn them into an interpretable taxonomy, the system leverages an LLM or a formal ontology to synthesize descriptive natural-language labels and relations for the discovered groups.

This hybrid division of labor is important:

- **Clustering determines the category boundaries from the data.**
- **Generative or ontology-based synthesis explains what those boundaries represent.**

The result is an automated, human-readable framework for organizing large collections of concepts without a manual-labeling bottleneck. Because region-specific taxonomies and in-group annotations are available, synthesis can be grounded in the relevant community’s categories rather than treating the dominant external taxonomy as universal.

### 5. Localize categories socially, not merely linguistically

The induced taxonomy is then localized against the culturally situated annotations. For each regional context, the relevant taxonomy indicates how local communities group concepts, while authentic cultural distractors test whether a model can distinguish superficially similar but socially different items.

This step explicitly separates linguistic competence from cultural fluency. Producing a fluent translation is insufficient if the model maps local concepts into an inappropriate institutional, historical, or social category. Instead, the system must navigate tacit norms, localized histories, and region-specific institutional frameworks as represented by the people who inhabit them.

The benchmark therefore evaluates whether model outputs align with locally meaningful distinctions, including cases where an externally obvious category boundary is locally wrong.

### 6. Evaluate the complete semantic pipeline

Evaluation combines three views of performance:

1. **Temporal semantic analysis:** aggregate pairwise distances and distribution shift quantify whether the method detects changes in meaning across corpora.
2. **Taxonomy quality:** induced categories should reflect meaningful groupings, distinguish polysemous senses, and unify genuine synonyms into canonical forms without erasing legitimate local distinctions.
3. **Cultural intelligence:** models are assessed on the grounded benchmark rather than literal translation alone, with in-group judgments, region-specific taxonomies, and authentic distractors exposing reliance on default cultural representations.

Together, these evaluations test the full chain: contextual occurrences become vectors, vectors reveal temporal movement and latent groupings, generated descriptions make those groupings interpretable, and community-grounded benchmarks determine whether the resulting semantic structure is culturally valid.

## Why it works

The methodology succeeds because each component resolves a limitation of the others.

Contextual embeddings replace brittle string matching but remain difficult to interpret directly. Geometric and distributional analysis makes those embeddings sensitive to historical change. Clustering converts continuous semantic variation into explicit category structure, while LLM or ontology-based synthesis turns that structure into language that people can inspect and refine.

Most importantly, the process is not culturally neutral. In-group annotators, local taxonomies, and authentic distractors enter before evaluation and interpretation. They constrain what counts as a meaningful distinction and prevent the taxonomy synthesis stage from silently replacing local categories with dominant external ones.

The resulting contribution is more than a detector of word change. It is a scalable pipeline for tracing how concepts evolve, discovering how their meanings organize into interpretable taxonomies, and testing whether artificial intelligence can recognize those concepts from a culturally situated perspective rather than merely translating their words.