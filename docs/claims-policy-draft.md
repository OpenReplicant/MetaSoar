# What a claim is for, and how to keep claims from growing unmanageable (draft)

Drafted 2026-11-29 after `docs/kernel-claims-audit.md`. For the owner to edit. It is a proposal for the Knowledge Kernel's conventions, written from our own use of it; nothing here has been changed in the kernel, and the one workload the kernel was built for (agent memory) has not been audited.

## 1. The problem in one paragraph

The kernel ingests everything through one path, and the path's only record type is the claim. That is good for audit (one write path, one validator, one trail) and bad for volume and meaning: in our run 91% of the data claims were fields of a record (a heading is part of a document; a file has a label), 97% sat at the default belief, and the machinery that makes claims worth having (belief from competing evidence, verification by another method, derivation, a quoted source, supersession) touched under 3% of them. The question is not whether to keep claims, but which things deserve to be one.

## 2. What a claim is

**A claim is a statement that someone could be wrong about, kept with who said it, what it rests on, whether it still holds, and what has been done to check it.** Minimum content:

- the statement (subject, predicate, object);
- **who** (the agent or person, and the run);
- **on what** (a reference into a stored source, with a quote where the statement came from prose);
- **status over time**: current, superseded (by what), retracted, never silently edited;
- **scope**: who may see it.

Optional, and only when there is something to put there: **belief** (from corroboration or contradiction), **verification** (by a method that is not its producer), **derivation** (the claims it was inferred from), **review** (a person's decision).

## 3. What claims let us know, and avoid

| We can know | Because the claim keeps | Example here |
| --- | --- | --- |
| who said it, and what it rests on | attribution and a reference | "the owner approved the merge" traces to a message, not to a summary |
| whether it is still true | supersession, never overwrite | a project's status changes; the old value stays, marked replaced |
| whether sources agree | corroboration and contradiction | two interviews disagree about who approves a purchase |
| what depends on it | derivation links | a conclusion drops in belief when a premise is retracted |
| what a person approved | the review lane | a promotion of a System 1 policy has a named approver |
| what a viewer may see | scope | a client's data stays in the client's scope |

| We avoid | By |
| --- | --- |
| acting on an unsourced or self-asserted memory | every briefing line carries its attribution |
| a model's output entering the record unreviewed | proposals go to a lane a person decides |
| a method checking its own output | the kernel refuses a verification by the producer |
| silent overwrites and lost history | nothing is deleted |
| re-deciding what was already decided | a decision is a claim that can be recalled and cited |

## 4. The claim test

Make a statement a claim only if **at least one** of these holds:
1. **It could be false or disputed**, so provenance matters ("who says so?").
2. **It changes over time and the history matters** ("is it still true? what was it before?").
3. **A person must approve it**, or another method must check it, before it counts.
4. **Other claims or decisions are derived from it**, or it will be cited in an answer.
5. **Its visibility must differ** from its neighbours'.

If none holds, it is not a claim. The quick form: *would anyone ever ask who says so, how sure, is it still true, or who approved it?* If never, it is a field of a record, or an index entry.

## 5. Four tiers

| Tier | What | Properties | Example |
| --- | --- | --- | --- |
| 0 Artifact | the raw source, content-addressed | immutable, hashed, attributed | the CSV, the transcript, the repo file |
| 1 Record | a structured document with a schema, derived deterministically from an artifact or written by an agent | attributed, hashed, searchable, **no belief** | an experiment row; a document's structure; a BPMN model; a System 1 case |
| 2 Claim | an assertion, per section 2 | provenance, status over time, scope, optional belief | "worker finished and its judge failed"; an extracted statement from an interview; a verdict; a decision |
| 3 Assessment | belief, verification, derivation, review on a claim | the checks | corroboration count; a verifier's verdict; the approver |

**Capture uniformly, promote selectively.** Everything lands as an artifact through the one write path. A deterministic encoder produces records. Claims come from: statements extracted from prose or made by an agent or person; status changes, verdicts and decisions; measurements that feed a gate or KPI (value, method, commit); and relations that a traversal needs as edges.

**Lazy promotion.** A record's field becomes a claim the first time it is cited in an answer, contradicted by another source, put up for review, or used by a derivation. The claim references the record and field by pointer, so the invariants still hold and nothing is lost by waiting.

## 6. What changes about ingestion

The uniform pipeline stays: one write path, one validator, one audit trail is a strength. What changes is that a module declares which tier it produces.

- **A new operation, `add_record`** (proposal), alongside `add_claim`: a schema-typed, content-addressed document, attributed and scoped, validated against a schema instead of vocabulary terms, indexed for search, never scored.
- **A manifest field** (proposal): `produces` names the tier per output, so `catalog` and review can tell a module that emits records from one that emits assertions.
- **Per source:**

| Source | Records | Claims |
| --- | --- | --- |
| Repository scan (self-encoder) | one per file with its structure (headings, sections) | requirements and dependencies; a relation someone traverses |
| Event log | the events | aggregated observations, discrepancies against the model |
| BPMN model | the model | the flow edges the conformance check compares |
| Vocabulary packs | the vocabulary as a record | none; the kernel resolves terms from the record |
| Interviews, chats, agent `remember` | the transcript (an artifact) | each extracted statement, with its quote: the core use |
| Experiment register | each row | status, verdict, decision |
| Trials and System 1 cases | the per-item file and the case lines | the verdict, and measurements that gate a promotion |

## 7. Keeping the number from growing unmanageable

1. **A budget per module and source** (proposal: `claims_budget` in the manifest, such as claims per kilobyte of source). Going over sends the change set to review instead of applying it.
2. **A lint for field-like claims**: warn when more than half of a module's claims use `label`, `title`, `description`, `type`, `isPartOf` or similar. The audit's SQL becomes a CI check with a threshold.
3. **Belief only where it means something**: null when there is one source and no verifier, not 0.5.
4. **Usage counters**: reads by recall, briefings, citations and reviews per claim. A claim unused for a stated period goes **cold**: still immutable and retrievable by id, no longer in the hot recall index. Never deleted. (This is Hermes's curator idea, applied to claims.)
5. **Roll-ups**: a derived conclusion can stand in recall for the many claims beneath it, which stay as its derivation.
6. **Duplicates**: the kernel already keys a statement; add near-duplicate collapse for extracted prose.
7. **A periodic audit** (the same queries as `docs/kernel-claims-audit.md`) with thresholds, so growth is seen early.

## 8. What I would change first, small and reversible

1. **Vocabulary packs become records.** 1,475 of 2,858 claims in our run (52%).
2. **The repository scan emits document records**, with claims only for dependencies and requirements.
3. **Belief defaults to null**, not 0.5.
4. **Put the audit in CI** with a field-like threshold.
5. **Add usage counters** to recall and briefings, so the next audit can say which claims are read.

Estimate on the audited mix, not a measurement: the 1,383 data claims included 120 that are not field-like (measurements, relations, flow edges), plus our own status and verdict claims; after changes 1 and 2 the total would be about 200 claims instead of 2,858.

## 9. The audit's predicates, classified

| Predicate | Count (data claims) | Tier under this policy |
| --- | --- | --- |
| `isPartOf` | 513 | record (document structure) |
| `label` | 398 | record field |
| `title` | 168 | record field |
| `type` | 124 | record field, except `status:` and `verdict:` values, which are claims |
| `description` | 60 | record field |
| `hasSimpleResult` | 52 | claim (measurement, gates conformance) |
| `used` | 20 | claim (provenance of a run) |
| `has_nextFlowNode` | 20 | claim (an edge the conformance check compares) |
| `has_container`, `has_resource` | 22 | claim if traversed, else record |
| `softwareRequirements`, `maxValue` | 6 | claim |

## 10. Open questions

- **The memory workload.** Agent memory (`remember`, decisions, briefings) is where claims fit best, and it was not loaded. Audit it before generalising.
- **Does it hurt recall?** The kernel has its own evaluations (`eval/scifact`, `eval/longmemeval`, belief and validator suites). Run them before and after a change; a change that lowers recall quality is rejected.
- **Which checks apply to records:** a schema, not vocabulary terms. Attribution and "nothing deleted" hold, because a record is stored as an artifact.
- **What review and the desktop show:** assertions first, with records one click away.
- **Migration:** existing claims become records by a deterministic job, each keeping its reference, so nothing is lost; claims promoted lazily after that.
- **Whether `add_record` belongs in the kernel's frozen v0 schema** or in a module. The audit suggests the former; the owner decides, since v0 is frozen.
