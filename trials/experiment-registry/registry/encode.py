"""docs/experiments.md rows into kernel change-set ops (add_entity + add_claim), in the shape modules/encoder-morphogen uses.

Per experiment `urn:kk:exp:<ID>` (prov:Plan):
  rdf:type          prov:Plan
  dcterms:title     the claim's first sentence (bold text if present)
  dcterms:description  the claim, verbatim
  dcterms:description  the falsifier ("It fails if"), qualified dcterms:type urn:kk:exp-part:falsifier
  dcterms:type      "status: <first words of the Status cell>" (skos:note is not in the kernel's SKOS subset)
Every claim cites the register file by sha256 and the row's line (FragmentSelector, RFC 5147 `line=N`).
Tables with an "ID" column and a "Claim" column and a falsifier column ("It fails if") are read; the ablation table (no claim) is skipped.
"""
from __future__ import annotations

import hashlib
import re

RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
DCT = "http://purl.org/dc/terms/"
PROV = "http://www.w3.org/ns/prov#"
SKOS = "http://www.w3.org/2004/02/skos/core#"
VERSION = "v2"  # part of the change set's idempotency key; bump when the ops for the same register change
FALSIFIER = "urn:kk:exp-part:falsifier"
STATUS = "urn:kk:exp-part:status"


def cells(line: str) -> list[str]:
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") else body
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", body)]


def parse(text: str) -> list[dict]:
    """Every experiment row: {id, claim, falsifier, status, line (1-based), tier}."""
    out, header, tier = [], None, ""
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            tier, header = line[3:].strip(), None
            continue
        if not line.startswith("|"):
            header = None if header and not line.strip() else header
            continue
        c = cells(line)
        if c and c[0] == "ID":
            header = [h.lower() for h in c]
            continue
        if header is None or set("".join(c)) <= set("- "):
            continue
        row = dict(zip(header, c))
        if "claim" not in row or not any(h.startswith("it fails if") for h in header):
            continue
        out.append({"id": row["id"], "claim": row["claim"], "falsifier": row[next(h for h in header if h.startswith("it fails if"))],
                    "status": row.get("status", ""), "line": n, "tier": tier})
    return out


def title(claim: str) -> str:
    m = re.match(r"\*\*(.+?)\*\*", claim)
    return (m.group(1) if m else re.split(r"(?<=[.:;]) ", claim)[0]).strip()


def ops(text: str, source_uri: str = "docs/experiments.md") -> tuple[str, list[dict]]:
    """(sha256 of the register, the ops). The caller adds the add_artifact op for the file."""
    sha = hashlib.sha256(text.encode()).hexdigest()
    res = []
    for e in parse(text):
        s = f"urn:kk:exp:{e['id']}"
        ref = [{"artifact": sha, "span": {"type": "FragmentSelector", "value": f"line={e['line']}",
                                          "conformsTo": "https://www.rfc-editor.org/rfc/rfc5147"}}]

        def claim(pred, value, q=None, entity=False):
            op = {"op": "add_claim", "subject": s, "predicate": pred,
                  "object": {"entity": value} if entity else {"value": {"@value": value}},
                  "evidence_type": "deterministic", "references": ref}
            if q:
                op["qualifiers"] = q
            return op

        res += [{"op": "add_entity", "iri": s},
                claim(RDF + "type", PROV + "Plan", entity=True),
                claim(DCT + "title", title(e["claim"])),
                claim(DCT + "description", e["claim"]),
                claim(DCT + "description", e["falsifier"], {DCT + "type": FALSIFIER}),
                claim(DCT + "type", "status: " + (e["status"].split(" (")[0] or "unknown"))]
    return sha, res
