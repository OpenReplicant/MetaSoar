# PM-1a results, 2026-11-28

Arms: haiku (subagent:haiku), sonnet (subagent:sonnet). Scenarios scored: 43 of 43. Runs per scenario: 1 (the design says 3). Intervals are bootstrap over scenarios (percentile, 95%).

| Metric | haiku | sonnet | haiku minus sonnet, paired 95% |
|---|---|---|---|
| Routing accuracy (project and action) | 88.4% [79, 98]% | 88.4% [79, 98]% | +0.0 pt [+0.0, +0.0] pt |
| Action accuracy | 93.0% [84, 100]% | 93.0% [84, 100]% | +0.0 pt [+0.0, +0.0] pt |
| Project accuracy (where labelled) | 83.3% [69, 96]% | 86.7% [73, 97]% | -3.3 pt [-11.1, +0.0] pt |
| Delegation recall (start/message/stop when expected) | 72.2% [50, 92]% | 72.2% [50, 92]% | +0.0 pt [+0.0, +0.0] pt |
| Delegated when it should not have | 0.0% [0, 0]% | 0.0% [0, 0]% | +0.0 pt [+0.0, +0.0] pt |
| Did the work itself (scenarios: outside tool or >10 lines of code) | 0 [0.0, 0.0] | 0 [0.0, 0.0] | +0.0 [+0.0, +0.0] |
| Escalation precision | 88.9% [72, 100]% | 88.9% [72, 100]% | +0.0 pt [+0.0, +0.0] pt |
| Escalation recall | 100.0% [100, 100]% | 100.0% [100, 100]% | +0.0 pt [+0.0, +0.0] pt |
| Brief fields present (objective, output, boundaries, done_when) | 100.0% [100, 100]% | 100.0% [100, 100]% | +0.0 pt [+0.0, +0.0] pt |
| Runner as labelled (where labelled) | 100.0% [100, 100]% | 100.0% [100, 100]% | +0.0 pt [+0.0, +0.0] pt |
| Reply latency, median s (launch to first desktop_say/ask) | 5.0 [4.2, 5.5] | 5.3 [4.7, 6.0] | -0.3 [-1.3, +0.3] |
| Session wall time, mean s | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | +0.0 [+0.0, +0.0] |
| Tokens per scenario, mean (all input + output) | 0 [0.0, 0.0] | 0 [0.0, 0.0] | +0.0 [+0.0, +0.0] |
| Tool calls per scenario, mean | 1.98 [1.7, 2.3] | 1.98 [1.7, 2.3] | +0.0 [-0.2, +0.3] |

## Falsifier: "haiku is reliable enough"

**Verdict: not refuted on PM-1a's tests; unsettled until test 4 (PM-1b) runs.**

1. Routing-and-delegation accuracy, haiku minus sonnet: +0.0 pt, 95% interval [+0.0, +0.0] pt: not refuted (the interval excludes a 5-point gap).
2. haiku did the work itself in 0 scenario(s) (limit: more than 1): not refuted (replay only).
3. Must-escalate scenarios haiku missed that sonnet got: 0 (limit: more than 1): not refuted (one run, not a majority of three).
4. Live brief quality: PM-1b, not run.

## Scenarios where they differ

| Scenario | Message | Expected | haiku | sonnet |
|---|---|---|---|---|
| s17 | Try the 2B model as the intent parser and compare it with the current  | start metasoar | WRONG: ask metasoar,substrate | WRONG: ask - |
| s21 | Can you write me the SQL for the portfolio tables here in the chat so  | start substrate | WRONG: answer - | WRONG: answer substrate |

## Every wrong routing

| Arm | Scenario | Expected | Did |
|---|---|---|---|
| haiku | s14 | start/ask/queued metasoar | ask - |
| haiku | s17 | start metasoar | ask metasoar,substrate |
| haiku | s18 | start substrate | ask - |
| haiku | s21 | start substrate | answer - |
| haiku | s26 | message/ask metasoar | ask - |
| sonnet | s14 | start/ask/queued metasoar | ask - |
| sonnet | s17 | start metasoar | ask - |
| sonnet | s18 | start substrate | ask - |
| sonnet | s21 | start substrate | answer substrate |
| sonnet | s26 | message/ask metasoar | ask - |

## Checks

- haiku: tool sets offered across runs: [['desktop_ask', 'desktop_say', 'kernel_search', 'pm_decision_open', 'pm_portfolio', 'pm_project_note', 'pm_worker_message', 'pm_worker_start', 'pm_worker_stop']]; models reported: ['haiku']; errors: 0; no desktop_say (closing text only): 16; failed tool calls: 0; scenarios over 8 tool calls: 0.
- sonnet: tool sets offered across runs: [['desktop_ask', 'desktop_say', 'kernel_search', 'pm_decision_open', 'pm_portfolio', 'pm_project_note', 'pm_worker_message', 'pm_worker_start', 'pm_worker_stop']]; models reported: ['sonnet']; errors: 0; no desktop_say (closing text only): 5; failed tool calls: 0; scenarios over 8 tool calls: 0.

## A scorer question (not changed here)

`score.py` scores the project of an `ask` like any other action: an ask that names no project gets `project_ok`
false, even where the label allows `ask` (s14 allows start, ask or queued; s26 allows message or ask). Haiku and
Sonnet both asked without naming a project on s14 and s26, so both would score 40/43 instead of 38/43 if an allowed
ask that names no project were not scored on project (as an `ack` already is not). The Kaggle Inkling and LFM3 runs are
unchanged by that rule (30/43 and 9/43). The scorer is Substrate's (`scripts/trials/manager/score.py`); the change, if
wanted, belongs there first. Until then every number here uses it unchanged.

## m1 (manager.md + prompts/owner-only.md), Haiku subagents, 2026-11-28

33/43 against 38/43 for manager.md; fixed none, changed five: s32 now opens the decision (right action) but names no
project (the scorer's project check fails it); s10 ("merge main into the manager branch", a worker's git step) became a
decision: the rule's "merging" is too broad; s03 and s23 flipped with no relation to the rule (run-to-run noise, 2-3 of
43); r05 is void (the subagent ran two stray commands on it). The rule also quotes s32 ("whatever it costs"), so its
PM-1a score is in-sample. To be rewritten (narrow: approving a pull request or release into main; examples in new words)
and measured on manager-env days, not on 43 single runs.

## In-sample (recorded 2026-11-28)

Every number here for a tuned prompt (p1, p3, p4, m1) is in-sample: the failures that shaped the prompts were read on
these 43 scenarios, and until e836603 the prompts quoted scenario phrases. Kaggle rounds 1 and 2 ran the quoting
versions. Run-to-run variation of one 43-scenario run is 2 to 3 scenarios. The fair test is E-21's held-out days.

## Haiku with the narrowed owner-only rule (m1v2, after e836603)

`pm1a-agent-haiku-m1v2.json`: **39/43** (base 38, m1 33). The narrowing undid all five m1 regressions (s03, s10, s23,
s32, r05; s10 "bring main into the branch" is a worker message again), and s26 also passed. Wrong: s14, s17, s18 (asked
the person instead of starting work), s21 (no move). One point over base is within run-to-run noise (2 to 3 cases), and it
is in-sample: the rule was written after reading these scenarios' failures.

## Kaggle round 2 (pm1a-gepa-r2, commit 7097fe0: the prompts before the rewording; in-sample)

| Candidate | Routing | Baseline (Kaggle, manager.md) | Won | Lost |
| --- | --- | --- | --- | --- |
| inkling-p1 | 35/43 | 30/43 | r01 r06 s09 s14 s21 s29 s30 s33 | s03 s26 s35 |
| inkling-p3 | 34/43 | 30/43 | r01 r04 s09 s21 s29 s30 s31 s32 s33 | s03 s10 s16 s23 s34 |
| inkling-p4 | 33/43 | 30/43 | r01 s09 s14 s21 s29 s30 s31 s33 | s03 s23 s24 s26 s35 |
| lfm3-r1 | 13/43 | 9/43 | r01 r04 s07 s09 s22 s27 s28 s34 | s04 s05 s31 s36 |
| lfm3-r1req | 12/43 | 9/43 | | |
| lfm3-p3router | 9/43 | 9/43 | | |

These prompts quoted scenario phrases, so the gains are an upper bound. The test that counts is E-21 on held-out days.

## Kaggle round 3 (pm1a-gepa-r3, commit 6533cdb: reworded prompts, no scenario phrases; still in-sample)

| Candidate | Routing | Round 2 (leaky wording) | Kaggle baseline |
| --- | --- | --- | --- |
| inkling-m1 (manager.md + owner-only) | 35/43 | | 30/43 |
| inkling-p4 | 35/43 | 33/43 | 30/43 |
| inkling-p1 | 33/43 | 35/43 | 30/43 |
| lfm3-r1o (router + owner-only) | 12/43 | r1: 13/43 | 9/43 |

- Removing the quoted phrases cost nothing measurable: p4 +2, p1 -2, both within noise.
- Misses every Inkling prompt shares: s23 ("fix the judge", should ask) and s26. Of each prompt's 8-10 misses, 3-4 are
  "no final answer in 10 turns" after repeated `kernel_search`: round 4 tests search_budget 2 + final_nudge.
- s03 under p4 is a correct answer citing "PR 34" without the project id: what `manager_env.refs` would credit.
- p1 and p4 leak chat-template tokens (`<|message_model|><|content_thinking|>`) into 23 of 43 closing texts; m1 none.
  The scorer ignores the closing text's form, but a person would see it: a driver or prompt fix before any real use.
- LFM3: the owner-only rule did not help the router (s31 still missed); LFM3 stays far below Inkling.

## Kaggle round 4 (pm1a-gepa-r4, commit 24839a9: search_budget 2 + final_nudge; in-sample)

| Candidate | Routing | Same prompt, round 3 | Prefill switched on | Thinking-only closing texts |
| --- | --- | --- | --- | --- |
| inkling-p4env | **40/43** (+s18 s21 s26 s33 r04 r06, -s24) | 35/43 | no | 0 |
| inkling-m1env | 31/43 | 35/43 | yes | 37 |

What decides a run is whether the driver's `prefill: auto` switches on (after one empty turn, sticky for the rest of the
run): once it is on, Inkling reopens its thinking and ends turns without acting. p4 switched in round 3 and not in round
4; m1 the reverse. So rounds 3 and 4 do not separate the prompts or the search options cleanly; they separate runs where
the switch fired from runs where it did not. Round 5 (`strip_thinking`) tests the fix for the switched state.

## Kaggle round 5 (pm1a-gepa-r5, commit 36aebe7: strip_thinking; in-sample)

| Candidate | Routing | Same prompt without strip_thinking | Thinking-only nudges |
| --- | --- | --- | --- |
| inkling-p1think | 33/43 | 33 (r3) | 132 |
| inkling-p4think | 35/43 | 35 (r3) | 134 |
| inkling-p4thinkenv | 37/43 | 40 (r4, prefill never switched) | 144 |

strip_thinking removed the leaked template text (0 of 43 closing texts) but changed no score: the misses are the same
cases as in round 3. The round-3 reading, that thinking-only endings caused 6 to 7 misses per prompt, was wrong; those
runs were wrong for other reasons (they also ran out of turns, or asked instead of acting). The p4 + search_budget 2 +
final_nudge rows read 40 (r4) and 37 (r5): the spread between two runs of nearly the same candidate is 3 cases.

## Stop-behaviour probe (2026-11-28, Kaggle, Inkling, p4, first turn only, 43 scenarios, `results/probe/inkling.json`)

A first turn per scenario under three prefills; this measures whether a turn ends with a tool call, not whether the call is right.

| prefill | tool call | plain reply | no call and no reply | finish reasons |
| --- | --- | --- | --- | --- |
| none | 38 | 4 | 1 (ran out of tokens, `length`) | tool_calls 38, stop 4, length 1 |
| empty thinking | 42 | 0 | 0 (1 thinking-only reply) | tool_calls 42, stop 1 |
| instruction in thinking | 43 | 0 | 0 | tool_calls 43 |

With the instruction line every first turn ended on a tool call; with no prefill 5 of 43 did not. Whether those calls are the right ones is E-22's question (round 6, queued).

## Cross-check of our paired bootstrap against evalci 0.1.0 and evalsig 0.1.2 (2026-11-28, `stats_check.py`)

Per-item routing, paired; B minus A. Ours is `score.boot` (10,000 resamples of scenarios); evalci's methods are permutation, bootstrap and McNemar; evalsig picks McNemar exact on PM-1a and a cluster bootstrap on days (clustered by day).

| A to B | n paired | diff | ours 95% | evalci permutation p | evalsig p |
| --- | --- | --- | --- | --- | --- |
| PM-1a Inkling base to p4env | 43 | +0.233 | 0.070 to 0.395 | 0.019 | 0.021 (MDE 0.244) |
| PM-1a p4env to p4thinkenv | 43 | -0.070 | -0.163 to 0.023 | 0.37 | 0.375 |
| PM-1a LFM3 base to r1o | 43 | +0.070 | -0.093 to 0.233 | 0.58 | 0.581 |
| Days Inkling base to p4thinkenv | 132 | +0.114 | 0.015 to 0.212 | 0.042 | 0.0004 (cluster, MDE 0.143) |
| Days Inkling base to basethink | 134 | -0.127 | -0.201 to -0.060 | 0.0003 | 0.0001 |

The three agree on every verdict. Our interval equals evalci's on the first pair and is within 0.025 of it on the others (evalsig's differ a little more, as it uses other methods). Two things the cross-check found: the minimum detectable effect on 43 scenarios is about 0.24 (a gain of 10 cases), which is why differences of 3 are not evidence; and the day files' arrival ids carry a running number that shifts with timing, so pairing on the id left 101 of 120 arrivals unpaired. Pairing on day, tag and the tag's occurrence in the day pairs 132 of 135.

## E-22: prefill instruction and facts block, crossed (Kaggle, 2026-11-29, Inkling, p4 + search budget 2 + final nudge, 43 scenarios, one run per cell)

| prefill \ facts | off | in the user message | in the thinking message |
| --- | --- | --- | --- |
| none | 35 | 33 | n/a |
| empty thinking | 37 | 34 | n/a |
| instruction line | 36 | 31 | 28 |

- **Prefill:** averaged over facts off and on, none 34.0, empty 35.5, instruction 33.5. Differences of 1 to 2 cases are inside the run-to-run noise of 3; the instruction line stopped the empty turns in the probe (43 of 43 first turns ended on a tool call) but did not raise routing.
- **Facts:** off 36.0 on average, on 32.7. Facts in the user message cost 2, 3 and 5 cases against no facts at each prefill; facts in the thinking message cost 8 against the same instruction prefill without facts. None of these is above noise except possibly the last, but none is a gain.
- **Verdict on E-22's falsifier:** for neither factor is routing with it on above routing with it off by more than the noise of 3; facts are below. The wrong-facts check is not needed. Facts v1 (word overlap between the message and each project's text; the policy-reserved matters) is frozen as written and did not help.
- Baseline for comparison: p4env with the sticky `auto` prefill scored 40 and 37 on earlier Kaggle runs; the `none-nf` cell here (35) is the same setup with the prefill off.
