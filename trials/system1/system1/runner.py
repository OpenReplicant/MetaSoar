"""The runner: state in; a policy's calls out, or "fall back to the model".

For a state the runner asks every observer, collects (policy match, confidence) pairs, and picks the policy whose `when`
matches with the highest confidence at or above its `min_confidence`. Only policies whose status is in `statuses` may run
(default: active; a shadow or an experiment adds `proposed`). The policy's executable gets JSON on stdin and prints JSON:

    in:  {"state": ..., "features": <the observer's>, "policy": name}
    out: {"calls": [{"tool": ..., "arguments": {...}}], "say": null | "text"}

Every decision, taken or not, is appended to `cases/<policy>/cases.jsonl` (or `cases/_fallback/`) when `record` is on:
state, what the observers said, what ran. The outcome is filled in later by whoever scores it (the environment)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field

from .manifest import Manifest, load


@dataclass
class Decision:
    policy: str | None            # None: fall back
    confidence: float = 0.0
    calls: list = field(default_factory=list)
    say: str | None = None
    features: dict = field(default_factory=dict)
    considered: list = field(default_factory=list)   # (policy, confidence) pairs the observers proposed
    seconds: float = 0.0


def _exec(root, rel, payload, timeout=10):
    p = subprocess.run([sys.executable, os.path.join(root, rel)], input=json.dumps(payload), capture_output=True, text=True,
                       timeout=timeout, cwd=root)
    if p.returncode != 0:
        raise RuntimeError(f"{rel} exited {p.returncode}: {p.stderr.strip()[:300]}")
    return json.loads(p.stdout or "{}")


class Runner:
    def __init__(self, root: str, statuses=("active",), record: bool = False):
        self.m: Manifest = load(root)
        problems = self.m.check()
        if problems:
            raise ValueError("manifest problems: " + "; ".join(problems))
        self.statuses, self.record = tuple(statuses), record
        self.demoted: set[str] = set()      # policies the repetition guard has put back to shadow in this runner
        self._last, self._run_len = None, 0   # the last (policy, tools called) and how many times in a row

    def decide(self, state: dict) -> Decision:
        t0 = time.monotonic()
        feats, props = {}, []
        for name, o in self.m.observers.items():
            try:
                out = _exec(self.m.root, o["run"], {"state": state, "settings": o.get("settings") or {}})
            except Exception as e:   # a broken observer is a fall-back, not a crash
                feats[name] = {"error": f"{type(e).__name__}: {e}"[:200]}
                continue
            feats[name] = out.get("features") or {}
            for m in out.get("matches") or []:
                props.append((name, m.get("match"), float(m.get("confidence", 0))))
        best = None
        for pname, p in self.m.policies.items():
            if p.get("status") not in self.statuses:
                continue
            w = p["when"]
            for obs, match, conf in props:
                if obs == w["observer"] and match == w["match"] and conf >= float(w.get("min_confidence", 0.9)):
                    if best is None or conf > best[1]:
                        best = (pname, conf)
        considered = [(f"{o}:{m}", c) for o, m, c in props]
        if best is not None and best[0] in self.demoted:
            considered.append((f"guard:{best[0]}", 0.0))
            best = None
        if best is None:
            d = Decision(None, 0.0, features=feats, considered=considered, seconds=time.monotonic() - t0)
        else:
            pol = self.m.policies[best[0]]
            out = _exec(self.m.root, pol["do"], {"state": state, "features": feats, "policy": best[0]})
            calls = out.get("calls") or []
            blocked = self._effects_blocked(best[0], pol, calls)
            if blocked:   # the effect allowlist: a call outside the contract's `effects` is refused and the model decides
                considered.append((f"effects-refused:{best[0]}:{blocked}", 0.0))
                d = Decision(None, 0.0, features=feats, considered=considered, seconds=time.monotonic() - t0)
            else:
                d = Decision(best[0], best[1], calls, out.get("say"), feats, considered, time.monotonic() - t0)
                self._repetition(d)
        if self.record:
            self._record(d, state)
        return d

    def _effects_blocked(self, name, pol, calls):
        g = self.m.data.get("guards") or {}
        allowed = {e["tool"] for e in (pol.get("contract") or {}).get("effects", [])}
        if not g.get("effect_allowlist") or not allowed:
            return None
        bad = [c["tool"] for c in calls if c["tool"] not in allowed]
        return bad[0] if bad else None

    def _repetition(self, d: Decision):
        """A policy that does the same thing more than `max_identical` times in a row is put back to shadow: the first run of
        the manager skill judged every finished judge, forever, and nothing stopped it."""
        g = (self.m.data.get("guards") or {}).get("repetition")
        if not g:
            return
        key = (d.policy, tuple(c["tool"] for c in d.calls))
        self._run_len = self._run_len + 1 if key == self._last else 1
        self._last = key
        if self._run_len > int(g.get("max_identical", 8)):
            self.demoted.add(d.policy)

    def _record(self, d: Decision, state: dict):
        folder = (self.m.policies[d.policy].get("cases") if d.policy else "cases/_fallback/") or "cases/_fallback/"
        path = os.path.join(self.m.root, folder)
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, "cases.jsonl"), "a") as f:
            f.write(json.dumps({"state": state, "policy": d.policy, "confidence": d.confidence, "calls": d.calls,
                                "features": d.features, "considered": d.considered}, default=str) + "\n")
