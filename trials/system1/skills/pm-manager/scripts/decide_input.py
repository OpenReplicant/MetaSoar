#!/usr/bin/env python3
"""manager.md: "A worker needs input: open a decision with its question, options and proposed answer." """
from _common import read, out

p, signal, body, w = read()
q = body.get("question")
if isinstance(q, dict):
    text, options, proposed = q.get("text") or body.get("summary") or "", q.get("options"), q.get("proposed")
else:
    text, options, proposed = q or body.get("summary") or "", body.get("options"), body.get("proposed")
args = {"kind": "question", "project": w.get("project"), "text": f"Worker {body.get('worker')} asks: {text}"}
if options:
    args["options"] = options
if proposed:
    args["proposed"] = proposed
out([{"tool": "pm_decision_open", "arguments": {k: v for k, v in args.items() if v}}])
