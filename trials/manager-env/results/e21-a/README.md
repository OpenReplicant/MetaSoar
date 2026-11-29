# E-21 round A, train days (Kaggle `e21-train-a`, commit 13e6747; the baseline is `../e21-base/`)

Temperature 0, 2x T4. Pooled routing is over arrivals (the number of arrivals differs between runs because started workers
send events); per-day means are in the logs. All of it is train-day, in-sample.

| Inkling, days 00-04 | Routing (pooled) | Dropped loops | Double writers | Per-day change vs base |
| --- | --- | --- | --- | --- |
| base: `manager.md` | 92/135 = 0.68 | 15 | 6 | |
| basethink: `manager.md` + strip_thinking | 75/135 = 0.56 | 15 | 6 | -0.13 -0.02 -0.19 -0.14 -0.12 |
| p4thinkenv: p4 + strip_thinking + search_budget 2 + final_nudge | **125/154 = 0.81** | 7 | 9 | +0.05 +0.29 +0.01 +0.26 +0.11 |

| LFM3, days 00-09 | Routing | Dropped loops | Double writers | Arrivals |
| --- | --- | --- | --- | --- |
| base | 261/574 = 0.455 | 135 | 47 | 574 |
| r1 (one-call router) | 164/344 = 0.477 | 79 | 27 | 344 |

Reading: the candidate beats base on all five days, but `strip_thinking` alone is worse than base on all five, so it is
not a free fix; the candidate's gain comes from p4 and the search options. r1 cuts LFM3's runaway starts, not its
routing: the seven days without runaway starts score 0.46 (base) and 0.48 (r1).

## Per decision type (`trials/manager-eval/pm1a/by_type.py`; E-20's rule: 95% Wilson lower bound >= 0.90 over >= 10 cases)

Only one cell meets it: LFM3's one-call router on `ack` over the ten train days (88/88, lower bound 0.96). The router is
silent on 50% of all arrivals, and its silence is right on 88 of 173 (51%); it was silent on 85 of the 256 arrivals where
something was needed. So its `ack` result is recall without precision, and not evidence it can own the front desk.
Every other type for LFM3 has a lower bound under 0.70 (`answer` 0.32, `ask` 0.07, `decision` 0.12, `start` 0.16).
Inkling with p4 + search options reaches 0.84 on `decision` and 0.83 on `escalate` (days), 0.58 on `start`. No model meets
the rule on any other type, since the lower bound of 0.90 needs about 25 cases with no error.
