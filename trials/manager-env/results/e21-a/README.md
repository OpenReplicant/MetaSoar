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
