# An experiment registry on the Knowledge Kernel: first design

Drafted 2026-11-28 after reading the kernel's `docs/developer-guide.md`, `docs/modules.md`, the `evaluator` and `encoder-morphogen` manifests, `ontology/packs.yaml` and `modules/evaluator/__main__.py` (kernel v0.1.0, default branch, shallow clone). Nothing here has been run against a kernel; the terms marked "check" need a look at the pack files.

## What the kernel already gives

- **Writes only as change sets** (ops `add_artifact`, `add_entity`, `add_claim`, `set_status`, `add_belief`, `add_verification`), each attributed to an agent with its own database login, none deleted, only superseded. The registry's "nothing rewritten after the fact" is the kernel's own invariant.
- **A review lane**: people approve what agents propose. Registering an experiment is a proposal the owner can approve.
- **No self-verification** (the kernel enforces that a method does not check its own output): the module that runs a trial and the one that gives the verdict must be different agents.
- **Modules** are a folder with `module.yaml` (kind, slots, clearance, runtime, `accepts`, `produces`, triggers), a pure `encode()` and a `__main__`, a fixture test and a `migration.sql` for its role. `kk.lib` supplies `connect`, `run`, `submit`, `listen`.
- **Two modules that are almost this already:** `evaluator` (an eval run file becomes one `dqv:value` claim per score, qualified by `dqv:isMeasurementOf`, citing the file by JSON pointer; the same file again is a no-op, a changed file supersedes) and `encoder-morphogen` (Morphogen's judge verdicts become claims on `urn:kk:verdict:<project>:<seq>`, hash chain checked first).
- **Vocabulary already loaded:** `prov-o`, `p-plan`, `dqv`, `cito` (`supports`, `refutes`, which `belief-corroboration` turns into belief), `web-annotation`, `dcterms`, and Substrate's own pack (`substrate:hasGoal`, `metric`, `target`, `measurement`, `forGoal`, `verdict`, `against`; check what each means before reusing).

## What is missing

Nothing in the kernel says "this hypothesis and this falsifier were fixed before this run", and nothing computes a paired verdict. Those are two small modules.

## Proposed shape (version 0)

**An experiment is an entity** `urn:kk:exp:E-22`, typed `prov:Plan` (or `p-plan:Plan`; check which fits), registered by an agent in a change set that the owner approves in the review lane. Claims on it:

| Claim | Term | Value |
| --- | --- | --- |
| title, statement | `dcterms:title`, `dcterms:description` | the hypothesis as the registry has it |
| the measure and the bar | `substrate:metric`, `substrate:target` (check) | e.g. routing per scenario; "difference above 0.07, 95% interval excluding 0" |
| the falsifier | `dcterms:description` with `dcterms:type urn:kk:exp-part:falsifier` | the registry's falsifier column, verbatim |
| what will be judged | `prov:used` | the commit and the item set (scenario file hash) |
| the decision rule | `dcterms:conformsTo` | a named, versioned rule, e.g. `urn:kk:rule:paired-bootstrap-0.95@1` |

**A trial is an activity** `urn:kk:trial:<exp>:<n>` (`prov:Activity`, `prov:used` the experiment, the commit, the model and prompt; `as:instrument` the runner). Its per-item results are an artifact (`add_artifact`, sha256), and each summary number is a `dqv:value` claim with `dqv:isMeasurementOf` the metric, citing the artifact by JSON pointer: the evaluator's own pattern, so the existing module could carry this unchanged for the numbers.

**A verdict is a claim by a different agent.** A `verdict` processor reads the trial's per-item artifact, applies the registered rule (evalsig or evalci, whichever the cross-check settles on), and writes `urn:kk:verdict:<exp>:<n>` with outcome (`supported`, `refuted`, `unsettled`), difference, interval, p and the minimum detectable effect, plus `cito:supports` or `cito:refutes` from it to the experiment's hypothesis claim, so `belief-corroboration` scores the hypothesis from its verdicts.

**Order is checked by a validator**, which is the part nothing off the shelf does: a verdict is refused unless (1) the experiment's registration change set is applied and earlier than the trial's, (2) the trial's `prov:used` commit and item hash equal the registered ones, (3) the rule the verdict applied is the registered rule, and (4) a falsifier is present. A trial that changes the rule after the data is seen therefore fails validation instead of being noticed later.

**Lifecycle** follows HEP's, as claim statuses: `proposed` (registered, not approved), `under_test`, `supported`, `refuted`, `unsettled`. HEP lets the agent's own belief move a state; here only a verdict from the verdict module does, and the owner can override in the review lane.

## What to borrow, and from where

| From | What | Why not the whole thing |
| --- | --- | --- |
| HEP (no code yet) | the lifecycle states, the evidence kinds and directions, hash-chained events | its verdicts rest on the agent's elicited belief; ours rest on a registered rule and per-item statistics |
| Arbor (Apache-2.0, `arbor` CLI and MCP) | a hypothesis tree with parents, an insight per node, one git worktree per experiment | it runs its own optimisation loop; useful later as a driver of the experiments, not as the record |
| evalsig / evalci | the paired tests, minimum detectable effect, clustering | libraries, called inside the verdict processor |
| Morphogen's judge | rules fixed before the search, outside measurement, held-out items, a log nobody can edit quietly | already the same idea at the code-change level; the verdict processor could call the judge instead of reimplementing it |

## First build, small

1. **`encoder-experiments`** (kind encoder): parse `docs/experiments.md` rows into the experiment entities above, idempotent on the row's hash. This puts E-01 to E-23 into a kernel with no change to how they are written.
2. **A trial loader**: reuse `evaluator` for the summary numbers; store the per-item file as an artifact.
3. **`verdict` processor** with the order checks, calling evalsig.
4. A view in the desktop (`view-experiments`), last.

Needs a running kernel to test: `kk up` (Docker is available here; the stack pulls `ghcr.io/openreplicant/kernel*:0.1.0`). Work would go in the kernel repository, which this session has read-only; pushing there needs the repo attached with push access, or the modules can be prototyped here under `trials/` and moved.

## Open questions for the owner

- Does this belong in the kernel's default distribution, or as a Morphogen cell kept beside the judge? The judge already owns "rules fixed before the search"; a registry of hypotheses is the layer above it, which fits the kernel's role as the layer above Morphogen's files.
- Should it become a product? The survey of AI scientists says agents rarely pre-register the primary comparison or disclose every test tried; no tool found does both, and per-item paired statistics with a registered rule is what MetaSoar's own work needed.
