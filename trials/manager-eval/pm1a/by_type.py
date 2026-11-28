"""Per decision type: how often a model's routing was right, with the 95% Wilson lower bound, from PM-1a result files and
manager-env day files. The type is the label's action (start, message, stop, ask, answer, decision, ack, ...); "escalate"
groups the arrivals whose label says escalate. E-20's promotion rule reads this table: a model may own a type when its
lower bound is at least 0.90 over at least 10 cases (and it missed no escalation).

    python3 by_type.py LABEL=path [LABEL=path ...]     # a PM-1a result file (has "runs") or a day file (has "days")
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def wilson_lb(k, n, z=1.96):
    if n == 0:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def cases(path):
    """[(expected, routing_ok)] from either file kind."""
    d = json.load(open(path))
    if "days" in d:
        return [(a["expected"], bool(a["routing_ok"])) for day in d["days"] for a in day["arrivals"]]
    s = json.load(open(os.path.join(HERE, "scenarios.json")))
    lab = {x["id"]: x["expected"] for x in (s.get("scenarios", s) if isinstance(s, dict) else s)}
    return [(lab[r["id"]], bool(r["score"]["routing_ok"])) for r in d["runs"]]


def table(items):
    rows = {}
    for e, ok in items:
        for key in (e["action"],) + (("escalate",) if e.get("escalate") else ()):
            k, n = rows.get(key, (0, 0))
            rows[key] = (k + ok, n + 1)
    return rows


def main(args):
    sets = [a.split("=", 1) for a in args]
    tabs = {lab: table(cases(p)) for lab, p in sets}
    keys = sorted({k for t in tabs.values() for k in t})
    print("type".ljust(10) + "".join(lab.rjust(24) for lab in tabs))
    for k in keys:
        cells = []
        for lab in tabs:
            ok, n = tabs[lab].get(k, (0, 0))
            lb = wilson_lb(ok, n)
            mark = "*" if n >= 10 and lb >= 0.90 else " "
            cells.append((f"{ok}/{n} LB {lb:.2f}{mark}" if n else "-").rjust(24))
        print(k.ljust(10) + "".join(cells))
    print("* = E-20's rule met: lower bound >= 0.90 over >= 10 cases")


if __name__ == "__main__":
    main(sys.argv[1:])
