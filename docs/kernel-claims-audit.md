# Kernel claims audit (2026-11-29)

A local kernel at the `0.1.0` source (`0fd51fe`), Postgres from the published `e4ed8e2` image, loaded with three things: the vocabulary packs (installed by the kernel itself), our experiment register and a few trials (`trials/experiment-registry`), the bundled order-to-cash demo (`kk demo --load`: an event log and a BPMN model), and a scan of the MetaSoar repository (`kk scan --repo`, the self-encoder: 140 files). The interview demo failed on a volume permission and was not loaded. It is a single run on a small mix, not a survey.

## What is in it

| | Claims | Subjects | Predicates |
| --- | --- | --- | --- |
| pack-loader (the vocabularies, as claims) | 1,475 | 342 | 23 |
| self-encoder (repository scan) | 1,037 | 514 | 5 |
| experiment register and trials (ours) | 183 | 36 | 5 and 2 (two agents) |
| event-log and BPMN encoders (order-to-cash) | 129 | 22 | 4 and 5 (two agents) |
| the kernel's own, and one agent | 34 | 34 | 3 |
| **all** | **2,858** | **937** | **34** |

Excluding the vocabulary loader, 1,383 claims about the data.

## What the claims are

- **91% are fields of a record:** 1,263 of the 1,383 data claims use `isPartOf` (513), `label` (398), `title` (168), `type` (124), `description` (60). The repository scan is almost all structure: a heading or file `isPartOf` its document, with a label.
- **Belief carries almost nothing:** 2,819 of all 2,858 claims, and all but 37 of the 1,383 data claims, have belief 0.5, the default. 97% of claims are `deterministic`.
- **The heavier machinery is barely used:** 8 claims have a verification, none has a derivation, and only 2 of 2,858 claim references carry a quote (the rest point to an artifact and a span). Nothing was superseded or retracted: all 2,858 are `normal`.
- **Size is not the problem:** the claim table is 2.3 MB, references 0.6 MB, change sets 1.8 MB (228 change sets, 218 applied; the others are our early invalid and review-pending ones).

## What it does and does not show

- In **structured ingestion** (a repository, a log, a model, a register), claims are mostly records broken into fields. The kernel's distinctive parts (belief from competing evidence, verification by another method, derivation, quoted sources, supersession) apply to a small fraction.
- It says nothing about the **agent-memory use** (`remember`, decisions, briefings), where each claim is a sentence with a quote and belief, which is the case the kernel's guarantees were built for. That use was not loaded here, so this audit cannot say the claim model is wrong for it.
- Cost shows up as friction, not bytes: every field is a claim that must use a known vocabulary term (our `skos:note` was rejected), pass validation and appear in change sets and review views.
- Not measured: how often claims are read by recall, a briefing or a person. That needs usage logs the kernel does not keep.

## Proposal, for the owner to weigh

Records versus assertions. A structured record (a register row, a trial, a policy manifest, a case, a document's structure) is stored as one content-addressed document with a schema, and the kernel indexes it for search. Only facts that need provenance, belief, review or supersession become claims: a status, a verdict, a measurement, a decision, a quoted statement. For our own registry that would be about three claims per experiment, not five; for a repository scan it would be a document per file and a claim only where something asserts a relation worth tracing.

Questions to answer before changing anything: which claims are ever read (add counters to recall and briefings); whether the SHACL and vocabulary gating should apply to record fields or only to assertions; what the review lane and the desktop should show (assertions, with records one click away); and how this squares with the kernel's invariants (attribution and "nothing deleted" hold for documents too, since they are artifacts).
