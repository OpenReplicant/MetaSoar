# MetaSoar

**Open research on System 1 skills: skills that compile themselves from experience, under an environment's reward, and are promoted only by a judge.**

An agent's slow path (a model reading instructions) is expensive and variable. When the same kind of situation recurs,
a cheap, checked response should answer it: a rule, a program, a learned classifier, a decision model. MetaSoar
asks how such responses can be **learned from the agent's own episodes**, **gated by a judge** that cannot be tuned,
and **recorded honestly** when they fail. The unit is a **System 1 skill**: an [Agent Skill](https://agentskills.io)
folder that also carries observers, policies, cases, tests and KPIs. The draft standard is
[`docs/system1-skills-standard.md`](docs/system1-skills-standard.md) (schema in `docs/system1/`, reference runner in
[`trials/system1`](trials/system1)); the research it grew from is [`docs/system1-skills.md`](docs/system1-skills.md).

The loop, with [OpenEnv](https://huggingface.co/docs/openenv) as the top-level harness: the environment gives a state
and a reward; a router picks a skill; an observer scores the policies; a policy acts, or the model does; every decision
becomes a **case**; the environment's reward becomes a KPI; an optimiser tunes the declared points; a change is promoted
only on a registered, statistically checked verdict from [Morphogen](https://github.com/OpenReplicant/Morphogen)'s judge.
The earlier framing (impasse-driven compilation in Soar, M-17) is the same idea in cognitive-architecture terms:
impasse is the model fallback, chunking is compiling cases into a policy. Soar 9.6.5, unchanged, remains the baseline
and the engine for those experiments ([`docs/spec.md`](docs/spec.md), "Relation to Soar" in `docs/system1-skills.md`;
the reasons are in [`DECISIONS.md`](DECISIONS.md)).

Every experiment is registered with its falsifier before it runs ([`docs/experiments.md`](docs/experiments.md)), and the
failures are published with the successes.

## What has been found so far

All numbers are from files in this repository; most are one run, many are in-sample, and the held-out days of manager-env
have not been run.

- **A small model can be helped, not made a manager.** On a 43-scenario project-manager benchmark (manager-env, an OpenEnv
  environment), Haiku and Sonnet route 38; Inkling 30; LFM3 9. Changes to the loop around Inkling (a search cap, a final nudge,
  parsing fixes) took it to 35 to 40; rewording the prompt did not move it beyond noise (`trials/manager-eval/pm1a/results/agent/report.md`).
- **A rule-derived "facts block" hurt** (E-22), and an instruction prefill stopped empty turns but did not raise accuracy.
- **A slow model reviewing a fast model's day and writing its notes** (E-23): about +0.10 routing over four days, interval just
  touching zero, so not supported by its registered rule; notes that only restated the manager prompt did harm one day.
- **Learned handlers on templated tasks work, on real tables they do not** (the handler ladder, E-17/E-18): promoted
  handlers 94.0% against the model alone 99.3% on TabMWP; none of 450 WikiTableQuestions cases answered by a learned handler.
- **A tabular foundation model was no better than logistic regression as an escalation gate** (E-04c, TabICL 2.2.0), and an
  untuned d1-2B decision model scored 0.640 against 0.842 for Jev on JevBench (E-04a), though well calibrated and fast.
- **Rung-0 rules for the manager's event handling** took 24 of 103 arrivals in a model-free smoke, all correct (E-24, the
  day-level comparison with a model is running).

## Where MetaSoar sits

| Project | Is | For MetaSoar |
| --- | --- | --- |
| [Morphogen](https://github.com/OpenReplicant/Morphogen) | the kit: map, research, catalog and optimise behind a judge | the judge that promotes a change |
| [OpenEnv](https://huggingface.co/docs/openenv) | the environment standard | the harness: manager-env today; BabyAI and ARC-AGI-3 planned |
| [the kernel](https://github.com/OpenReplicant/kernel) | Postgres made into a knowledge kernel | the optional record: experiments, verdicts, cases (`docs/experiment-registry-on-kernel.md`) |
| [Substrate](https://github.com/OpenReplicant/Substrate) | the default distribution | a recipe that combines the others; not required |

## Parts

| Part | Where |
| --- | --- |
| System 1 package: manifest, runner, the `pm-manager` skill, tests | `trials/system1` |
| The standard, its schemas, the kernel claims audit | `docs/system1-skills-standard.md`, `docs/system1/`, `docs/kernel-claims-audit.md` |
| manager-env: the OpenEnv environment (a decision and a simulated day) | `trials/manager-env` |
| The manager benchmark, scorer, prompts and per-round results | `trials/manager-eval/pm1a` |
| The experiment registry on the kernel (register, trial, verify) | `trials/experiment-registry` |
| Decision-model readouts and cascades (E-04) | `trials/decision-readout` |
| The handler ladder (E-17, E-18) | `trials/handler-ladder` |
| Kaggle runner for the GPU jobs | `trials/kaggle` |
| Soar 9.6.5 and the BabyAI/ARC environments, the adapter, the agent's rules, Morphogen's cells | `deploy/sandbox/`, `metasoar/`, `agent/`, `.morphogen/` |
| The write-up, launch notes and site copy | `docs/public-writeup-draft.md`, `docs/launch-checklist.md`, `docs/site-copy/` |

The Soar baseline (BabyAI through one generic adapter, success 5 to 55% by level from four random-action rules,
`trials/baseline`) still runs:

```sh
podman build -t localhost/metasoar-sandbox -f deploy/sandbox/Containerfile .
echo '{"env": "BabyAI-GoToLocal-v0", "seed": 7}' | podman run --rm -i -v "$PWD:/work:ro,Z" localhost/metasoar-sandbox \
  python -I -c "import sys, runpy; sys.path.append('/work'); runpy.run_module('metasoar.play', run_name='__main__')"
```

MetaSoar is under the Apache License 2.0 (`LICENSE`). What it fetches at setup keeps its own licence: Soar (BSD, its `LICENSE.md`), Minigrid (Apache-2.0), Gymnasium (MIT), the ARC-AGI-3 toolkit, engine and games (MIT).
