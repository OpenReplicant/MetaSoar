"""Register what an experiment will run, before it runs: the commit, the item set and the decision rule, on the experiment
`urn:kk:exp:<ID>` (which `registry.load` created from the register). Submitted in the review lane: a person approves it.

    python -m registry.register E-22 --commit SHA --items items.json --rule paired-bootstrap-0.95@1 --agent urn:kk:agent:X
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import kernelio as K, verdict

MODULE = "urn:kk:module:experiments"


def ops_for(exp_id, commit, items_sha, rule, art_sha, art_op):
    s = K.EXP + exp_id
    r = K.ref(art_sha)
    return [art_op,
            K.claim(s, K.PROV + "used", K.COMMIT + commit, "deterministic", r, entity=True),
            K.claim(s, K.PROV + "used", K.ITEMS + items_sha, "deterministic", r, entity=True),
            K.claim(s, K.DCT + "type", "rule: " + rule, "deterministic", r)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("exp")
    ap.add_argument("--commit", required=True)
    ap.add_argument("--items", required=True, help="the item list file; its sha256 is what is registered")
    ap.add_argument("--rule", default=verdict.RULE.split(":")[-1])
    ap.add_argument("--agent", required=True)
    ap.add_argument("--artifacts", default="/tmp/kk-artifacts")
    a = ap.parse_args(argv)
    data = Path(a.items).read_bytes()
    items_sha = __import__("hashlib").sha256(data).hexdigest()
    spec = json.dumps({"experiment": a.exp, "commit": a.commit, "items_sha256": items_sha, "rule": a.rule}, sort_keys=True).encode()
    sha, art = K.store_artifact(Path(a.artifacts), spec, "application/json", f"registration:{a.exp}")
    res = K.submit_cs(f"registration:{a.exp}:{sha[:16]}", a.agent, ops_for(a.exp, a.commit, items_sha, a.rule, sha, art),
                      MODULE, {"register": a.exp}, lane="review")
    print(json.dumps({"experiment": a.exp, "items_sha256": items_sha, "change_set": str(res.get("id")), "status": res.get("status")}))


if __name__ == "__main__":
    main()
