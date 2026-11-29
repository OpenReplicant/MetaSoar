"""The experiment verifier: a kernel `verifier` module (slot contract: claim -> supported | refuted | inconclusive, never by
the claim's own producer). For each trial verdict claim ("verdict: X" on urn:kk:trial:<exp>:<n>) with no settled verification by this
module (an earlier `inconclusive` is tried again), it reads from the kernel: the experiment's registration (commit, item set, rule, falsifier, approval, when it was
recorded), the trial's (commit, item set, rule, when it was recorded) and the stored per-item results, runs
verdict.check_order and recomputes the outcome, and submits `add_verification`:
  supported   the order holds and the recomputed outcome equals the claimed one
  refuted     an order check fails (the reasons are in `details`), or the recomputed outcome differs from the claimed one
  inconclusive  something needed is missing (no registration, no results)

    DATABASE_URL=... python -m registry.verify --agent urn:kk:agent:V
Approval: the registration's change set was decided by a person (`decided_by` set in api.change_sets), because it was
submitted in the review lane.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

from . import kernelio as K, verdict

METHOD = "urn:kk:module:experiment-verifier"
TYPE = K.DCT + "type"
USED = K.PROV + "used"


def val(v):
    return v.get("@value") if isinstance(v, dict) else v


def facts(cur, subject, kinds=("used", "type", "description")):
    """What a subject's current claims say: used entities, dcterms:type strings, and when the latest was recorded."""
    cur.execute("select predicate, object_entity, object_value, qualifiers, recorded_at, change_set from api.claims "
                "where subject = %s and status = 'normal'", (subject,))
    out = {"used": [], "types": [], "falsifier": False, "recorded_at": None, "change_sets": set()}
    for pred, ent, v, q, at, cs in cur.fetchall():
        out["recorded_at"] = at if out["recorded_at"] is None or at > out["recorded_at"] else out["recorded_at"]
        out["change_sets"].add(str(cs))
        if pred == USED and ent:
            out["used"].append(ent)
        elif pred == TYPE and val(v) is not None:
            out["types"].append(str(val(v)))
        elif pred == K.DCT + "description" and q and "urn:kk:exp-part:falsifier" in json.dumps(q):
            out["falsifier"] = bool(str(val(v) or "").strip())
    return out


def pick(used, prefix):
    xs = [u[len(prefix):] for u in used if u.startswith(prefix)]
    return xs[0] if xs else None


def rule_of(types):
    xs = [t[len("rule: "):] for t in types if t.startswith("rule: ")]
    return xs[0] if xs else None


def verify_one(cur, claim_id, subject, claimed):
    """(verdict, details) for one trial verdict claim."""
    exp_id = subject.split(":")[3]  # urn:kk:trial:<exp>:<n>
    t = facts(cur, subject)
    reg = facts(cur, K.EXP + exp_id)
    reg_commit, reg_items, reg_rule = pick(reg["used"], K.COMMIT), pick(reg["used"], K.ITEMS), rule_of(reg["types"])
    if not (reg_commit and reg_items and reg_rule):
        return "inconclusive", {"why": "the experiment has no registered commit, item set and rule"}
    cur.execute("select decided, applied_at from api.change_set_decisions where id::text = any(%s) and lane = 'review' "
                "and status = 'applied'", (list(reg["change_sets"]),))   # migration.sql: why a view
    rows = cur.fetchall()
    approved = any(d for d, _ in rows)
    if approved:   # the registration counts from when the person's approval applied it, not from when it was submitted
        reg["recorded_at"] = max(at for d, at in rows if d)
    cur.execute("select a.location from api.claims c join kernel.claim_reference r on r.claim_id = c.id "
                "join kernel.artifact a on a.sha256 = r.artifact where c.subject = %s and c.status = 'normal' limit 1", (subject,))
    got = cur.fetchone()
    if not got:
        return "inconclusive", {"why": "the trial has no stored per-item results"}
    results = json.loads(Path(urlparse(got[0]).path).read_text())
    reg_d = {"applied_seq": reg["recorded_at"].timestamp(), "approved": approved, "falsifier": "yes" if reg["falsifier"] else "",
             "commit": reg_commit, "items_sha256": reg_items, "rule": reg_rule}
    tr_d = {"applied_seq": t["recorded_at"].timestamp(), "commit": pick(t["used"], K.COMMIT), "items_sha256": pick(t["used"], K.ITEMS),
            "rule": rule_of(t["types"]), "a": results["a"], "b": results["b"], "item_ids": results["item_ids"]}
    v = verdict.verdict(reg_d, tr_d)
    if v["outcome"] == "refused":
        return "refuted", {"reasons": v["reasons"]}
    if v["outcome"] != claimed:
        return "refuted", {"reasons": [f"the claimed outcome is {claimed}; the registered rule gives {v['outcome']}"],
                           "recomputed": {"diff": v["diff"], "ci": v["ci"]}}
    return "supported", {"diff": v["diff"], "ci": v["ci"], "n": v["n"]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True)
    a = ap.parse_args(argv)
    from kk.lib import connect, run, submit
    done = []
    with connect() as conn, conn.cursor() as cur:
        cur.execute("select c.id, c.subject, c.object_value from api.claims c where c.predicate = %s and c.status = 'normal' "
                    "and c.subject like 'urn:kk:trial:%%' and c.object_value::text like '%%verdict: %%' "
                    "and not exists (select 1 from api.verifications v where v.claim_id = c.id and v.method = %s and v.verdict <> 'inconclusive')", (TYPE, METHOD))
        todo = [(i, s, str(val(v)).split("verdict: ")[1]) for i, s, v in cur.fetchall()]
        ops = []
        for cid, subject, claimed in todo:
            ver, details = verify_one(cur, cid, subject, claimed)
            ops.append({"op": "add_verification", "claim": str(cid), "verdict": ver, "method": METHOD,
                        "details": json.loads(json.dumps(details, default=str))})
            done.append({"trial": subject, "verdict": ver, **details})
        if ops:
            with run(cur, METHOD, {"claims": len(ops)}) as (run_id, outputs):
                res = submit(cur, {"idempotency_key": f"experiment-verifier:{__import__('time').time_ns()}", "attributed_to": a.agent,
                                   "target_scope": K.SCOPE, "ops": ops}, run_id)
                outputs.update(verified=len(ops))
            print(json.dumps({"change_set": str(res.get("id")), "status": res.get("status")}))
    for d in done:
        print(json.dumps(d, default=str))


if __name__ == "__main__":
    main()
