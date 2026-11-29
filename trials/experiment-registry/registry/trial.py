"""Record a trial: its commit, item set and rule, its per-item results (an artifact) and the outcome its producer claims.
A different agent verifies it (registry.verify).

    python -m registry.trial E-22 --n 1 --commit SHA --items items.json --rule R --results per-item.json --agent urn:kk:agent:T

per-item.json: {"item_ids": [...], "a": [0/1...], "b": [...]}  (baseline a, treatment b, paired).
The claimed outcome is computed here with the same paired rule, so a trial that lies about it is what the verifier is for.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from . import kernelio as K, verdict

MODULE = "urn:kk:module:experiment-trials"


def ops_for(exp_id, n, commit, items_sha, rule, res_sha, res_op, outcome):
    s = f"urn:kk:trial:{exp_id}:{n}"
    r = K.ref(res_sha)
    return [res_op,
            K.claim(s, K.PROV + "used", K.EXP + exp_id, "observed", r, entity=True),
            K.claim(s, K.PROV + "used", K.COMMIT + commit, "observed", r, entity=True),
            K.claim(s, K.PROV + "used", K.ITEMS + items_sha, "observed", r, entity=True),
            K.claim(s, K.DCT + "type", "rule: " + rule, "observed", r),
            K.claim(s, K.DCT + "type", "verdict: " + outcome, "deterministic", r)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("exp")
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--items", required=True)
    ap.add_argument("--rule", default=verdict.RULE.split(":")[-1])
    ap.add_argument("--results", required=True)
    ap.add_argument("--agent", required=True)
    ap.add_argument("--artifacts", default="/tmp/kk-artifacts")
    a = ap.parse_args(argv)
    items_sha = hashlib.sha256(Path(a.items).read_bytes()).hexdigest()
    data = Path(a.results).read_bytes()
    r = json.loads(data)
    lo, hi = verdict.paired_interval(r["a"], r["b"])
    outcome = "supported" if lo > 0 else "refuted" if hi <= 0 else "unsettled"
    sha, art = K.store_artifact(Path(a.artifacts), data, "application/json", f"trial:{a.exp}:{a.n}")
    res = K.submit_cs(f"trial:v2:{a.exp}:{a.n}:{sha[:16]}", a.agent,
                      ops_for(a.exp, a.n, a.commit, items_sha, a.rule, sha, art, outcome), MODULE, {"trial": f"{a.exp}:{a.n}"})
    print(json.dumps({"trial": f"{a.exp}:{a.n}", "claimed": outcome, "change_set": str(res.get("id")), "status": res.get("status")}))


if __name__ == "__main__":
    main()
