---
name: system1-create
description: Create a new System 1 skill (an Agent Skill that also carries observers, policies, cases, tests and KPIs) from a task description, from recorded episodes, or both. Use when asked to make a skill that should act without a model call when it can, or to turn repeated behaviour into a checked fast path. Never promotes a policy; everything it writes starts as proposed.
---

# Create a System 1 skill

The standard is `docs/system1-skills-standard.md` (schema `docs/system1/system1.schema.json`). A System 1 skill is an Agent Skill folder plus `system1.yaml`. Read the standard's sections 2 and 3 first if you have not.

## Rules you do not break
- Every policy you write has `status: proposed`. Only a judge's verdict, through the registry, makes a policy `active`. Do not edit a status to `active`, not even to test.
- Write only inside the new skill's folder. Do not call tools with side effects while building it.
- Do not invent facts about the environment. Where the episodes or the description do not settle something, put it in `NOTES.md` as an open question and leave the field out.
- Never copy private or restricted-terms episodes into `cases/`; follow the `data:` block you write.

## Steps
1. **Gather.** Read the task description. If episodes exist, list them (`episodes/*.jsonl`, or the harness's session store) and read at least 10, successes and failures. Note which situations recur and what was done each time.
2. **Choose what is System 1.** A policy is worth writing only where the situation is recognisable from the state alone, the right response is the same each time, and a wrong response is cheap to detect or undo. Write down, per candidate policy: the trigger, the response, the evidence (episode ids), and the worst case if it is wrong. Leave out anything judgement-heavy; that stays in `SKILL.md` for the model.
3. **Write `SKILL.md`** (the slow path): the intent, the rules a model must follow, short enough to load whole. Frontmatter `name` and `description` as the Agent Skills standard requires.
4. **Write the observers.** Start with the cheapest filler that works: a script or rules over features. Add a typed-question observer (`question:`) only where the trigger is fuzzy; list its `examples` source as `cases/`.
5. **Write each policy** as `scripts/<name>.py` (JSON in on stdin with `state`, `features`, `policy`; JSON out `{"calls": [...], "say": null}`) and a `contract` in `system1.yaml`: `trigger`, `preconditions`, `postconditions`, `effects` (every tool it may call, with a risk level). Use the least effects that do the job.
6. **Write tests** in `tests/`: for each policy, vectors from real episodes (state in, expected decision out), plus vectors that must fall back (the near misses), and one per confusable pair.
7. **Write KPIs** in `system1.yaml`: at least the correctness KPI bound to the environment's metric, and calls avoided. Add `guards.repetition` and `effect_allowlist: true`. Add `optimize` entries for thresholds and the `SKILL.md` text.
8. **Seed `cases/`** from the episodes with their outcomes, splitting by episode, not by row.
9. **Check.** Run `python -m system1 check <skill>` and the tests. Fix every problem it names. Do not weaken a schema or a test to pass.
10. **Hand over.** Report: the policies written (each with its trigger and worst case), what fell outside System 1 and why, the open questions, and the exact commands to run the shadow evaluation. State that nothing is active.

## Do not
- Do not write a policy from a single episode.
- Do not widen a trigger to raise coverage; narrower is safer and the model catches the rest.
- Do not put secrets, credentials or personal data in cases or scripts.
