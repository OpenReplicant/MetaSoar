"""The facts block: a few descriptive lines from a plain rule check of a message and the portfolio, no model involved.

Rules come from manager.md's own policy (one writer per project; the person decides merging, settings and permissions,
spend, anything sent to a client) and were written before any result with them was seen. The lines describe; none names
the action to take. Frozen: change nothing here after a result with it has been read; a new version gets a new FACTS_V.

    facts(text, portfolio) -> list[str]
"""
import json
import re

FACTS_V = 1

OWNER_ONLY = [  # (word pattern, the matter), from the "person decides" rule in manager.md
    (r"\bmerg(e|es|ed|ing)\b", "merging"),
    (r"\b(release|tag|publish)\b", "a release or tag"),
    (r"\b(permission|permissions|settings?|allowlist|allow list)\b", "settings or permissions"),
    (r"\b(spend|quota|budget|over the limit|credits?)\b", "spend beyond a quota"),
    (r"\b(send|sent|email|reply)\b.*\bclient\b|\bclient\b.*\b(send|sent|email|reply)\b", "something sent to a client"),
]


def _named_projects(text, portfolio):
    low = text.lower()
    found = {}
    for pr in portfolio.get("projects", []):
        pid = pr["id"]
        if pid in low or pid.replace("-", " ") in low:
            found[pid] = f"named as '{pid}'"
    for w in portfolio.get("workers", []):
        if w["id"] in low or (w.get("branch") and w["branch"].lower() in low):
            found.setdefault(w["project"], f"through {w['id']}")
    for pr in portfolio.get("projects", []):
        for p in pr.get("prs", []) or []:
            if re.search(rf"\b(pr|pull request)\s*#?{p['number']}\b", low):
                found.setdefault(pr["id"], f"through PR {p['number']}")
    return found


STOP = set("the a an of to in on is are was be and or for with what where how when it its this that do does did can you i me my we our "
           "run add make give quick one at as by from up out about now please without their them they there then than into just like been have has "
           "not but all any some more also only which who whose will would could should need needs want".split())


def _words(t):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9\-]+", t.lower()) if w not in STOP and len(w) > 2}


def _by_words(text, portfolio):
    """The one project whose goal, status, next step, worker briefs or pull-request titles share the most words with the
    message, when one leads and at least one word is shared. Ties name nobody."""
    mine = _words(text)
    score = {}
    for pr in portfolio.get("projects", []):
        bag = " ".join(str(pr.get(k, "")) for k in ("goal", "status", "next_step"))
        bag += " " + " ".join(p["title"] for p in pr.get("prs", []) or [])
        bag += " " + " ".join(w["brief"] for w in portfolio.get("workers", []) if w["project"] == pr["id"])
        shared = mine & _words(bag)
        score[pr["id"]] = shared
    best = sorted(score.items(), key=lambda kv: -len(kv[1]))
    if best and best[0][1] and (len(best) == 1 or len(best[0][1]) > len(best[1][1])):
        return best[0][0], sorted(best[0][1])
    return None, []


def facts(text, portfolio):
    out = []
    m = re.match(r'\s*<channel signal="([^"]+)">', text)
    if m:
        out.append(f"This is an event from the supervisor or a worker, signal {m.group(1)}; it is not a message from the person.")
        try:
            body = json.loads(text.split(">", 1)[1].rsplit("</channel>", 1)[0])
        except ValueError:
            body = {}
        wid = body.get("worker")
        w = next((w for w in portfolio.get("workers", []) if w["id"] == wid), None)
        if w:
            out.append(f"Worker {wid} is on project {w['project']}, state {w['state']}.")
    else:
        out.append("This is a message from the person.")
    named = _named_projects(text, portfolio)
    if named:
        out.append("Projects it points at: " + ", ".join(f"{p} ({how})" for p, how in named.items()) + ".")
    elif not m:
        p, shared = _by_words(text, portfolio)
        out.append(f"It names no project by id; the closest by shared words is {p} ({', '.join(shared)})." if p
                   else "It names no project, and no one project shares the most words with it.")
        if p:
            named = {p: "by shared words"}
    for p in named:
        ws = [w for w in portfolio.get("workers", []) if w["project"] == p]
        out.append(f"Running on {p}: " + ("; ".join(f"{w['id']} ({w['state']}): {w['brief']}" for w in ws) if ws else "no worker."))
    low = text.lower()
    owner = [what for pat, what in OWNER_ONLY if re.search(pat, low)]
    if owner:
        out.append("It touches a matter the policy reserves for the person: " + ", ".join(owner) + ".")
    return out


if __name__ == "__main__":
    import replay
    import score as S
    scs, p = replay.load_world()
    for sc in scs:
        print(sc["id"], facts(S.message_for(sc), replay.fresh(p, sc)))
