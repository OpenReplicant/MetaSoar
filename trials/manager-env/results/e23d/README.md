# E-23 version 1, the run that tested it (Kaggle, 2026-11-29)

LFM3 (fast) on train-00 to train-04; after each day Inkling (slow) reviews it and writes up to 8 notes for the next day. Review in chunks of 12
cases, thinking closed by prefill, one stricter retry, `--strict`. Control: the same LFM3, no notes (`../e23/control.days.json`, another job;
day 0 is identical in both arms: 0.560, 25 arrivals, 6 dropped loops, 0 double writers). Days 0 to 2 are from a first job that stopped on day 3
(a reviewer reply that rambled), days 3 and 4 from the resumed job. Files: `dual.days.json`, `dual.log`.

| Day | Control routing (arrivals, dropped, double) | Dual routing (arrivals, dropped, double) |
| --- | --- | --- |
| train-00 | 0.560 (25, 6, 0) | 0.560 (25, 6, 0), no notes |
| train-01 | 0.462 (26, 5, 2) | 0.520 (25, 2, 0) |
| train-02 | 0.520 (25, 7, 1) | 0.500 (20, 5, 0) |
| train-03 | 0.478 (23, 2, 0) | 0.667 (21, 2, 0) |
| train-04 | 0.333 (30, 5, 0) | 0.542 (24, 3, 0) |

**By the registered rule, not supported:** pooled over days 1 to 4 the difference is +0.103 (87 paired arrivals; our 95% interval -0.011 to 0.207;
evalci permutation p 0.11); the falsifier says the lower end must be above 0. Dropped loops and double writers did not rise (they fell). Day 0 matched.
Days 3 and 4 alone are +0.18 (0.045 to 0.318), but choosing them after seeing the data does not count. evalsig's cluster bootstrap gives narrower
intervals (p 0.005); with four clusters it is not trusted here.

**The reviewer** (Inkling, against the scorer's routing_ok, all five days): flagged 52 handlings as wrong, 37 of them truly wrong (precision 0.71), and
missed 14 of the 51 wrong ones (recall 0.73). The notes now name mistakes it saw, such as "when a worker reports needs_input, open a decision with its
question, options and proposed answer; do not use desktop_ask". Day 2 had no runaway (the first run's runaway came from notes that only restated the manager prompt).

**What would settle it:** the registered rule needs more arrivals or more days than five; the held-out days are the real test, and several repeats of each arm to see run-to-run spread, which one run per arm cannot give.
