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
- **The review step produced nothing on any day.** On days 0 and 1 the reviewer's reply was empty (0 verdicts parsed; most likely Inkling's thinking used its 6,000 tokens, the same failure the stop-behaviour probe measured), so the notes request was told "Today's mistakes: (none)" and wrote 8 rules from the manager prompt alone. On day 2 the review request failed with HTTP 400 (96 arrivals, probably over the context) and the notes stayed as day 1's. So this run did not test a slow model learning from a fast model's mistakes; it tested the manager prompt's own rules restated as 8 standing notes. Reviewer accuracy is undefined (no verdicts).
- **Day 2 blew up in the dual arm:** 96 arrivals against 25, almost all `world.*` events (progress 30, finished 27, judge 13): the fast model with those notes started many workers (11 double writers, 26 dropped loops), which the world answered with events. The notes are `manager.md`'s own rules ("start workers with a brief...", "open a decision for..."); that they made a model with no prior tendency to over-delegate do so is a finding about notes, not about the loop.
- **Routing on the other days** is higher in the dual arm by 0.02 to 0.13 (n of 21 to 26 each); pooled over days 1 to 4, 0.563 against 0.471, difference +0.092 (ours: -0.011 to 0.195; evalci permutation p 0.15; evalsig's cluster bootstrap by day, with four clusters, gives a narrower interval and p 0.0001, which I do not trust at that cluster count). Only 87 of the arrivals pair, as day 2's counts differ.

To rerun: review in chunks of at most 25 arrivals, with the instruction prefill so the reviewer answers instead of thinking (E-22's probe), check that verdicts parsed before using the notes, and several repeats of each arm.
