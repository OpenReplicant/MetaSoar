"""The small part that talks to a running kernel (kk.lib). Everything else in this package is pure."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

DCT = "http://purl.org/dc/terms/"
PROV = "http://www.w3.org/ns/prov#"
EXP = "urn:kk:exp:"
COMMIT = "urn:kk:commit:"
ITEMS = "urn:kk:items:"
SCOPE = "urn:kk:scope:default"


def store_artifact(store: Path, data: bytes, media_type: str, source: str) -> tuple[str, dict]:
    sha = hashlib.sha256(data).hexdigest()
    store.mkdir(parents=True, exist_ok=True)
    (store / sha).write_bytes(data)
    return sha, {"op": "add_artifact", "sha256": sha, "media_type": media_type, "byte_size": len(data),
                 "location": f"file://{store / sha}", "source_uri": source,
                 "retrieved_at": datetime.now(timezone.utc).isoformat()}


def claim(subject, predicate, obj, evidence, refs, entity=False, qualifiers=None):
    op = {"op": "add_claim", "subject": subject, "predicate": predicate,
          "object": {"entity": obj} if entity else {"value": {"@value": obj}}, "evidence_type": evidence, "references": refs}
    if qualifiers:
        op["qualifiers"] = qualifiers
    return op


def ref(sha, pointer=""):
    r = {"artifact": sha}
    if pointer:
        r["span"] = {"type": "FragmentSelector", "value": pointer, "conformsTo": "https://www.rfc-editor.org/rfc/rfc6901"}
    return [r]


def submit_cs(key, agent, ops, module, params, lane="auto"):
    from kk.lib import connect, run, submit
    cs = {"idempotency_key": key, "attributed_to": agent, "target_scope": SCOPE, "lane": lane, "ops": ops}
    with connect() as conn, conn.cursor() as cur:
        with run(cur, module, params) as (run_id, outputs):
            res = submit(cur, cs, run_id)
            outputs.update(ops=len(ops))
    return res
