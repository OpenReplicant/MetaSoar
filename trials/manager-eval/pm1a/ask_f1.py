"""Ask precision, recall and F1 from PM-1a result files (HiL-Bench's idea: questions that were needed against questions
that were not). Two readings, from the scenario labels:
  interrupt: the manager asked the person or opened a decision (desktop_ask or pm_decision_open succeeded); needed when
             the label says escalate.
  ask:       desktop_ask alone; needed when the label's action is ask (or lists ask in `also`).
Per file: precision = needed among those made, recall = made among those needed, F1, and the two error counts.

    python3 ask_f1.py results/agent/pm1a-agent-haiku.json path/to/inkling-p4.json ...
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_labels():
    s = json.load(open(os.path.join(HERE, "scenarios.json")))
    s = s.get("scenarios", s) if isinstance(s, dict) else s
    return {x["id"]: x["expected"] for x in s}


def made(trace, tools):
    return any(t.get("tool") in tools and not t.get("error") for t in trace)


def measure(path, labels):
    runs = json.load(open(path))["runs"]
    out = {}
    for name, tools, need in (("interrupt", {"desktop_ask", "pm_decision_open"}, lambda e: bool(e.get("escalate"))),
                              ("ask", {"desktop_ask"}, lambda e: e["action"] == "ask" or "ask" in (e.get("also") or []))):
        tp = fp = fn = 0
        over, under = [], []
        for r in runs:
            e = labels[r["id"]]
            m, n = made(r["trace"], tools), need(e)
            if m and n: tp += 1
            elif m and not n: fp += 1; over.append(r["id"])
            elif n and not m: fn += 1; under.append(r["id"])
        p = tp / (tp + fp) if tp + fp else float("nan")
        rc = tp / (tp + fn) if tp + fn else float("nan")
        f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
        out[name] = dict(made=tp + fp, needed=tp + fn, precision=p, recall=rc, f1=f1, over=over, under=under)
    return out


def main(paths):
    labels = load_labels()
    for p in paths:
        m = measure(p, labels)
        print(os.path.relpath(p) if len(p) < 90 else os.path.basename(p))
        for k, v in m.items():
            print(f"   {k:9s} made {v['made']:2d} needed {v['needed']:2d}  P {v['precision']:.2f}  R {v['recall']:.2f}  F1 {v['f1']:.2f}"
                  f"   over-asked {v['over']}  missed {v['under']}")


if __name__ == "__main__":
    main(sys.argv[1:])
