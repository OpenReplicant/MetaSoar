"""Cross-check of our paired bootstrap (score.boot) against two libraries, on per-item routing results already in hand.

    /path/to/venv/bin/python stats_check.py A=path B=path [A2=path B2=path ...] [--days]

Each argument pair is LABEL_A=file LABEL_B=file; the files are PM-1a runs (gepa.py / replay.py: {"runs": [{"id", "score"}]}) or
tier 2 days (run_day.py: {"days": [{"arrivals": [{"id", "routing_ok"}]}]}, items paired by arrival id, clustered by day).
For each pair: our 95% interval of mean(B) - mean(A), evalci's permutation, bootstrap and McNemar results, evalsig's verdict.
Needs `pip install evalci evalsig` (not a dependency of anything else here). Writes nothing."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import score as S  # noqa: E402


DAYS = None  # set by --days=a,b: only these days of a tier 2 file


def items(path):
    d = json.load(open(path))
    if DAYS and "days" in d:
        d = {**d, "days": [x for x in d["days"] if x["id"] in DAYS]}
    if "runs" in d:
        return {r["id"]: (1.0 if r["score"]["routing_ok"] else 0.0, "pm1a") for r in d["runs"]}
    # the arrival id carries a running number that shifts with timing; pair on day, tag and the tag's occurrence in the day
    out = {}
    for day in d["days"]:
        seen = {}
        for a in day["arrivals"]:
            k = seen[a["tag"]] = seen.get(a["tag"], -1) + 1
            out[f"{day['id']}/{a['tag']}#{k}"] = (1.0 if a["routing_ok"] else 0.0, day["id"])
    return out


def compare(la, pa, lb, pb):
    import evalci
    import evalsig
    A, B = items(pa), items(pb)
    ids = sorted(set(A) & set(B))
    a = [A[i][0] for i in ids]
    b = [B[i][0] for i in ids]
    clusters = [A[i][1] for i in ids]
    lo, hi = S.boot(lambda xs: sum(xs) / len(xs), b, a)
    out = {"pair": f"{la} -> {lb}", "n_paired": len(ids), "unpaired_A": len(A) - len(ids), "unpaired_B": len(B) - len(ids),
           "mean_A": sum(a) / len(a), "mean_B": sum(b) / len(b), "ours": {"diff": sum(b) / len(b) - sum(a) / len(a), "ci": (lo, hi)}}
    import numpy as np
    ev = {}
    for m in ("permutation", "bootstrap", "mcnemar"):
        try:
            r = evalci.compare(np.array(a), np.array(b), method=m, random_state=1)  # its delta is A - B; flipped to B - A here
            ev[m] = {"diff": round(-r.delta, 4), "ci": (round(-r.ci[1], 4), round(-r.ci[0], 4)), "p": round(r.p_value, 4)}
        except Exception as e:  # a library's API shifting is a finding, not a crash
            ev[m] = f"{type(e).__name__}: {e}"[:200]
    out["evalci"] = ev
    try:
        fa = evalsig.RunFrame("a", la, "routing", "routing_ok", [evalsig.ItemResult(i, x, c) for i, x, c in zip(ids, a, clusters)])
        fb = evalsig.RunFrame("b", lb, "routing", "routing_ok", [evalsig.ItemResult(i, x, c) for i, x, c in zip(ids, b, clusters)])
        r = evalsig.compare(fa, fb, cluster="cluster" if len(set(clusters)) > 1 else None)
        out["evalsig"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in vars(r).items()
                          if isinstance(v, (int, float, str, bool, tuple))}
    except Exception as e:
        out["evalsig"] = f"{type(e).__name__}: {e}"[:300]
    return out


def main(argv):
    global DAYS
    for x in argv:
        if x.startswith("--days="):
            DAYS = set(x.split("=", 1)[1].split(","))
    args = [x for x in argv if "=" in x and not x.startswith("--")]
    for (la, pa), (lb, pb) in zip(*[iter(x.split("=", 1) for x in args)] * 2):
        print(json.dumps(compare(la, pa, lb, pb), indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
