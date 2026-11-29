"""Load and check a skill's `system1.yaml`.

    system1: v0
    observers:
      <name>: {run: observers/x.py, input: [message], settings: {...}}
    policies:
      <name>: {when: {observer: <name>, match: <label>, min_confidence: 0.9}, do: scripts/y.py, cases: cases/<name>/, status: proposed|active|retired}
    fallback: model

check() returns every problem it finds (empty: the manifest is sound): unknown observer, missing files, bad status, a
threshold outside [0, 1], a policy that would run an executable outside the skill folder."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import yaml

STATUSES = ("proposed", "active", "retired")


class ManifestError(Exception):
    pass


@dataclass
class Manifest:
    root: str
    data: dict
    observers: dict = field(default_factory=dict)
    policies: dict = field(default_factory=dict)
    fallback: str = "model"

    def check(self) -> list[str]:
        out = _schema_problems(self.data)
        if self.data.get("system1") != "v0":
            out.append("`system1: v0` is missing or another version")
        if self.fallback not in ("model", "none"):
            out.append(f"fallback must be model or none, not {self.fallback!r}")
        for n, o in self.observers.items():
            out += _inside(self.root, o.get("run"), f"observer {n}")
        for n, p in self.policies.items():
            w = p.get("when") or {}
            if w.get("observer") not in self.observers:
                out.append(f"policy {n}: observer {w.get('observer')!r} is not declared")
            if not w.get("match"):
                out.append(f"policy {n}: when.match is missing")
            c = w.get("min_confidence", 0.9)
            if not isinstance(c, (int, float)) or not 0 <= c <= 1:
                out.append(f"policy {n}: min_confidence {c!r} is not in [0, 1]")
            if p.get("status") not in STATUSES:
                out.append(f"policy {n}: status must be one of {STATUSES}, not {p.get('status')!r}")
            out += _inside(self.root, p.get("do"), f"policy {n}")
        return out


SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "docs", "system1", "system1.schema.json")


def _schema_problems(data):
    """Problems against docs/system1/system1.schema.json, when the schema file and `jsonschema` are both there."""
    try:
        import json

        import jsonschema
        schema = json.load(open(SCHEMA))
    except (ImportError, OSError):
        return []
    v = jsonschema.Draft202012Validator(schema)
    return [f"schema: {'/'.join(map(str, e.absolute_path)) or '(top)'}: {e.message[:160]}" for e in sorted(v.iter_errors(data), key=lambda e: list(map(str, e.absolute_path)))]


def _inside(root, rel, what):
    if not rel:
        return [f"{what}: no executable named"]
    path = os.path.realpath(os.path.join(root, rel))
    if not path.startswith(os.path.realpath(root) + os.sep):
        return [f"{what}: {rel} is outside the skill folder"]
    if not os.path.isfile(path):
        return [f"{what}: {rel} does not exist"]
    return []


def load(root: str) -> Manifest:
    path = os.path.join(root, "system1.yaml")
    if not os.path.isfile(path):
        raise ManifestError(f"no system1.yaml in {root}")
    data = yaml.safe_load(open(path)) or {}
    return Manifest(root=os.path.abspath(root), data=data, observers=data.get("observers") or {},
                    policies=data.get("policies") or {}, fallback=data.get("fallback", "model"))
