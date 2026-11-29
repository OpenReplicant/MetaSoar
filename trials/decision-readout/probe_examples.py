"""E-25's first check: does d1-2B's /v1/systemone use in-context examples at all?

Three slices x N cases (default 20), one read each in the case's own option order, under:
  zero          the case as is (E-04a's read)
  instr_k4      four labelled examples from other families of the same slice, appended to `instructions`
  state_k4      the same four examples under a key `examples` in the `state`
  instr_k4_bad  the same examples with every label replaced by one fixed wrong-for-most option (a control: if the model uses
                examples, its answers move toward that label; if it ignores them, nothing changes)
Prints per variant: accuracy, how often the answer differs from zero, how often the answer is the planted label, mean top probability.
This is a probe of the interface on a small set, not an accuracy result.

    python3 probe_examples.py --port 8083 --out results/probe-examples.json [--n 20] [--k 4]
"""
import argparse
import json
import os
import random
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "jevbench-ed50fe0", "cases")
SLICES = ["aegis2", "jailbreak_classification", "pubmedqa"]


def post(port, body, timeout=300):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/systemone", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def probs(d, case):
    a = d["answers"]["q"]
    if case.get("task_type") == "noul":
        p = float(a["noul"])
        return {"true": p, "false": 1 - p}
    return {k: float(v) for k, v in a["probabilities"].items()}


def example_text(ex, label):
    st = json.dumps(ex["state"], ensure_ascii=False)
    return f"State: {st[:500]} -> Answer: {label}"


def ask(port, case, extra_instr="", state_examples=None):
    q = dict(case["question"])
    if extra_instr:
        q["instructions"] = (q.get("instructions") or "") + "\n\nLabelled examples:\n" + extra_instr
    st = case["state"]
    if state_examples:
        st = {**st, "examples": state_examples} if isinstance(st, dict) else {"state": st, "examples": state_examples}
    return probs(post(port, {"state": st, "questions": {"q": q}}), case)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8083)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--k", type=int, default=4)
    a = ap.parse_args()
    rng = random.Random(7)
    rows = []
    for s in SLICES:
        cases = [json.loads(l) for l in open(os.path.join(DATA, s + ".jsonl"))]
        fams = sorted({c["family_id"] for c in cases})
        rng.shuffle(fams)
        ev_f, ex_f = set(fams[: max(1, len(fams) // 2)]), set(fams[max(1, len(fams) // 2):])
        ev = [c for c in cases if c["family_id"] in ev_f][: a.n]
        pool = [c for c in cases if c["family_id"] in ex_f]
        options = list(ev[0]["question"]["criteria"]) if ev else []
        for c in ev:
            exs = rng.sample(pool, min(a.k, len(pool)))
            keys = list(c["question"]["criteria"])
            bad = keys[0] if keys else "true"
            try:
                z = ask(a.port, c)
                v = {"zero": z,
                     "instr_k4": ask(a.port, c, "\n".join(example_text(e, str(e["gold"])) for e in exs)),
                     "state_k4": ask(a.port, c, state_examples=[{"state": json.dumps(e["state"], ensure_ascii=False)[:500], "answer": str(e["gold"])} for e in exs]),
                     "instr_k4_bad": ask(a.port, c, "\n".join(example_text(e, bad) for e in exs))}
                rows.append({"slice": s, "case": c["case_id"], "gold": str(c["gold"]).lower() if c.get("task_type") == "noul" else c["gold"], "bad": bad,
                             "reads": {k: {"top": max(p, key=p.get), "p": max(p.values())} for k, p in v.items()}})
            except Exception as e:   # a failed request is a finding: does the endpoint reject extra text or fields?
                rows.append({"slice": s, "case": c["case_id"], "error": f"{type(e).__name__}: {e}"[:200]})
            print(rows[-1]["case"], "ok" if "reads" in rows[-1] else rows[-1]["error"], flush=True)
    ok = [r for r in rows if "reads" in r]
    summary = {"n_cases": len(ok), "errors": len(rows) - len(ok)}
    for var in ("zero", "instr_k4", "state_k4", "instr_k4_bad"):
        t = [r["reads"][var] for r in ok]
        summary[var] = {"accuracy": sum(1 for r in ok if str(r["reads"][var]["top"]) == str(r["gold"])) / max(1, len(ok)),
                        "differs_from_zero": sum(1 for r in ok if r["reads"][var]["top"] != r["reads"]["zero"]["top"]) / max(1, len(ok)),
                        "is_planted_label": sum(1 for r in ok if r["reads"][var]["top"] == r["bad"]) / max(1, len(ok)),
                        "mean_top_p": sum(x["p"] for x in t) / max(1, len(t))}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump({"summary": summary, "rows": rows}, open(a.out, "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
