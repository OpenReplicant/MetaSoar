# E-24 model-free smoke (2026-11-29, local, no model: unhandled arrivals get an empty turn)

Train days 00 to 04 with `skills/pm-manager` (policies `proposed`, run as shadow-off): of 103 arrivals the policies took 24 (23%), all 24 routed
correctly: ack-quiet-event 7, decide-needs-input 5, decide-supervisor-down 5, judge-finished-worker 3, tell-judge-verdict 3, decide-worker-failed 1.
This clears two of E-24's checks (handled share at least 10%, routing among handled at least 0.90). It says nothing about day routing or owner
wait: with no model, no worker is ever started, so the day does not develop as it would with one, and the arrival mix differs. The first run of
this smoke found the judge loop (see the E-24 row in docs/experiments.md).
