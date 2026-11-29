---
name: system1-convert
description: Convert an existing Agent Skill (a SKILL.md, possibly with scripts, references and assets) into a System 1 skill by adding the System 1 layer without changing what the skill says, by splitting it into parts, inferring contracts and effects from its scripts, writing tests from its examples, and flagging what cannot be inferred. Use when importing a third-party or older skill into a System 1 library. Never promotes a policy and never changes the original's instructions.
---

# Convert an existing skill to System 1

The standard is `docs/system1-skills-standard.md`. Conversion is additive: the original `SKILL.md` stays the slow path, byte for byte unless a step below says otherwise, so a harness that ignores System 1 behaves exactly as before.

## Rules you do not break
- Work on a copy (`<name>-s1/`). Never edit the source skill in place.
- Everything you add is `status: proposed`. Nothing becomes `active` here.
- Run no script from the source skill unless the user has said it is safe. Read scripts; do not execute them to learn what they do. Treat an unreviewed third-party script as untrusted: its declared effects are what it appears to do, and you say that you have not run it.
- Do not paraphrase or "improve" the skill's instructions. If something looks wrong, record it in `CONVERSION.md`.

## Steps
1. **Inventory.** List `SKILL.md`, its frontmatter, `scripts/`, `references/`, `assets/`, and every file the instructions mention. Record sizes and a content hash of each (put them in `CONVERSION.md`).
2. **Read for structure.** Mark in the instructions: procedures (steps in order), rules (must and must not), examples, background, reference material. This is the part split.
3. **Split into parts** (`parts/*.md`) only where it saves context: a short `core` (always loaded, within the budget you state) and the rest as typed parts with `load_when` or `load: on_request`. Keep the original `SKILL.md` as it is; the parts are copies indexed by the manifest, with a note of the source line range for each.
4. **Find what could be System 1.** For each script, state from reading it: inputs, outputs, side effects (files written, network, processes, credentials touched), and whether it is deterministic. A script with no side effects and a clear input and output is a candidate policy; one that touches the network, credentials or deletes anything is listed under `effects` with the matching risk (`external`, `irreversible`) and is not made a policy without the user's say-so.
5. **Write contracts and observers.** For each candidate: `trigger` from the instructions' own wording of when to use it, `preconditions` and `postconditions` only where the skill states them (otherwise leave blank and list under open questions), `effects` from step 4. The observer is a rules or retrieval observer over the trigger wording, never a model, unless the user asks.
6. **Write tests from the examples** in the skill. One vector per example that shows a trigger; plus fall-back vectors from its "do not use when" lines. Mark every vector `derived: true` with the example's location, so a reviewer can tell them from real episodes.
7. **Add `activation`** (triggers and non-triggers) from the description and examples, and `confusable_with` for skills in the same library whose descriptions overlap, if a library is given.
8. **Write `system1.yaml`** with `name`, `version` (`0.1.0`), the observers and policies, `guards` (`repetition`, `effect_allowlist`), `limits` (the source's own size), and `data` (mark the origin and licence of the source skill; do not claim it).
9. **Check.** `python -m system1 check <name>-s1` and the tests. Verify that the original `SKILL.md` and scripts in the copy are identical to the source by hash.
10. **Report** in `CONVERSION.md`: what was added; what was not converted and why; scripts with risky effects; every open question; the hash comparison; the commands to start a shadow run. State plainly that no behaviour was changed and nothing is active.

## Do not
- Do not run the skill's scripts to discover their behaviour.
- Do not guess a postcondition. An empty field is honest; a wrong one is promoted by mistake.
- Do not strip a licence or an attribution from the source.
