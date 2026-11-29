"""Test vectors for a System 1 skill (standard, section 10): tests/*.json, each a list of vectors or one vector.

    {"name": "...", "state": {"message": "..."}, "portfolio": "portfolio.json",
     "expect": {"policy": "judge-finished-worker", "min_confidence": 0.9, "calls": ["pm_worker_start"], "args": {"pm_worker_start": {"kind": "judge"}}}}
    {"name": "...", "state": {...}, "expect": {"fallback": true}}

`portfolio` names a file in tests/ merged into the state as `portfolio`. `calls` is the exact list of tool names the policy makes;
`args` checks a subset of a call's arguments. A vector passes when every stated expectation holds."""
from __future__ import annotations

import glob
import json
import os

from .runner import Runner


def run_vectors(skill: str, statuses=("proposed", "active")) -> list[dict]:
    runner = Runner(skill, statuses=statuses)
    out = []
    for path in sorted(glob.glob(os.path.join(skill, "tests", "*.json"))):
        if os.path.basename(path).startswith("portfolio"):
            continue
        data = json.load(open(path))
        for i, v in enumerate(data if isinstance(data, list) else [data]):
            name = v.get("name") or f"{os.path.basename(path)}#{i}"
            state = dict(v["state"])
            if isinstance(v.get("portfolio"), str):
                state["portfolio"] = json.load(open(os.path.join(skill, "tests", v["portfolio"])))
            d = runner.decide(state)
            e, why = v.get("expect") or {}, []
            if e.get("fallback") and d.policy is not None:
                why.append(f"expected a fall back, got {d.policy}")
            if "policy" in e and d.policy != e["policy"]:
                why.append(f"expected policy {e['policy']}, got {d.policy}")
            if "min_confidence" in e and d.confidence < e["min_confidence"]:
                why.append(f"confidence {d.confidence} below {e['min_confidence']}")
            tools = [c["tool"] for c in d.calls]
            if "calls" in e and tools != e["calls"]:
                why.append(f"expected calls {e['calls']}, got {tools}")
            for tool, want in (e.get("args") or {}).items():
                got = next((c["arguments"] for c in d.calls if c["tool"] == tool), None)
                if got is None or any(got.get(k) != x for k, x in want.items()):
                    why.append(f"{tool} arguments {got} do not include {want}")
            out.append({"name": name, "ok": not why, "why": "; ".join(why)})
    return out
