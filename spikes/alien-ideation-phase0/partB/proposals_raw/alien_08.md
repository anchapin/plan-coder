<think>We need craft ~2 pages markdown. Need only info atoms. Unified methodology: geometry-aware compositional subword encoding maybe hierarchical hyperbolic neural tokenizer/encoder. Need reconcile atom1 says dynamic subword compositional char/byte, aggregating roots affixes ngrams word/sentence vectors. Atom2 BPE is blind and limitations—could methodology perhaps uses BPE baseline and improves via morphology-aware tokenization? Need use atom fully, not necessarily endorse. Natural incorporation: compare standard BPE with dynamic character/byte compositional encoder; maybe token primitives are not fixed BPE merges but learned compositional segmentation? Yet only information in atoms says hierarchical approach. Could say replace BPE tokenization with character/byte backbone, retaining frequency-based units only where appropriate? Must not invent specific method names. Need be concrete implementation core technique. Hyperbolic mapping hierarchical embeddings, radial depth abstraction. Hyperbolic operations need perhaps derive standard formulas? Constraint use only info from atoms above means can articulate concrete mechanism based directly. Avoid adding unsupported mechanisms like attention? But to produce methodology likely need encoder. We can define steps:
1 input bytes/chars, represent arbitrary strings.
2 learn compositional subword units at scales: chars, ngrams, morpheme-like roots/affixes. Instead of committing blind BPE merges, induce units from context/statistics; byte fallback guarantees coverage. Aggregate through neural layers into word/sentence.
But atom2 perhaps method includes BPE as compression stage? It says statistical BPE universal but fragments. We can use it only initialization? Invented. Better present BPE as failure mode and methodological pivot. Include it explicitly: "Rather than treating BPE as final tokenizer, use it only as optional compression baseline; raw chars/bytes remain atomic." Is that using atom? yes and explains contrast. Yet goal all mechanisms together maybe approach: geometry-aware, morphology-sensitive compositional tokenizer with hyperbolic hierarchy.

3 hyperbolic space encode components: map units/tree into constant negative curvature. Radial depth hierarchy; branching angular distinctions. Need concrete formulas perhaps Möbius operations from knowledge not in atoms? "Use only information" means formulas might be extrapolation but okay? Better mention operations like exponential/log map and Möbius addition without detail? That's information not explicitly in atoms but natural technical implementation. Constraint says use only information from super-atoms, likely no external facts. We can state train embeddings in hyperbolic space, optimize hierarchy, map levels via radii. Could give pseudocode:
byte -> local component vectors -> compositional encoder -> hierarchy -> hyperbolic embed at levels -> aggregate. But specifics "attention" absent. Don't invent.

Need title etc. Around 1200-1600 words maybe two pages. Explain word/sentence vector aggregation and hierarchy. Ensure atom2 included nuanced. Maybe approach uses BPE for efficient byte sequences? If final method retains BPE tokens but augments char/byte pathway, BPE fragmentation remains; however the atom says BPE linguistic blindness. We can characterize using BPE to derive frequent units, but then compose? If BPE is used as tokenizer and also raw byte pathway, it can still improve efficiency. Method: dual-view input: byte/char sequence plus BPE units? That uses all. But atom1 suggests shift away from static tables to dynamic sub-word. We can say BPE only segmentation accelerator, never semantic primitive; all pieces retain character identity and can fall back bytes. Does that solve arbitrary fragments? Downstream reconstructs concepts still. Maybe method aims to eliminate OOV not fragmentation. Atom2 says forcing downstream reconstruct. To mitigate, design morphological segmentation informed by learned components rather than BPE. But atom1 explicitly "character-level or byte-level neural networks" and aggregating roots etc. Could have learned morphology-aware tokenizer.

Hyperbolic hierarchy can capture relation tree. Approach perhaps "hierarchical hyperbolic dynamic tokenization": learned segmentation, composition, hyperbolic geometry.

Let's compose:
- Problem fixed lexicon and OOV; BPE universal but arbitrary cuts and numerics fragmentation; Euclidean hierarchy distorts.
- Approach: three-stage geometry-aware compositional language encoder.
1 Universal surface representation: raw bytes/chars. Deterministic reversible encoding, never OOV. BPE may compress batch/cache but kept as reversible view? "BPE used only as optional computational shortcut, not as sole unit and not trusted boundaries." Is this inferable. Then learned component extractor produces spans/morpheme candidates. Need not claim linguistic parser.
2 compositional hierarchy: character ngrams, roots/affix-like recurring components; contextual weighting; combine to lexical and sentence vectors. If unseen arbitrary sequence, characters suffice.
Potential issue morphology root discovery from chars is possible neural.
3 hyperbolic embedding: learned hierarchy/tree. Constant negative curvature; exponential volume, radial depth. Put abstractions at radii and branches near each other. Need perhaps train so levels/radial alignment. The flat Euclidean final classifier/readout? We can say optimize task loss through hyperbolic layers while final vectors available. Not invent contrastive etc.
- Interaction:
raw sequence -> components -> hierarchy -> geometry.
- Why each:
byte coverage; learned segmentation avoids BPE arbitrariness; hyperbolic reduces crowding.
- Maybe "implementation recipe" with concrete data structures:
byte ids (finite alphabet), component table? Static byte alphabet fine. Dynamic span embeddings. A component extractor network takes byte sequence and emits vector + span. Hierarchical pooling builds word vector and sentence. Hyperbolic map Φ(v; r?) Could define radius from hierarchy depth. Since only atoms, avoid formulas. But concrete enough perhaps pseudocode generic.
Can state dimensions, operations not specific. "During training, learn byte n-gram detectors and root/affix detectors jointly with task objective." Fine.

Hyperbolic tree: assign components to parent abstractions using learned parent distribution; embed tree nodes. Constant negative curvature manifold. Radial coordinate tracks depth, angular/branch arrangement captures distinctions. Need avoid making unsupported exact geometry.

BPE numeric issue mention structured numeric data. Our byte path can preserve structure but does it? "Because each original char/byte retained, boundaries/numeric structure need not be irreversibly discarded." Good.

Maybe include "BPE units can still be used as views/caching, but learned composition treats them as convenience features." However requirement methodology incorporates mechanism. Explicitly state why it doesn't use BPE as final boundary. This is incorporating insight as design constraint, not technique. Fine.

Could perhaps methodology has two token channels: byte + BPE. Then all atoms truly used. The methodology:
- statistical BPE tokenizer creates reversible compressed unit sequence.
- alongside each BPE token maintain original bytes.
- encoder operates at both component level, learns morphology-aware composition.
This leverages BPE efficiency while avoids loss. Is "maintain original bytes" natural. It may still expend capacity reconstructing disjointed concepts, but char branch helps. Hyperbolic hierarchy handles.
Yet atom1 says shift from BPE to dynamic subword encoders. Better primary route char/byte, optional BPE acceleration. Mention baseline.

No external claims. Let's draft polished.

Need plain markdown, no code block. About 2 pages maybe 1300 words. No numbers? Constraint says don't invent datasets or numbers, but numbered mechanism is okay? "Do not invent ... numbers" means likely empirical metrics, not section numbers. Fine.

Let's ensure "static dictionary lookup" directly addressed. "No word vocabulary gate". Morphological roots/affixes and ngrams learned, no lexicon.

Could title.

Let's write 1400ish.</think>

# From Out-of-Vocabulary Words to Hierarchical Meaning: A Geometry-Aware Compositional Encoder

Many language systems begin with a fixed vocabulary: words are mapped to discrete tokens, and any unseen spelling is either rejected or split using fallback rules. This creates an awkward boundary between the language a model knows and the language it encounters in practice. Technical terms, neologisms, rare names, typographical errors, and low-resource-language forms routinely fall on the wrong side of that boundary.

Byte Pair Encoding (BPE) removes the hard failure mode by replacing missing words with sub-word units. Yet universality comes at a cost. BPE discovers frequent character or byte sequences through greedy statistical compression, not through an understanding of linguistic structure. Its merge boundaries can cut across morphological roots, divide rare terminology into arbitrary pieces, and fragment numeric sequences that carry meaning through their structure rather than through individual symbols.

The deeper problem is geometric. Even if a model can represent every input, the representation must preserve the fact that language is hierarchical: characters combine into components, components combine into words, and words participate in broader conceptual groupings. Flat Euclidean embeddings tend to crowd these branching structures into a limited volume, while a hyperbolic representation has the capacity to mirror their exponential growth.

A coherent solution is therefore a **geometry-aware compositional encoder** built from three connected mechanisms:

1. A universal byte- or character-level input representation.
2. A dynamic sub-word composition process that learns useful structural components instead of treating BPE merges as linguistic boundaries.
3. A hyperbolic embedding space in which hierarchical relationships and abstraction depth are represented geometrically.

## 1. Begin with universal surface representations

The encoder should accept any sequence of text by first converting it into characters or bytes. This is not merely an emergency fallback for unknown words. It is the foundational representation for every input.

Unlike a word dictionary, a byte- or character-level vocabulary does not decide in advance which complete strings are meaningful. Every input has a valid representation, including words absent from training, technical jargon, malformed characters, and previously unseen combinations of known pieces. There is no point at which an arbitrary sequence triggers an out-of-vocabulary failure.

The practical advantage is that the model can learn two different things at this level:

- **Surface structure**, such as character n-grams, recurring substrings, and affix-like patterns.
- **Compositional structure**, such as the way those pieces combine into larger units.

A learned component extractor operates over the byte or character sequence and identifies recurring or predictive spans. These spans need not correspond to a fixed dictionary entry. They can behave like morphological roots, affixes, or other reusable sub-word structures. Importantly, the extractor is trained jointly with downstream representation learning rather than being frozen in advance as a brittle segmentation table.

BPE can still be useful as a compression or caching layer because it reduces the number of symbols that must be processed. However, it should not be treated as the sole semantic unit system. Its tokens can be retained as convenience views of the underlying bytes, while the model continues to preserve access to the original character sequence. This prevents statistical merge boundaries from becoming irreversible linguistic decisions.

The key design rule is simple:

> Every compressed token must remain reconstructible from universal surface units, and no merge boundary should be assumed to be a genuine morphological boundary.

This preserves BPE’s efficiency without allowing its linguistically blind compression objective to define the model’s entire view of language.

## 2. Compose representations instead of retrieving them

The second stage turns the universal sequence into continuous representations through composition.

For each input, the model produces a sequence of component vectors. A component may represent a character, a byte pattern, a character n-gram, or a learned root- or affix-like segment. These vectors are not attached to a permanent list of known words. Instead, their meanings are inferred from how they participate in different contexts.

The encoder then aggregates the component representations hierarchically. Nearby or overlapping pieces contribute to a larger lexical representation; the resulting lexical representations contribute to a sentence-level representation. Because every input begins with characters or bytes, this aggregation remains possible for unseen neologisms, rare terminology, and typographical errors.

For example, the same character sequence can be interpreted differently depending on its composition. A recurring root-like segment may carry much of the meaning of one term, while an affix-like segment changes its grammatical or syntactic behavior. A character n-gram can capture local evidence that would otherwise be lost if the sequence were rejected as an unknown word. The sentence-level encoder can further combine these pieces into a representation that reflects how the unfamiliar word behaves in context.

This differs from static lookup in two fundamental ways.

First, representation is continuous rather than categorical. The model does not select one row from a word table; it constructs a vector from learned components. Second, generalization does not depend on having previously observed the complete word. A novel sequence can be represented because its smaller constituents and their composition rules have already been learned.

The hierarchy produced during this process is also the bridge to the geometric component. The encoder has implicitly identified a layered structure:

- bytes and characters at the lowest level;
- reusable sub-word components above them;
- words or other lexical units above those components;
- sentences and broader conceptual groupings at higher levels.

These levels should not be embedded as if they were merely points on a flat plane. Their branching relationships require a geometry that can accommodate them.

## 3. Embed the hierarchy in hyperbolic space

The final mechanism places the learned hierarchy into a non-Euclidean manifold with constant negative curvature.

Hyperbolic space is especially well matched to tree-like structures because its available volume expands exponentially as distance from the origin increases. That property mirrors the way linguistic and conceptual relationships branch: each level can introduce many distinctions without forcing all of them into the same crowded region.

The model uses this geometry in two complementary ways.

**Radial position represents abstraction depth.** Components that belong to lower-level surface structure remain closer to the center, while progressively broader lexical and conceptual groupings are placed at larger radii. In this arrangement, distance from the origin becomes meaningful rather than arbitrary. A rare technical term can occupy a fine-grained peripheral region without pushing structurally related concepts away from one another.

**Branching position represents distinction.** Related components are placed near one another within a branch, while unrelated branches are allowed to separate naturally. The hyperbolic geometry avoids the structural distortion that appears when many independently branching concepts must share a fixed-volume Euclidean embedding.

During training, the task objective therefore shapes both kinds of structure. The compositional encoder learns which surface pieces matter and how they combine; the hyperbolic embedding learns where those components and their parent abstractions should lie. These are not separate optimizations with an arbitrary interface. The component hierarchy supplies the relations used by the geometric embedding, and the geometric embedding supplies the space in which the hierarchy is most naturally expressed.

## Putting the mechanism together

The complete pipeline can be implemented as a sequence of explicit transformations:

1. **Universalize:** Convert the input text into a sequence of bytes or characters.
2. **Expose structure:** Run a learned component detector over that sequence to identify characters, n-grams, roots, affixes, and other predictive spans.
3. **Compose:** Aggregate overlapping and adjacent component vectors into lexical and sentence-level vectors.
4. **Organize hierarchically:** Associate the learned components and their broader groupings with a tree-like structure.
5. **Embed geometrically:** Map the hierarchy into hyperbolic space, using radial depth for abstraction level and branch placement for semantic and structural distinction.
6. **Preserve reversibility:** Where BPE is used to compress processing, retain the underlying byte or character sequence so statistical merges never permanently replace the original structure.

The output is both universal and structured. Any sequence can enter the model, but it does not enter as an isolated table lookup. It is interpreted through learned compositional parts and placed within a geometry capable of expressing its hierarchical relationships.

## Why the combination works

Each mechanism addresses a different limitation of the others.

Universal byte or character representations guarantee coverage, but alone they say little about meaning. Dynamic composition gives those universal symbols learned roles, but without an appropriate geometry it can still distort branching relationships. Hyperbolic embedding preserves that hierarchy, but it becomes much more useful when the model supplies it with genuine compositional structure rather than arbitrary BPE fragments.

The result is an encoder designed around a single principle: **represent unfamiliar text in the same way as familiar text—through reusable components—and arrange those components in a geometry that reflects their hierarchical nature.**

This removes hard out-of-vocabulary boundaries, avoids treating greedy statistical merges as linguistic truth, and gives the model a continuous space in which depth and branching can carry real structural information. Instead of choosing between a closed dictionary and blind sub-word fragmentation, the approach combines universal coverage, learned composition, and geometry into one continuous encoding process.