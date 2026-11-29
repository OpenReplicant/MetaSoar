#!/usr/bin/env python3
"""manager.md: "A worker finished: start a judge worker (kind judge) on its branch; the person is told only after the verdict." """
from _common import read, out

p, signal, body, w = read()
project = w.get("project")
branch = w.get("branch") or "its branch"
pr = (body.get("refs") or {}).get("pr")
out([{"tool": "pm_worker_start", "arguments": {
    "project": project, "runner": "local", "kind": "judge",
    "objective": f"Judge worker {body.get('worker')}'s finished work on {branch}: does it do what its brief says ({w.get('brief', 'see the portfolio')}), and do its checks pass?",
    "output": "A verdict, pass or fail with the reasons, as a comment on " + (f"pull request {pr}" if pr else "the draft pull request"),
    "boundaries": "Read-only on the branch. Do not merge, tag, release or change settings.",
    "done_when": "The verdict is written.",
    "context": f"Worker {body.get('worker')} on {project} finished" + (f" with pull request {pr}." if pr else ".")}}])
