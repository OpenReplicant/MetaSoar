"""Load docs/experiments.md into a running kernel as experiment entities (the first build step of
docs/experiment-registry-on-kernel.md). Needs the kernel's `kk` package (kk.lib) and DATABASE_URL, a login made by
`kk agent add <name>`.

    DATABASE_URL=postgresql://agent_x:...@localhost:5432/kk python -m registry.load docs/experiments.md [--agent urn:kk:agent:x]

One change set keyed by the register's sha256: the same file again is a no-op (the kernel returns the existing change set).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import encode

MODULE = "urn:kk:module:experiments"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("register")
    ap.add_argument("--agent", required=True, help="the agent IRI of the DATABASE_URL login, e.g. urn:kk:agent:exp2")
    ap.add_argument("--artifacts", default=str(Path.home() / ".local/share/knowledge-kernel/artifacts"))
    ap.add_argument("--scope", default="urn:kk:scope:default")
    a = ap.parse_args(argv)
    from kk.lib import connect, run, submit  # imported here so the pure parts test without the kernel's packages
    text = Path(a.register).read_text()
    sha, ops = encode.ops(text, a.register)
    store = Path(a.artifacts)
    store.mkdir(parents=True, exist_ok=True)
    (store / sha).write_text(text)
    cs = {"idempotency_key": f"experiments:{encode.VERSION}:{sha[:16]}", "attributed_to": a.agent, "target_scope": a.scope,
          "ops": [{"op": "add_artifact", "sha256": sha, "media_type": "text/markdown", "byte_size": len(text.encode()),
                   "location": f"file://{store / sha}", "source_uri": f"file:{Path(a.register).name}",
                   "retrieved_at": datetime.now(timezone.utc).isoformat()}, *ops]}
    with connect() as conn, conn.cursor() as cur:
        with run(cur, MODULE, {"register": a.register}) as (run_id, outputs):
            res = submit(cur, cs, run_id)
            outputs.update(ops=len(ops))
    print(json.dumps({"experiments": sum(1 for o in ops if o["op"] == "add_entity"), "ops": len(ops),
                      "change_set": str(res.get("id")), "status": res.get("status")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
