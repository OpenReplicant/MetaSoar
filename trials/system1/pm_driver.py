"""A PM-1a driver (trials/manager-eval/pm1a) that answers with a System 1 skill and nothing else: a message the skill's
policies take is handled by them (their calls go to the stub); any other message is a fall back, recorded as "no action".
Used for the local, model-free smoke of what rung 0 covers and how often it is right; the day run with a real fallback model is
run_day_system1.py."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "manager-eval", "pm1a"))

import stub_pm  # noqa: E402
from system1 import Runner  # noqa: E402


class System1Driver:
    def __init__(self, skill, statuses=("proposed", "active")):
        self.name = "system1:" + os.path.basename(os.path.abspath(skill))
        self.runner = Runner(skill, statuses=statuses)
        self.fallbacks = 0

    def info(self):
        return {"skill": self.runner.m.root, "statuses": list(self.runner.statuses)}

    def run(self, text, portfolio, trace_path):
        t0 = time.time()
        stub = stub_pm.Stub(portfolio, trace_path)
        d = self.runner.decide({"message": text, "portfolio": json.loads(json.dumps(stub.p))})
        attempts = []
        if d.policy is None:
            self.fallbacks += 1
        for c in d.calls:
            stub.call(c["tool"], c["arguments"])
            attempts.append(c["tool"])
        return {"final_text": d.say or "", "launch_ts": t0, "wall_s": time.time() - t0,
                "tokens": {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "total_input": 0, "cost_usd": 0.0, "turns": 0},
                "offered_tools": list(stub_pm.NAMES), "attempts": attempts, "error": None, "model": "none", "prefill": None,
                "system1": {"policy": d.policy, "confidence": d.confidence}}
