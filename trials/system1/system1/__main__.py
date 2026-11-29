"""python -m system1 check SKILL_DIR      validate system1.yaml
   python -m system1 decide SKILL_DIR [--statuses proposed,active] < state.json   one decision, printed as JSON
   python -m system1 test SKILL_DIR [--statuses proposed,active]    run tests/*.json vectors (standard, section 10)"""
import argparse
import dataclasses
import json
import sys

from . import Runner, load


def main(argv=None):
    ap = argparse.ArgumentParser(prog="system1")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("skill")
    d = sub.add_parser("decide")
    d.add_argument("skill")
    d.add_argument("--statuses", default="active")
    t = sub.add_parser("test")
    t.add_argument("skill")
    t.add_argument("--statuses", default="proposed,active")
    a = ap.parse_args(argv)
    if a.cmd == "test":
        from .vectors import run_vectors
        res = run_vectors(a.skill, tuple(a.statuses.split(",")))
        for r in res:
            print(("PASS " if r["ok"] else "FAIL ") + r["name"] + ("" if r["ok"] else " : " + r["why"]))
        bad = sum(1 for r in res if not r["ok"])
        print(f"{len(res) - bad} passed, {bad} failed" + ("" if res else " (no vectors found in tests/)"))
        return 1 if bad or not res else 0
    if a.cmd == "check":
        problems = load(a.skill).check()
        for p in problems:
            print("problem:", p)
        print("ok" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    r = Runner(a.skill, statuses=a.statuses.split(","))
    print(json.dumps(dataclasses.asdict(r.decide(json.load(sys.stdin)))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
