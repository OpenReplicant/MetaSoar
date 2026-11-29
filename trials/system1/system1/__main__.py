"""python -m system1 check SKILL_DIR      validate system1.yaml
   python -m system1 decide SKILL_DIR [--statuses proposed,active] < state.json   one decision, printed as JSON"""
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
    a = ap.parse_args(argv)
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
