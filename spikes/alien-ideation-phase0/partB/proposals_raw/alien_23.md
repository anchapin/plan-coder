<think>
We need craft about two pages markdown. Only info atoms, no invented names/datasets/numbers. Need unify. Problem generated text factual attribution plus code execution debugging. A closed-loop verifiable generation methodology: parse outputs into atomic claims after coref, evidence mapping, factuality evaluation; execution environment for code as verifier/debugger. Need be careful external evidence verification perhaps generated text all domains, code artifacts execution.

Step by step:
1 ingest generated output + provenance/context
2 coreference resolution entities persistent
3 claim decomposition atomic self-contained, decontextualize
4 independent evidence verification, exact citations, metrics/localize hallucinations
5 executable components route through deterministic env, tests/traces/state, feedback to model iterative repair
6 regenerate/reassess perhaps coordinated loop, terminate upon pass.
Could mention generated text in code? The atoms naturally incorporate all. Maybe "verification-grounded generation loop" as contribution but avoid specific method names? Method names prohibited specific likely can describe approach. Title maybe. Ensure factual claims from prose and code. Evidence verification for claims perhaps external evidence; code execution validates behavior. Attribution exact source citations.

Need use only atoms. Don't overclaim capabilities. Technical blog suitable. Two pages perhaps 1200 words. Structure clear. Explain interactions. "Compiler, interpreter, formal solver" deterministic. "unit test failures" included. "state discrepancies". "functional correctness". "syntax/logical flaws."

Potential issue external evidence and deterministic environment distinction. The approach treats outputs as artifacts with claim graph and executable contracts. Coreference before atomization avoids wrong identity and pronoun ambiguity. Entity grounding perhaps multimodal domains from atom but only use info. "textual or multimodal domains" allowed. Could say optional modality mention? Need use only info. Fine.

Metrics precise factuality scores. Don't invent formula but could define set-level score as validated atoms/total, but atom says calculate rigorous scores. Is formula an invention? Generic derived. Better say aggregate atom-level outcomes into factuality score, exact citations. "unsupported atom" possibly concept not exact but implied. We can use.

Explain distinction factual correctness vs execution. Closed loop can repair. Generated text perhaps code + claims. If prose claim fails evidence, retrieve evidence? "independently verifying against external evidence" doesn't necessarily retrieval. Use evidence store/retrieval? External evidence means gather. Could say verifier checks each against available external evidence and source records. No invented specifics.

Need answer plain markdown no code block.
</think>
# From Fluent Generation to Verifiable, Self-Repairing Outputs

Generative language models can produce text that appears coherent, well attributed, and functionally plausible. Yet fluency hides two different sources of unreliability. Long-form outputs may contain unsupported claims whose errors are obscured by narrative context, while generated programs may look correct despite failing when executed. Holistic judgment does not reveal either problem clearly: it cannot isolate the faulty sentence, identify the incorrect entity reference, or pinpoint the specific behavior that breaks.

A unified solution is to treat generation as a **closed-loop verification and repair process**. Rather than returning a response as an indivisible artifact, the system decomposes it into verifiable units, grounds those units in explicit entities, checks them against external evidence, and—where behavior can be executed—tests them in a deterministic environment. Failures are converted into structured feedback and returned to the generator for another iteration.

This methodology combines three mechanisms that are often used independently:

- **Atomic claim decomposition** makes factual evaluation local and reproducible.
- **Coreference resolution** grounds claims in persistent entities before they are verified.
- **Deterministic execution feedback** turns code generation into an empirical debugging loop.

Together, they establish a common principle: every nontrivial output should be represented in a form that can be independently checked.

## The Problem: Correctness Is Hidden Inside Context

Consider a generated technical explanation that cites several sources, refers back to earlier objects with pronouns, and includes an implementation. Evaluating the explanation as a whole produces an intuitive but imprecise judgment. Is it factually accurate? Are its citations correct? Does the code actually work? A single verdict cannot answer these questions.

The difficulty is compounded by linguistic ambiguity. A sentence such as “The latter approach requires additional storage” may be perfectly meaningful in its original context but impossible to verify in isolation because “the latter approach” does not identify an entity. If verification proceeds without resolving that reference, the checker may search for the wrong concept or mark the claim unsupported for the wrong reason.

Generated code presents the corresponding problem in a different domain. Surface-level inspection may suggest that a function is correct, but only execution can expose a syntax error, a failed test, or a discrepancy between expected and observed state. Natural-language self-criticism is less reliable than a traceback because the generator does not directly observe the program’s runtime behavior.

The common failure mode is therefore the same: **the final artifact is evaluated before its internal commitments have been made explicit**. Factual commitments are buried in discourse, while behavioral commitments are buried in code.

## The Approach: Decompose, Ground, Verify, Repair

The methodology applies a staged verification pipeline to generated artifacts.

### 1. Decompose the output into atomic claims

The generated text is first divided into self-contained, atomic claims. Each claim should express one checkable proposition and contain all context required to interpret it. Narrative structure is removed from the verification unit, but the meaning of the original statement is preserved.

This decomposition changes the unit of analysis. Instead of asking whether an entire response is factual, the system asks whether each individual claim is supported by evidence. Because each unit is smaller and more focused, a failure can be localized precisely: the system knows which claim is unsupported rather than merely knowing that the response contains an error.

Atomic decomposition also makes attribution explicit. Each claim can be linked to the exact external evidence that supports it, producing a claim-to-source map. Claims without adequate support become clearly identifiable defects. Aggregating the verification outcomes of the atomic units yields a factuality score that is reproducible rather than influenced by narrative noise.

### 2. Resolve coreference and consolidate entities

Atomicity is not enough if the extracted claims still contain unresolved references. The pipeline therefore performs coreference resolution before finalizing each claim.

Pronouns and simplified noun phrases are linked to their antecedent entities. Scattered mentions of the same entity are consolidated into a persistent representation, while distinct entities remain separate. This step is essential for transforming a context-dependent sentence into a standalone claim.

For example, an expression that originally relies on an earlier noun phrase must be rewritten around the resolved entity before verification. The result is not merely a grammatical sentence; it is a claim about a specific, unambiguous target.

Coreference resolution therefore provides the structural bridge between discourse and verification. It enables the fact-checking component to reason over the same entities that the generator discussed, preventing errors caused by accidentally checking the wrong referent. It also supports longer outputs: once mentions are consolidated, information can be tracked across the full narrative rather than remaining locked inside local sentences.

### 3. Independently verify each grounded claim

Each de-contextualized claim is checked against external evidence. Verification proceeds at the level of the individual atom, so the outcome is binary or otherwise precisely tied to that unit rather than to the overall tone of the response.

The evidence link is retained explicitly. This produces two complementary outputs:

1. **Localized defect information:** the exact claim that failed verification.
2. **Attribution information:** the external sources associated with the supported claims.

The verifier can therefore distinguish among a correct claim with a valid citation, a correct claim with missing attribution, and an unsupported claim. These distinctions matter because holistic evaluation often collapses them into a single score.

This stage also provides targeted feedback for regeneration. The model does not need to receive a generic instruction to “improve factuality.” It can be shown that one specific claim refers to the wrong entity or is not supported by the attached evidence.

### 4. Execute code in a deterministic environment

For generated code, verification additionally uses a compiler, interpreter, or formal solver. The code is placed inside a deterministic execution environment, where its behavior is observed through artifacts such as:

- Runtime tracebacks
- Unit-test failures
- State discrepancies

This environment supplies empirical feedback that cannot be obtained reliably from visual inspection of the source. A traceback localizes a failure more concretely than a natural-language guess, and a state discrepancy identifies behavior that differs from the intended result.

The execution environment acts as an external judge and as a source of diagnostic feedback. The observed errors are automatically translated into prompts that describe what failed and where, allowing the language model to revise the implementation.

### 5. Feed failures back into the generator

The final stage closes the loop. Verification results are not merely reported to the user; they are returned to the generator as structured diagnostic context.

For factual content, feedback can identify an unsupported atomic claim, its resolved entity, and the evidence that failed to support it. For executable content, feedback can include the relevant traceback, failed test, or observed state mismatch. The model then regenerates or repairs the affected portion and sends the revised artifact through the same verification pipeline.

The process repeats until the generated units pass their applicable checks or no further repair is possible. In this sense, generation is no longer a one-shot operation. It becomes an iterative sequence of proposal, observation, diagnosis, and revision.

## Why the Components Work Together

The three mechanisms solve complementary parts of the same problem.

**Atomic decomposition defines the unit of verification.** It converts broad judgments about a response into claims that can be independently checked and repaired.

**Coreference resolution makes those units well-defined.** Without entity grounding, a standalone claim may be linguistically complete but semantically ambiguous. Resolution ensures that every verification target refers to the intended entity.

**Deterministic execution supplies behavioral ground truth.** Prose claims are evaluated against external evidence, while executable claims are also evaluated against observed runtime behavior. Both forms of evidence are more reliable than the generator’s own confidence or a holistic reviewer’s impression.

The interaction is especially important during repair. A factual error and an execution error may have different causes, but both can be expressed as feedback over a stable internal representation. An atom that fails because its entity was incorrectly resolved can be repaired at the entity level. A program that fails because a runtime state differs from the intended state can be repaired using the concrete discrepancy. In both cases, the system receives a localized signal rather than being asked to diagnose the entire artifact implicitly.

This architecture also supports outputs that mix explanatory prose, citations, and code. The same entity graph can ground claims across modalities, while the same feedback loop can route defects either toward factual revision or toward code repair. The result is not guaranteed by any single component alone; it emerges from the combination of explicit claims, grounded entities, independent evidence, and executable feedback.

## Verification as Part of Generation

The central methodological shift is to move verification inside the generative pipeline.

Fluency remains the generator’s responsibility, but correctness is delegated to mechanisms that can inspect the output more directly than the model can. Claims are exposed as atomic propositions, references are resolved into persistent entities, evidence is attached at the proposition level, and code is tested in a deterministic environment. Failures then become machine-actionable feedback.

Under this approach, a generated artifact is successful only when its internal claims are independently supportable and its executable behavior is functionally correct. The result is a more coherent research contribution than factuality checking or code testing in isolation: a unified closed-loop system that can locate errors, explain their causes, repair them, and verify the repaired output again.