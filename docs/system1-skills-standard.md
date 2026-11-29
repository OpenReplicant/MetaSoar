# System 1 Skills: a small standard (draft v0)

Drafted 2026-11-29. It firms up `docs/system1-skills.md` (the research spec, M-19 to M-24) into something a second skill and a second harness could follow. It is a draft: nothing here is frozen until a second skill from another domain has been written against it. The schema is `docs/system1/system1.schema.json`; the reference implementation is `trials/system1` (manifest check, runner, the `pm-manager` skill, tests).

## 1. What it is

An **Agent Skill** (a folder with `SKILL.md`) that may also carry what a harness needs to *act without asking a model* when it can, and to *learn from what happened*: policies, observers, cases, tests, KPIs. A harness that knows nothing of this still loads the skill from `SKILL.md` and ignores the other files. The model-reads-instructions path (System 2) is the fallback and stays the source of truth for intent.

Principles:
1. **Files first.** Everything works from a folder in a git repository. The Knowledge Kernel (section 9) adds indexing, provenance, review and graph traversal; it is never required.
2. **Superset, not fork.** A skill may carry fields a given backend or harness does not use. Unused fields are allowed; a backend declares which fields it reads, and `check` can say which fields nothing uses.
3. **Nothing hard-coded to one environment.** State comes in through a mapping; rewards and KPIs bind to an environment's metrics by name.
4. **A policy runs only once a judge has said it may.** Status changes need a verdict (section 8).
5. **Every optimisable thing is named.** The markdown is one point among several (section 7).

## 2. Folder

```
<skill>/
  SKILL.md              Agent Skills entry point: the slow path. Required.
  system1.yaml          the manifest. Required to be a System 1 skill.
  parts/                optional: SKILL.md split into parts the model loads on demand (section 5)
  observers/            one folder per observer: question.yaml, adapters/, code
  scripts/              policy executables ("do")
  cases/                the record of decisions: one folder per policy, plus _fallback/ (section 6)
  episodes/             raw transcripts the skill was used in, with outcomes (section 6a)
  datasets/             golden.jsonl: hand-checked evaluation cases (section 6a)
  usage.json            counters the harness keeps (section 6a)
  tests/                state in, expected decision out (section 10)
  references/ assets/   as in Agent Skills
```

## 3. The manifest, in two layers

**Required core** (a skill that has only this is valid and runs):

```yaml
system1: v0
name: pm-manager
version: 0.1.0
observers:
  <name>: {run: observers/x.py, input: [message]}          # or question: (section 4)
policies:
  <name>:
    when: {observer: <name>, match: <label>, min_confidence: 0.9}
    do: scripts/y.py
    status: proposed | active | retired
fallback: model
```

**Optional fields**, each with a default of "absent":

| Field | What it carries | Section |
| --- | --- | --- |
| `map` | how an environment's observation becomes the skill's `state`, and its output becomes the environment's actions | 4 |
| `observers.*.question`, `adapters`, `uses` | the typed question and one adapter per backend | 4 |
| `parts` | what `SKILL.md` was split into and when each part loads | 5 |
| `activation` | triggers, non-triggers and confusable skills for the router; the library's `router.yaml` | 5b |
| `relations` | typed edges to other skills | 5 |
| `policies.*.contract` | `trigger`, `input_schema`, `output_schema`, `preconditions`, `postconditions`, `effects`, `check` | 3.1 |
| `policies.*.evidence` | the evidence level reached | 8 |
| `kpis` | metrics, targets and gates; reward binding | 7 |
| `optimize` | what may be tuned, with bounds | 7 |
| `guards` | repetition guard, effect allowlist, confidence floor | 8 |
| `calibration` | confidence against measured precision | 8 |
| `lineage` | parent version, change reason, registry experiment and verdict ids | 8 |
| `data` | privacy, source-model terms, retention, split rule | 6 |
| `limits` | size caps an optimiser must respect | 6a |

### 3.1 The policy contract

Taken from what the compilation papers converged on (section 11): a policy says when it applies, what it needs and what it does.

```yaml
contract:
  trigger: "a worker reports it finished; the report is not from a judge"
  input_schema:  {type: object, required: [worker], properties: {worker: {type: string}}}
  output_schema: {type: object, properties: {calls: {type: array}}}
  preconditions: ["the worker is in the portfolio"]
  postconditions: ["a worker of kind judge was started on the same project"]
  effects: [{tool: pm_worker_start, risk: write}]     # everything the policy may call
  check: tests/judge_finished.json                    # an executable or test vector that decides the postconditions
```

`effects` is also the allowlist: the runner refuses a call outside it.

## 4. Observers and typed questions

An observer turns state into `(match, confidence)` pairs plus the features it used. The common shape is the **typed question**, as in decision models (`docs/typed-questions.md`): a state, a question of a type (`choice`, `yesno`, `score`), the allowed answers, and a probability for each.

```yaml
observers:
  event-kind:
    question:
      type: choice
      text: "What kind of event is this?"
      options: {worker_finished: "...", needs_input: "...", quiet_event: "..."}
      instructions: "Answer with the option that fits."
      examples: {from: cases/_fallback/, select: nearest, k: 4}   # in-context examples, from the cases
    adapters:
      jev:       adapters/jev.yaml        # POST /v1/systemone: state, typed questions, probabilities
      plain-llm: adapters/plain-llm.yaml  # the next-token read over the options' tokens
      rules:     observers/event_signal.py
    uses: {jev: [text, options, instructions, examples], plain-llm: [text, options, examples], rules: []}
```

Cross-compatibility is the point: a rules observer, a nearest-case observer, a tabular model, a plain model's read and a trained decision model all return the same typed answer, so one can replace another with the policies untouched. Fields a backend does not read are ignored.

**In-context examples now, weights later.** `examples` selects cases by a stated rule and a count, so a skill improves from its own record with no training. The same case files are the training set when a model is fine-tuned (section 6).

**Mapping.** `map.in` says where each state field comes from in an environment's observation (a path, or a small expression); `map.out` says how a policy's `calls` become that environment's actions. manager-env, for example: observation `message` to `state.message`, a `pm_portfolio` read to `state.portfolio`. Changing environment changes the mapping only.

## 5. Parts and relations: loading only what the operation needs

A long `SKILL.md` costs context on every use. Work on skill libraries points the same way: split the skill into typed parts, always load a small core, and load a part when the operation needs it (section 11: SkillReducer, SkillPager, SkillSmith, SkillCAT).

```yaml
parts:
  core:   {file: SKILL.md, load: always, budget_tokens: 600}
  worker-events: {file: parts/worker-events.md, kind: procedure, load_when: {observer: event-signal, match: any}, requires: [core]}
  decisions:     {file: parts/decisions.md,     kind: policy,    load_when: {tool_called: pm_decision_open}}
  examples:      {file: parts/examples.md,      kind: example,   load: on_request}
relations:
  - {from: pm-manager, to: pm-worker-judge, type: depends_on, reason: "starts a judge on every finished worker"}
```

- Part `kind` is one of `procedure`, `policy`, `example`, `background`, `reference`: the typed nodes of SkillPager and the core versus on-demand split of SkillReducer.
- `load_when` names a condition over observer output, a tool about to be called, or the model's own request (`load: on_request`, served by a `show-part` tool).
- `relations` use SkillDAG's edge types: `depends_on`, `specializes`, `composes_with`, `similar_to`, `conflicts_with`, each with a reason. Invariants checked at load: no cycle in `depends_on` and `specializes`; no `conflicts_with` beside a positive edge between the same pair; every `depends_on` target exists.

## 5b. Activation: choosing which skill, part or policy

Three decisions have the same shape: which **skill** to activate for a task, which **part** of it to load (section 5), and which **policy** inside it fires (section 4). Each is a typed `choice` question over a closed set plus `none`, so one observer interface, one calibration method and one case format cover all three. Activation of a skill is therefore not a separate mechanism: it is a System 1 decision over the skills available.

Today the usual mechanism is the model reading every skill's name and description. A router replaces that read when it is confident, and hands it back when it is not. The extra routing call that the progressive-disclosure report measured (about 15% more latency in its example) is what a calibrated router avoids.

**Per skill**, beside the description, in `system1.yaml`:

```yaml
activation:
  triggers:     ["worker finished", "needs a decision from the person"]    # example tasks that should activate it
  non_triggers: ["write documentation", "review a pull request"]           # near misses that should not
  confusable_with: [pm-worker-judge]                                       # also expressed as a similar_to or conflicts_with relation
```

**Per library**, a `router.yaml` in the skills directory (schema: `docs/system1/router.schema.json`):

```yaml
router: v0
observer:
  question: {type: choice, text: "Which skills apply to this task?", options_from: skills/*/SKILL.md#description, allow_none: true}
  adapters:
    bm25:     adapters/bm25.yaml          # the cold start: retrieval over descriptions (the kernel's recall is one filler)
    plain-llm: adapters/plain-llm.yaml    # next-token read over the shortlisted ids
    decision-model: adapters/jev.yaml     # a trained or in-context decision model
  examples: {from: cases/activation/, select: nearest, k: 6}
select: {mode: top_k, k: 2, min_confidence: 0.6, min_margin: 0.15}
on_low_confidence: shortlist_to_model     # shortlist_to_model | load_cores | load_none
budget: {max_skills: 3, max_tokens: 4000}
levels: [skill, part, policy]             # which decisions this router makes; a hierarchy for large libraries uses capability groups first
kpis:
  activation_top1:  {metric: env.activation_top1,  target: ">= 0.9", gate: {promote: ">= 0.9 over 50 cases"}}
  activation_topk:  {metric: env.activation_topk,  target: ">= 0.97"}
  tokens_loaded:    {metric: runner.tokens_loaded, direction: down}
  wrong_activation: {metric: env.wrong_activation, direction: down}      # a skill loaded that was not used or misled
```

**Activation cases** (`cases/activation/cases.jsonl`), in the same schema as section 6:

```json
{"id": "...", "task": "...", "candidates": {"pm-manager": 0.91, "pm-worker-judge": 0.06, "none": 0.03},
 "chosen": ["pm-manager"], "source": "router|model",
 "outcome": {"used": true, "success": true, "tokens": 640, "reward": 1.0}}
```

Recorded for every activation, including the ones the model made after a low-confidence hand-off, so the model's choices become the router's training set. Negatives (a skill loaded and unused, or a skill that was needed and missed) are kept and weighted.

**Tests** (`tests/activation/*.json`): `{"task": "...", "expect": {"activate": ["pm-manager"], "not": ["pm-worker-judge"]}}` or `{"expect": {"none": true}}`, run offline against the router. Confusable pairs get a vector each way.

**Cautions**
- **The costs are asymmetric.** A wrong activation spends context and can mislead; a missed one loses the skill. Thresholds come from the calibration table; the fallback on low confidence is the model reading the shortlist, not loading nothing.
- **Cold start is retrieval.** With no cases the router is BM25 or dense retrieval over descriptions. It becomes a classifier as cases accumulate, the same arc as any other policy.
- **A router is a skill too.** It has status, evidence levels and a judge's verdict like any policy; a router that is not `verified` shadows the model's own choice and the two are compared.

## 6. Cases: the record, and the training data

`cases/<policy>/cases.jsonl`, one record per decision, in the training-data schema of `docs/training-data.md`:

```json
{"id": "...", "state": {...}, "features": {...}, "policy": "judge-finished-worker", "confidence": 1.0,
 "calls": [...], "outcome": {"reward": 1.0, "kpis": {"routing": 1}}, "run": "...", "commit": "...", "split": "train"}
```

The runner writes the decision; the environment or judge fills `outcome`. The split is fixed by item, never by row, so a case can't leak into its own test. `data:` states whether cases are private, synthetic or from a source whose terms restrict training use; records marked restricted are never exported as training data.

Raw cases matter in their own right: work on self-generated skills found raw trajectory reuse often beat distilled skills (section 11), so cases are retrievable context, not only a source for compiling policies.

## 6a. Episodes, datasets and usage: what optimisation reads

`cases/` is the record of *decisions*. A skill is also optimised from what happened around those decisions, so the folder keeps the transcripts too. This follows what Hermes Agent's self-evolution pipeline does (read from its repository's README and plan on 2026-11-29; some details from summaries): its optimiser (DSPy GEPA, MIPROv2 as fallback) mutates the text of `SKILL.md` using evaluation data drawn from synthetic cases, mined sessions, or hand-checked golden sets, and gates a candidate on tests, size limits and human review.

- **`episodes/<id>.jsonl`**: one episode per file, in ShareGPT-style messages with tool calls and results (Hermes keeps trajectories in this shape, `trajectory_samples.jsonl` and `failed_trajectories.jsonl`), plus a header line: `{"episode": id, "skill": name, "version": ..., "outcome": {"success": bool, "reward": ..., "kpis": {...}}, "env": ..., "commit": ..., "split": ...}`. Failed episodes are kept, not only successes: the self-evolution benchmark found raw trajectories often beat distilled skills, and failures are what a patch is replayed against (SkillCAT).
- **`datasets/golden.jsonl`**: hand-checked cases the optimiser may not train on. Evaluation sources, in the order of trust: `golden`, `episodes` (mined, scored by the environment's reward, or by a judge where there is none), `synthetic` (model-written, for a cold start; never the only source for a promotion).
- **`usage.json`**: counters kept by the harness, not the author: `use_count`, `last_used_at`, `patch_count`, `last_patched_at`, `created_by` (`human` or `agent`), `state` (`active`, `stale`, `archived`), `pinned`. This is Hermes's curator sidecar in spirit (it keeps `use_count`, `view_count`, `patch_count`, `state`, `pinned` and similar per skill, and archives unused skills after a stale period). A policy or skill with no use for a stated period is demoted to shadow, then archived, never deleted.
- **`limits`** (optional manifest field): size caps an optimiser must respect: `skill_md_bytes` (Hermes caps skills at 15 KB), `description_chars`, `parts_budget_tokens`. A candidate over a limit is rejected before any judge sees it.

Episodes feed three things: `SKILL.md` and part optimisation (a text optimiser's evaluation set), case extraction (each decision in an episode becomes a case with the episode's outcome), and fine-tuning data for a decision model. The `data` block (section 3) governs all three: private, synthetic or restricted-terms episodes are never exported.

## 7. KPIs, rewards and optimisation points

```yaml
kpis:
  routing:       {metric: env.routing,       target: ">= 0.90", where: handled, gate: {promote: ">= 0.90 over 30 cases", demote: "< 0.80"}}
  model_calls:   {metric: runner.fallbacks,  direction: down}
  owner_wait_p50: {metric: env.owner_wait.median_s, direction: down}
reward:
  terms: [{kpi: routing, weight: 1.0}, {kpi: owner_wait_p50, weight: -0.1, scale: 60}]
optimize:
  - {id: threshold.judge-finished-worker, path: policies.judge-finished-worker.when.min_confidence, range: [0.5, 1.0]}
  - {id: skill-text, path: SKILL.md}
  - {id: examples.k, path: observers.event-kind.question.examples.k, range: [0, 12]}
```

- A KPI binds to an environment metric by name (`env.*`), so the same declaration is a judge's measure, an OpenEnv reward term (`reward.terms`) and a gate for promotion.
- `optimize` lists the points an optimiser may change and nothing else, as a Morphogen cell's `change` does. The markdown stays optimisable; it is one entry.
- Cost and latency are KPIs next to accuracy (calls avoided, tokens, p90 milliseconds).

## 8. Lifecycle, evidence and guards

- **Status.** `proposed` (shadow only), `active`, `retired`. Only a judge's pass moves `proposed` to `active`; `retired` is permanent for that version.
- **Evidence level** reached, in order: `parsed` (manifest and contract valid), `tested` (vectors in `tests/` pass), `verified` (postconditions checked on held-out cases), `regression` (rerun after every change). Promotion to `active` needs `verified` and a KPI gate met. Evidence is not proof of correct semantics, and the standard says so.
- **Promotion labels** follow Skill-as-Pseudocode: `auto_promote`, `review`, `reject`, from a score with calibrated thresholds; `review` goes to a person.
- **Calibration.** A table of confidence against measured precision; thresholds are read from it, not guessed.
- **Guards** (the failure modes the papers and our own smoke run found): a *repetition guard* (a policy that fires with identical features more than N times in a row is demoted to shadow; our first run judged every finished judge forever); an *effect allowlist*; a *confidence floor* below which the model decides.
- **Lineage.** `version`, `parent`, `change_reason`, and the registry experiment and verdict ids that justified the status (section 9).
- **Drift.** A shift in input mix, confidence distribution or KPI value beyond a stated band demotes a policy to shadow and records a case.
- **Typed impasses.** When no policy applies, the runner says why (`no_match`, `tie`, `low_confidence`, `conflict`), passes that to the model, and records it as a case: the raw material for the next policy.

## 9. How the Knowledge Kernel helps (optional, never required)

Every kernel feature has a file-only fallback; the kernel earns its place when there are many skills, many cases, several people, or a need to trace why a policy exists.

| File-only | With the kernel |
| --- | --- |
| `system1.yaml` and `parts/` read from disk | an encoder (like `encoder-backstage` or `encoder-morphogen`) turns a skill folder into claims: the skill and its parts (`prov:Plan`, `dcterms:hasPart` / `isPartOf`), relations (SKOS and PROV terms where one exists, a small reviewed `urn:kk:rel:` set where not), policies with status and KPIs (`dqv:value`), each cited to the file by line or JSON pointer |
| part selection by `load_when` rules | the kernel's recall (BM25 with optional dense) over parts and cases, so retrieval across hundreds of skills, with the live graph (Apache AGE) for relation traversal at scale, as SkillDAG and Graph of Skills do |
| `cases/*.jsonl` | claims with the outcome as a measurement, attributed to the run and agent, scoped (private cases stay in a scope), with belief from supporting and refuting outcomes (`cito:supports`, `cito:refutes`) |
| status edited by hand | the registry of `docs/experiment-registry-on-kernel.md`: a promotion is an experiment registered before it runs, a verdict by a verifier that is not the producer, approval in the review lane; `status` becomes a view over those claims |
| the manifest's `lineage` | the kernel's own provenance: nothing deleted, every change a superseding claim |

Nothing here changes the file format: the kernel indexes the files; the files stay the source.

## 10. Tests

`tests/*.json`, each `{"state": ..., "expect": {"policy": "...", "min_confidence": 0.9}}` or `{"state": ..., "expect": {"fallback": true}}`, plus `calls` assertions where a policy's output matters. They run offline against the runner (`python -m system1 test SKILL`). A real failure becomes a vector. Vectors are the `tested` evidence level and the first gate before any judge.

## 11. Prior art this draft draws on

A separate check of whether something like this already exists is `docs/system1-prior-art.md` (2026-11-29): the pieces exist in several places, the combination did not turn up.

Read through the fetch tool on 2026-11-29; the figures are the papers' own, and the SkillPager, SkillReducer and progressive-disclosure ones are from search excerpts and unverified.

| Idea | From |
| --- | --- |
| typed relations, acyclic backbone, append-only edits | [SkillDAG 2606.03056](https://arxiv.org/abs/2606.03056); its failures were mostly no-op loops (32 of 46) |
| precondition and effect edges, per-node verifier, repair budget, fall back below a confidence | [GraSP 2604.17870](https://arxiv.org/abs/2604.17870) |
| load-time validation of a plan, trace conformance, frozen plans | [MetaSkill 2610.24723](https://arxiv.org/abs/2610.24723) |
| capability tree for large libraries | [AgentSkillOS 2603.02176](https://arxiv.org/abs/2603.02176), [Graph of Skills 2604.05333](https://arxiv.org/abs/2604.05333) |
| contract fields and deterministic verifier with promote/review/reject | [Skill-as-Pseudocode 2605.27955](https://arxiv.org/abs/2605.27955) |
| operation contract and "swap in only once independently verified" | [SkillCompiler 2610.39508](https://arxiv.org/abs/2610.39508) |
| compile a skill to an executable harness with typed opcodes | [SIGIL 2607.27309](https://arxiv.org/abs/2607.27309) |
| compile traces into verified skills, check postconditions and action savings | [SKILL-DisCo 2606.26669](https://arxiv.org/abs/2606.26669) |
| boundary contract, minimal runtime interface, evidence levels, deoptimise operators | [SkillSmith 2605.15215](https://arxiv.org/abs/2605.15215) |
| split a skill into core and on-demand parts | [SkillReducer 2603.29919](https://arxiv.org/abs/2603.29919) (unverified excerpt) |
| intra-skill retrieval over typed semantic nodes; fixed-length chunks cost more tokens | [SkillPager 2606.00822](https://arxiv.org/abs/2606.00822) (unverified excerpt) |
| loading only the relevant skill body; savings grow with library size, at the cost of a routing call | [Progressive Disclosure report 2609.35692](https://arxiv.org/abs/2609.35692) (unverified excerpt) |
| validate a patch by replaying it; merge only on outcome transition | [SkillCAT 2606.13317](https://arxiv.org/abs/2606.13317) |
| surrogate verifier plus an oracle that returns one bit | [CoEvoSkills 2604.01687](https://arxiv.org/abs/2604.01687) |
| self-generated skills help little; raw trajectories often win | [SkillEvolBench 2605.24117](https://arxiv.org/abs/2605.24117) |
| a lifecycle, a skill tuple and the security findings (declared against actual behaviour) | [survey 2608.29596](https://arxiv.org/abs/2608.29596) |

What this draft adds, from what was read: observers with a calibrated, probabilistic typed answer and interchangeable backends; KPIs that are also environment rewards; promotion gated on a registered, statistically checked verdict; and one record that is both context now and training data later. That is a claim about those papers, not about the field.

## 11b. The basket: skills that ship with the standard

A standard people have to hand-write against will not spread. A small basket of System 1 skills (`trials/system1/basket/`, themselves valid Agent Skills) makes the other skills cheap to produce and safe to import. Each acts only on files, runs `python -m system1 check`, and never promotes anything: promotion stays with the judge and the registry.

| Skill | Does | Status |
| --- | --- | --- |
| `system1-create` | from a description, a set of episodes, or both, writes a new skill folder: observers, policies with contracts, tests, KPIs, `cases/`; everything starts `proposed` | drafted |
| `system1-convert` | takes an existing Agent Skill (a `SKILL.md`, with or without scripts and references) and adds the System 1 layer without changing what the skill says: splits parts, infers contracts and effects from its scripts, writes tests from its examples; flags what it cannot infer | drafted |
| `system1-episodes-to-cases` | extracts decisions from `episodes/` into `cases/` with outcomes, fixing the split by episode | planned |
| `system1-promote` | assembles the registry entry for a promotion (hypothesis, falsifier, items, rule), runs the trial and hands the verdict to the verifier | planned |
| `system1-router` | builds `router.yaml` for a library from its descriptions, triggers and activation cases | planned |

## 12. Conformance levels

- **L0**: `system1.yaml` parses and `check` passes.
- **L1**: L0 plus `tests/` pass (policy vectors, and activation vectors where a router exists).
- **L2**: L1 plus KPIs measured in an environment and a judge verdict behind each `active` policy.
- **L3**: L2 plus the skill indexed in a kernel with its promotions in the registry.

`pm-manager` is L1 today, with E-24 (Kaggle) deciding L2 for its policies.

## 13. Open questions

- Whether the router's candidate set is the skill's description alone or also its `triggers`; the cold-start retrieval will show which matters.
- How a part's `load_when` is evaluated when the observer is a model (cost of the extra routing call, as the progressive-disclosure report notes).
- Whether `map` needs an expression language or paths suffice.
- The vocabulary for relations in the kernel: which edge types map to existing terms and which need a reviewed pack change.
- Versioning of the standard itself (`system1: v0` is a placeholder until a second skill exists).
- Whether `episodes/` should hold full transcripts or references into the harness's own session store (Hermes keeps real sessions in its own SQLite store and mines them from there).
- Composition across skills (a DAG of System 1 skills) is left to `relations` and a later runner; this draft does not define execution order.
