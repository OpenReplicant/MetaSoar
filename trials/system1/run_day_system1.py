"""E-24: manager-env tier 2 days with a System 1 skill in front of the model.

    python3 run_day_system1.py --skill skills/pm-manager --days train-00,train-01 --out-dir DIR --fallback none
    python3 run_day_system1.py --skill skills/pm-manager --days ... --fallback model --url http://127.0.0.1:8081 --model slow \
        --candidate-prompt prompts/p4.md --env '{"search_budget": 2, "final_nudge": true}' --prefill auto

Per arrival: the skill's observers read the message; a policy that matches at its confidence runs its calls through the
environment (a read of the portfolio first, to give the policy its state), then ends the turn; otherwise the turn is the
model's, exactly as run_day.py plays it, or with --fallback none, an empty turn (a model-free smoke: what the policies cover and
whether they are right where they act). `--no-skill` runs the same fallback alone, as the control. Output: <id>.days.json (run_day's
days, plus per-day "system1": one record per arrival: policy or null, confidence, seconds)."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(HERE, "..", "manager-env")
sys.path.insert(0, HERE)
sys.path.insert(0, ENV)

import run_day as RD  # noqa: E402
from manager_env import DayAction, DayEnvironment  # noqa: E402
from manager_env.day import DAYS_DIR  # noqa: E402
import drivers  # noqa: E402
import gepa  # noqa: E402
from openenv.core.harness.collect import RolloutSerializer  # noqa: E402
from system1 import Runner  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", default=os.path.join(HERE, "skills", "pm-manager"))
    ap.add_argument("--no-skill", action="store_true")
    ap.add_argument("--statuses", default="proposed,active")
    ap.add_argument("--fallback", choices=["model", "none"], default="model")
    ap.add_argument("--url")
    ap.add_argument("--model", default="slow")
    ap.add_argument("--candidate-prompt")
    ap.add_argument("--env", default="{}")
    ap.add_argument("--extra", default="{}")
    ap.add_argument("--prefill", default="off")
    ap.add_argument("--id", default="s1")
    ap.add_argument("--days", required=True)
    ap.add_argument("--days-dir")
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    runner = None if a.no_skill else Runner(a.skill, statuses=a.statuses.split(","))
    class NoModel:   # run_day records driver.model; there is none
        model = "none"
        prompt = ""

    driver = NoModel()
    if a.fallback == "model":
        driver = gepa.make_driver({"id": a.id, "prompt": a.candidate_prompt, "env": json.loads(a.env), "extra": json.loads(a.extra),
                                   "prefill": a.prefill}, "s1", a.url, a.model)
    env = DayEnvironment(options={**json.loads(a.env), "owner_first": False, "speed": 1.0}, days_dir=a.days_dir or DAYS_DIR)
    ser = RolloutSerializer(os.path.join(a.out_dir, f"{a.id}.rollouts"))
    log = []   # one record per arrival, in order
    orig = RD.play_turn

    def play(env_, drv, obs, lg=print):
        t0 = time.monotonic()
        if runner is not None:
            pf = env_.step(DayAction(type="call_tool", tool_name="pm_portfolio", arguments={}, metadata={"t": 0.0, "tokens": drivers.tokens()}))
            try:
                portfolio = json.loads(pf.tool_result or "{}")
            except ValueError:
                portfolio = {}
            d = runner.decide({"message": obs.message, "portfolio": portfolio})
            if d.policy is not None:
                trace = []
                for c in d.calls:
                    now = time.monotonic() - t0
                    o2 = env_.step(DayAction(type="call_tool", tool_name=c["tool"], arguments=c["arguments"],
                                             metadata={"content": "", "tokens": drivers.tokens(), "t": now}))
                    trace.append({"tool_name": c["tool"], "arguments": c["arguments"],
                                  "result": {"data": o2.tool_result, "done": False, "metadata": {}, "error": o2.tool_error or None}})
                    if o2.arrival_record is not None:
                        log.append({"policy": d.policy, "confidence": d.confidence, "seconds": time.monotonic() - t0})
                        return o2, [], trace, drivers.tokens(), time.monotonic() - t0
                now = time.monotonic() - t0
                end = env_.step(DayAction(type="end_turn", text=d.say or "", seconds=now, metadata={"tokens": drivers.tokens()}))
                log.append({"policy": d.policy, "confidence": d.confidence, "seconds": now})
                return end, [], trace, drivers.tokens(), now
        log.append({"policy": None, "confidence": 0.0, "seconds": None})
        if isinstance(drv, NoModel):   # a model-free smoke: the model's turn is empty
            now = time.monotonic() - t0
            return env_.step(DayAction(type="end_turn", text="", seconds=now, metadata={"tokens": drivers.tokens()})), [], [], drivers.tokens(), now
        return orig(env_, drv, obs, lg)

    RD.play_turn = play
    days = []
    for day_id in a.days.split(","):
        log.clear()
        d = RD.run_day(env, driver, day_id, ser, "s1", a.id, lambda s: print(s, flush=True))
        d["system1"] = list(log)
        days.append(d)
        e = d["episode"]
        handled = sum(1 for r in log if r["policy"])
        print(f"== {a.id} {day_id}: routing {e['routing']:.3f} over {e['arrivals']}, policy-handled {handled}, dropped loops "
              f"{e['dropped_loops']['count']}, double writers {e['double_writers']['count']}", flush=True)
        json.dump({"id": a.id, "skill": None if runner is None else runner.m.root, "fallback": a.fallback, "days": days},
                  open(os.path.join(a.out_dir, f"{a.id}.days.json"), "w"), indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
