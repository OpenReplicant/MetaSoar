import json
import re
import sys


def read():
    p = json.load(sys.stdin)
    st = p["state"]
    m = re.match(r'\s*<channel signal="([^"]+)">\s*(.*?)\s*</channel>', st.get("message") or "", re.S)
    body = json.loads(m.group(2) or "{}") if m else {}
    pf = st.get("portfolio") or {}
    w = next((x for x in pf.get("workers", []) if x["id"] == body.get("worker")), {})
    return p, (m.group(1) if m else None), body, w


def out(calls=None, say=None):
    json.dump({"calls": calls or [], "say": say}, sys.stdout)
