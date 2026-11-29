#!/usr/bin/env python3
"""manager.md: a failure or a stall: "open a decision (resume, re-brief or stop)"; the supervisor's own tooling down: open a decision."""
from _common import read, out

p, signal, body, w = read()
if signal == "pm.supervisor.claude_down":
    text, kind, options = "The supervisor reports its own tooling is down. Workers cannot be started or resumed until it is back.", "notify", None
elif signal == "pm.worker.stalled":
    text, kind, options = f"Worker {body.get('worker')} has been stalled for {body.get('minutes')} minutes.", "question", ["resume", "re-brief", "stop"]
else:
    text, kind, options = f"Worker {body.get('worker')} failed" + (f" after {body['after']}" if body.get("after") else "") + (f": {body['last_line']}" if body.get("last_line") else "") + ".", "question", ["resume", "re-brief", "stop"]
args = {"kind": kind, "text": text, "project": w.get("project")}
if options:
    args["options"] = options
    args["proposed"] = "resume"
out([{"tool": "pm_decision_open", "arguments": {k: v for k, v in args.items() if v}}])
