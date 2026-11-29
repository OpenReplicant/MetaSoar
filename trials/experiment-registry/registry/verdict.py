"""The registration-order checks and the paired verdict. Pure; the inputs are what a kernel module reads from claims.

registration: {"id", "applied_seq", "approved": bool, "falsifier": str, "commit": str, "items_sha256": str, "rule": str}
trial:        {"id", "applied_seq", "commit": str, "items_sha256": str, "rule": str, "a": [0/1...], "b": [...], "item_ids": [...]}
(a, b: per-item scores of the baseline and the treatment, paired by item_ids.)

check_order returns the list of reasons a verdict must be refused (empty: allowed). verdict applies the registered rule.
"""
from __future__ import annotations

import random

RULE = "urn:kk:rule:paired-bootstrap-0.95@1"  # the one rule this prototype implements: 95% percentile interval of mean(b) - mean(a)
MIN_EFFECT_DEFAULT = 0.0


def check_order(reg: dict, trial: dict) -> list[str]:
    why = []
    if not reg.get("approved"):
        why.append("the registration was not approved in the review lane")
    if not reg.get("falsifier"):
        why.append("no falsifier was registered")
    if reg["applied_seq"] >= trial["applied_seq"]:
        why.append(f"registered (seq {reg['applied_seq']}) at or after the trial (seq {trial['applied_seq']})")
    if reg["commit"] != trial["commit"]:
        why.append("the trial ran a different commit than the registered one")
    if reg["items_sha256"] != trial["items_sha256"]:
        why.append("the trial used a different item set than the registered one")
    if reg["rule"] != trial["rule"]:
        why.append("the trial names a different decision rule than the registered one")
    if len(trial["a"]) != len(trial["b"]) or len(trial["a"]) != len(trial["item_ids"]):
        why.append("the per-item results are not paired")
    return why


def paired_interval(a, b, n=10000, seed=223):
    """95% percentile interval of mean(b) - mean(a) over resamples of items (the same method as score.boot)."""
    rng = random.Random(seed)
    N, out = len(a), []
    for _ in range(n):
        idx = [rng.randrange(N) for _ in range(N)]
        out.append(sum(b[i] for i in idx) / N - sum(a[i] for i in idx) / N)
    out.sort()
    return out[int(0.025 * n)], out[int(0.975 * n) - 1]


def verdict(reg: dict, trial: dict, min_effect: float = MIN_EFFECT_DEFAULT) -> dict:
    """supported: the interval's lower end is above min_effect; refuted: its upper end is at or below min_effect;
    else unsettled. A refused order check returns outcome 'refused' with the reasons and no numbers."""
    why = check_order(reg, trial)
    if why:
        return {"outcome": "refused", "reasons": why}
    n = len(trial["a"])
    diff = sum(trial["b"]) / n - sum(trial["a"]) / n
    lo, hi = paired_interval(trial["a"], trial["b"])
    outcome = "supported" if lo > min_effect else "refuted" if hi <= min_effect else "unsettled"
    return {"outcome": outcome, "diff": diff, "ci": (lo, hi), "n": n, "min_effect": min_effect, "rule": reg["rule"]}


CITO = "http://purl.org/spar/cito/"


def verdict_ops(exp_iri: str, trial_iri: str, v: dict) -> list[dict]:
    """The claim ops a verdict module would submit: the outcome, and cito:supports or cito:refutes toward the experiment."""
    if v["outcome"] == "refused":
        return []
    s = f"{trial_iri}:verdict"
    ops = [{"op": "add_claim", "subject": s, "predicate": "http://purl.org/dc/terms/type",
            "object": {"value": {"@value": f"verdict: {v['outcome']}"}}, "evidence_type": "inferred"}]
    link = {"supported": "supports", "refuted": "refutes"}.get(v["outcome"])
    if link:
        ops.append({"op": "add_claim", "subject": s, "predicate": CITO + link, "object": {"entity": exp_iri},
                    "evidence_type": "inferred"})
    return ops
