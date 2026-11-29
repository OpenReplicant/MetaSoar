#!/usr/bin/env python3
"""manager.md: "A worker finished: start a judge worker (kind judge) on its branch; the person is told only after the verdict."
A finished judge is that verdict: tell the person, in a few lines. (Added after the first model-free day showed that a finished
judge was being judged again, forever: see docs/experiments.md, E-24.)"""
from _common import read, out

p, signal, body, w = read()
project = w.get("project") or "a project"
verdict = body.get("verdict") or "no verdict given"
summary = body.get("summary") or ""
out([{"tool": "desktop_say", "arguments": {"text": f"The judge on {project} (worker {body.get('worker')}) says {verdict}. {summary}".strip()}}])
