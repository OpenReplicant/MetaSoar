# Can a small model manage your projects? An OpenEnv benchmark, what held it back, and a way to keep our own experiments honest

*Draft 1, 2026-11-29, for the owner to edit. Every number below comes from a result file in the repository (paths at the end). Where a result is in-sample, noisy or missing, the text says so.*

## The question

A person with several projects hands work to coding agents and wants something in the middle: a manager that knows every project, starts and redirects workers, opens decisions for the person when they are theirs to make, and otherwise stays out of the way. Frontier models do this when told what the job is. We asked what the smallest model is that can do it, and what it takes to get a small model there.

The models: **Inkling** (a local mixture-of-experts model that runs on a laptop GPU) and **LFM3-1.7B** (a 1.7B model that reads in milliseconds), against Claude Haiku and Sonnet as references.

## manager-env: the benchmark as an OpenEnv environment

`trials/manager-env` is a [OpenEnv](https://github.com/meta-pytorch/OpenEnv) (0.3.0) environment in two tiers.

- **Tier 1, one decision.** 43 scenarios ("where is the experiment at?", "merge the manager PR", "worker w-21 hit its usage limit") on a small portfolio of five projects, nine tools (read the portfolio and the knowledge store, start, message and stop a worker, record a note, open a decision, ask the person, reply). Each scenario names the action and project that count as right, and the scorer checks the manager's calls against them.
- **Tier 2, a day.** A scripted owner and a clock: storylines (a worker asks a question, a run finishes, a limit resets) mixed with ordinary messages, on a portfolio that persists through the day. Beyond per-arrival routing it measures owner wait, dropped loops (something that needed an answer and never got one), double writers (two workers on one project) and interruptions.

Every tool is an MCP tool, rollouts are written in OpenEnv's format with reward and tool trace, so the same environment serves evaluation, prompt optimisation and, later, training (TRL's `environment_factory`).

## What we found

**1. The gap is large, and a small model without help does not close it.** On the 43 scenarios, Haiku and Sonnet route 38; Inkling 30; LFM3 9 (Kaggle, 2x T4, temperature 0). On tier 2's train days LFM3 routes 0.46 to 0.48 of arrivals correctly, whatever the prompt. We stopped trying to make it a manager. Its job is the fast tier: say "acknowledged" to a status report in milliseconds.

**2. For Inkling, the environment mattered more than the wording.** Rewording the manager prompt moved it by 3 to 5 scenarios, about the run-to-run noise. Changes to the loop around it moved more: capping the number of knowledge-store searches (two) and sending a "decide now" nudge on the last allowed turn took it to 40 of 43 once and 37 once (the spread between those two runs is itself the lesson). On the ten-day train set the same change raised routing from 0.68 to 0.81 and cut dropped loops from 15 to 7. These are in-sample: the prompts and options were chosen on the days they are scored on. The held-out days have not been run.

**3. The thinking is where small reasoning models lose turns.** Inkling often ends a turn having thought and done nothing. A probe of 43 first turns: 38 ended on a tool call with no prefill, 42 with an empty thinking block prefilled, 43 with a one-line instruction in the thinking block ("Decision only: choose exactly one tool call now."). So the instruction fixes stopping. It did not fix accuracy: crossed with other settings on the full 43, the three prefills scored 35, 37 and 36 (no facts), differences inside the noise.

**4. A rule-derived "facts block" hurt.** We wrote a few lines computed by plain string matching (which project the message names, which worker runs there, whether it touches something the policy reserves for the person), froze it before seeing any result, and tried it in the user message and in the thinking block. Routing fell by 2 to 5 cases in the message and by 8 in the thinking block. Descriptive facts from a crude matcher added wrong anchors as often as right ones. We recorded it and moved on.

**5. A slow model teaching the fast one: a lead, not a result.** Inkling reviews LFM3's day and writes eight standing notes for the next. Pooled over four days, LFM3 routed 0.575 of arrivals correctly with the notes against 0.471 without (+0.10; the 95% interval, -0.01 to 0.21, just includes zero, so by the rule we registered the idea is not supported). Dropped loops fell and no worker ran away. The reviewer was usable: of 52 handlings it called wrong, 37 were (precision 0.71), and it caught 37 of 51 real mistakes (recall 0.73). It took three runs to get a working review: the first had no reply at all (Inkling thinks until its token budget ends), the second discarded a correct reply because of a parser, and the third lost a day to a reply that reasoned inside a JSON string. Each was found by running one day first. A rule-only version, where the notes just restated the manager prompt, made LFM3 start so many workers that one day produced 96 arrivals against 25, so the notes' source matters.

**6. Statistics.** Forty-three scenarios cannot show small differences: the minimum detectable effect is about 0.24, ten scenarios. Two independent libraries (evalci, evalsig) agree with our paired bootstrap on every comparison we ran. Pairing arrivals across runs of a simulated day needs care; an arrival's running number shifts with timing, so we pair on day, tag and occurrence.

## Keeping our own experiments honest

By the fourth round we had run many configurations against the same 43 scenarios, and noticed that nothing stopped us from remembering only the good ones. So we added a registry, on the Knowledge Kernel (a Postgres-based store in which every claim has a source and nothing is deleted):

1. An experiment is registered with its hypothesis, **its falsifier** (what result would kill it), the commit and item set it will be judged on, and the decision rule. A person approves the registration in the kernel's review lane.
2. A trial is recorded by a different agent, with its per-item results and the outcome it claims.
3. A verifier, never the trial's own producer (the kernel enforces that), recomputes the outcome from the stored results and checks the order: registered and approved before the trial, same commit, same items, same rule, a falsifier present. It writes a verification: supported, refuted or inconclusive.

On a local kernel, a trial run before approval was refuted, one on a different commit was refuted, one with no registration was inconclusive, and an honest trial after approval was supported (+0.19, interval 0.07 to 0.30). The first version of the verifier wrongly refuted an honest trial because it could not see the approval; the record keeps that wrong verdict, which is the property we wanted. Not yet done: the verifier runs by hand rather than waking itself, belief does not yet follow the verifications, and the demo ran on made-up per-item data.

The same discipline caught us twice in this write-up's own experiments: a claim about the reviewer's replies that the log contradicted, and a pairing bug that left 75 per cent of a day's arrivals unpaired.

## What this is not

It is not a result that small models can manage. LFM3 cannot, and Inkling reaches 35 to 40 of 43 with environment help against 38 for the references, on scenarios we have read and tuned on. The held-out days (ten, written by an agent that never saw a prompt) are the test that counts, and it has not been run. It is one scripted owner on made-up projects.

## Try it

- Environment and runner: `trials/manager-env` (`pip install -r requirements.txt`; `python3 -m unittest`; `run_day.py` against any OpenAI-compatible endpoint).
- Benchmark and scorer: `trials/manager-eval/pm1a` (43 scenarios, `score.py`, the prompts and the per-round results).
- Registry on the Knowledge Kernel: `trials/experiment-registry` and `docs/experiment-registry-on-kernel.md`.
- Kaggle runner for the GPU jobs: `trials/kaggle`.

## Where it goes

The manager is one instance of something broader: an assistant that learns what its owner wants done and how, checks each change against held-out cases, and records what it tried. OpenEnv supplies the environment, Morphogen the judge, the kernel the record. What is missing is the environment that holds a real person's preferences; the scripted owner is a stand-in.

---

Files behind the numbers (all in `OpenReplicant/MetaSoar`): `trials/manager-eval/pm1a/results/agent/report.md` (rounds 1 to 5, the cross-check and E-22), `trials/manager-eval/pm1a/results/gepa/r6/` (E-22 per-scenario results), `trials/manager-eval/pm1a/results/probe/inkling.json` (the stop probe), `trials/manager-env/results/e21-base/` and `e21-a/` (train days), `trials/manager-env/results/e23/` (the dual loop).
