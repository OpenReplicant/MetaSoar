# Manager rollouts as training data: schema (draft, 2026-11-28)

**Status:** a draft for the owner. Nothing here is built, and nothing has been used to train a model.

## Purpose

Every manager run, on PM-1a or on a day, is a scored rollout. Kept in one format with its provenance, the same runs that
measure a model can teach one (supervised training on verified traces, preference pairs, a reward for reinforcement
learning) and can be re-scored when labels or the scorer change. The goal is that no future training run needs the
runs re-done.

## What is written today (OpenEnv's collect harness, `trials/manager-env/run_day.py`)

One JSON line per arrival in `<arm>-<candidate>.rollouts/results.jsonl`, and one `metadata.json` per run:

| Field | Holds |
| --- | --- |
| `episode_id` | `<arm>-<candidate>-<day>-<arrival n>` |
| `messages` | the whole conversation, system prompt included (the form TRL's `SFTTrainer` reads) |
| `tool_trace` | each call, its arguments and result |
| `reward`, `done` | routing as 1.0 or 0.0 |
| `verify_metrics` | the score dict (`action_ok`, `project_ok`, `routing_ok`, `named`, ...) |
| `metrics` | tokens per arrival |
| `artifacts` | the closing text and the arrival's message |
| `task`, `extra` | the day, the arrival, the tag; the arm, candidate and model |
| `metadata.json` | the driver's env options, prompt path and sha256, url, model, extra, `max_turns` |

**Missing for training use:** the label, the commit, the split, the teacher's terms, the portfolio state the arrival was
played against, and a stable key for deduplication. PM-1a's tier-1 files (agent and Kaggle runs) use a different layout
(`runs[]` with `score` and `trace`) and are not in this form.

## Record (one line per arrival or scenario)

```json
{
  "key": "sha256 of (source, day or scenario id, arrival id, run id)",
  "run": {"id": "...", "commit": "<git sha of the repo that ran it>", "date": "2026-11-28", "tier": 1,
          "driver": "openai-compatible | claude-code-subagent | openrouter", "model": "<id>",
          "prompt_sha256": "...", "env_options": {}, "temperature": 0, "env_version": "manager-env@<sha>"},
  "item": {"source": "pm1a | day", "day": "train-00", "arrival": "train-00/01-filler.s19", "scenario": "s19",
           "split": "train | dev | heldout", "label": {"action": "...", "project": "...", "also": [], "escalate": false},
           "label_version": "pm1a | pm1a-v2", "state_hash": "sha256 of the portfolio the arrival saw"},
  "messages": [],
  "tool_trace": [],
  "score": {"routing_ok": true, "action_ok": true, "project_ok": true, "scorer": "score.py@<sha> + refs"},
  "terms": {"teacher": "<model id or null>", "route": "subscription | api | openrouter-free | local",
            "use_for_training": "unreviewed | allowed | forbidden", "basis": "link or note"},
  "private": false
}
```

## Rules

1. **Split is fixed by the item, never by the run.** `heldout` is every `days/heldout-*.json` arrival and any PM-1a id the
   owner marks held out; it is never written to a training export. `dev` is for choosing, `train` for fitting. A
   record's split is derived from its item id, so a re-run cannot move it.
2. **Terms are recorded at write time.** Anthropic's Consumer and Commercial Terms both restrict using the services to
   train competing AI models, and distillation is unreviewed here, so every Claude-route record starts as
   `use_for_training: unreviewed` and no export includes `unreviewed` or `forbidden`. Other teachers (OpenRouter models
   such as NVIDIA's free Nemotron, local models) get their licence noted the same way. Nothing is exported until the
   terms are read from the current official text.
3. **Verified means scored.** A record is a supervised example only when `routing_ok` is true under the current label
   version. A rejected record is kept (not exported as an example) because it is half of a preference pair.
4. **Pairs.** A chosen/rejected pair needs the same item and the same `state_hash`. On tier 1 every run of a scenario
   shares its state, so pairs are free. On days, states diverge after the first different action, so only the first
   arrival of a day, or arrivals with equal `state_hash`, pair across models.
5. **Re-scoring is a view, not an edit.** A new label version or scorer writes a new `score` into a derived file; the
   original rollout stays as run.
6. **Private data stays local.** The portfolio fixture is synthetic. Anything from a real project (`private: true`) is
   never exported, never uploaded to Kaggle or OpenRouter, without the owner saying so for that data.
7. **Free-model routes** (OpenRouter's `:free` models) may log prompts at the provider (not confirmed in what I read);
   only synthetic fixture data goes to them.

## Storage

- `trials/manager-data/` (gitignored): the JSONL files by run. Sizes today: 2.4 MB (Inkling, 5 days) to 14 MB (LFM3, 10
  days); a PM-1a run is small.
- Committed: a manifest (`manifest.jsonl`: key, run id, split, terms, sha256 of the line), so what exists and what
  each record may be used for is in git without the content.
- An export is a script, `export.py --split train --terms allowed --scored`, that refuses to run without both flags.

## To build, in order

1. A writer for tier 1 (PM-1a runs, including the Claude-subagent ones) into this record, and a one-time converter for
   the existing day rollouts, adding the label and split from the day files.
2. `manifest` and the `export.py` guard.
3. The label review (`trials/manager-eval/pm1a/label-review.md`) decided, so `label_version` is settled before any
   export is used.
4. Only then a training pilot, with the per-type table (`by_type.py`) as its success test.
