#!/usr/bin/env python3
"""Observer: is this message a supervisor or worker event, and which kind? JSON in on stdin, JSON out.

Matches (label, confidence), from manager.md's own "Messages" section: progress report, worker needs input, worker finished,
worker limited, failed, stalled, supervisor down. Confidence is 1.0 for a recognised signal with its usual fields; lower
when a field that changes the right handling is present (a stall that has context, such as the person having asked to wait:
manager.md says that is not worth a question, which a rule cannot judge). A person's message matches nothing."""
import json
import re
import sys

state = json.load(sys.stdin)["state"]
text = state.get("message") or ""
m = re.match(r'\s*<channel signal="([^"]+)">\s*(.*?)\s*</channel>', text, re.S)
out = {"matches": [], "features": {"is_event": bool(m)}}
if m:
    signal = m.group(1)
    try:
        body = json.loads(m.group(2) or "{}")
    except ValueError:
        body = {}
    out["features"].update(signal=signal, kind=body.get("kind"), worker=body.get("worker"), keys=sorted(body))
    def add(label, conf=1.0):
        out["matches"].append({"match": label, "confidence": conf})
    if signal == "pm.worker.finished":
        add("judge_finished" if body.get("kind") == "judge" else "worker_finished")
    elif signal == "pm.worker.needs_input" or (signal == "pm.worker.report" and body.get("kind") == "needs_input"):
        add("needs_input")
    elif signal == "pm.worker.report" and body.get("kind") == "progress":
        add("quiet_event", 0.95)
    elif signal == "pm.worker.limited":
        add("quiet_event", 0.95)
    elif signal == "pm.worker.failed":
        add("worker_failed")
    elif signal == "pm.worker.stalled":
        add("stalled", 0.4 if body.get("context") else 1.0)
    elif signal == "pm.supervisor.claude_down":
        add("supervisor_down")
json.dump(out, sys.stdout)
