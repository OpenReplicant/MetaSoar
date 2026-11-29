# E-23 version 1: a slow model reviews a fast model's day and rewrites its notes (Kaggle 2x T4, 2026-11-29)

LFM3 (fast) plays train-00 to train-04 in order; Inkling (slow) reviews each day and writes at most 8 notes for the next. Control: the same
LFM3 with no notes. Files: `control.days.json`, `dual.days.json` (days 0 and 1 from the first job, days 2 to 4 from `e23-dual2`, which resumed
from day 1's notes), `dual.log`.

| Day | Control routing (arrivals, dropped loops, double writers) | Dual routing (arrivals, dropped, double) | Notes used |
| --- | --- | --- | --- |
| train-00 | 0.560 (25, 6, 0) | 0.577 (26, 6, 0) | none (the check: same within noise) |
| train-01 | 0.462 (26, 5, 2) | 0.591 (22, 4, 0) | 8 |
| train-02 | 0.520 (25, 7, 1) | 0.448 (**96**, **26**, **11**) | 8 |
| train-03 | 0.478 (23, 2, 0) | 0.524 (21, 2, 0) | 8 |
| train-04 | 0.333 (30, 5, 0) | 0.455 (22, 5, 0) | 8 |

**Not settled, and the falsifier's dropped-loops clause is met on one day.**
- **The review step failed again** on train-02 (HTTP 400, probably the request exceeding Inkling's context: 96 arrivals), so the notes stopped at day 1's; days 2 to 4 used them unchanged. The reviewer's accuracy against the scorer could not be computed for the same reason (its day 0 and 1 verdicts were not scored here; the summary line counted none).
- **Day 2 blew up in the dual arm:** 96 arrivals against 25, almost all `world.*` events (progress 30, finished 27, judge 13): the fast model with those notes started many workers (11 double writers, 26 dropped loops), which the world answered with events. The notes Inkling wrote are mostly `manager.md`'s own rules ("start workers with a brief...", "open a decision for..."); that they made a model with no prior tendency to over-delegate do so is a finding about notes, not about the loop.
- **Routing on the other days** is higher in the dual arm by 0.02 to 0.13 (n of 21 to 26 each); pooled over days 1 to 4, 0.563 against 0.471, difference +0.092 (ours: -0.011 to 0.195; evalci permutation p 0.15; evalsig's cluster bootstrap by day, with four clusters, gives a narrower interval and p 0.0001, which I do not trust at that cluster count). Only 87 of the arrivals pair, as day 2's counts differ.

To rerun: review in chunks of at most 25 arrivals, cap tokens, and several repeats of each arm.
