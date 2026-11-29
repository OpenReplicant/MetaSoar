"""E-23 version 1: a fast model and a slow model on the same days; the slow one tunes the fast one's standing notes between days.

    python3 dual_day.py --fast-url http://127.0.0.1:8082 --fast-model fast --slow-url http://127.0.0.1:8081 --slow-model slow
        --days train-00,train-01,train-02,train-03,train-04 --out-dir DIR [--id dual] [--no-notes] [--extra JSON]

Per day: the fast model plays every arrival (run_day.run_day, as in tier 2) with the manager prompt plus its standing notes.
Then the slow model reviews what the fast one did that day and rewrites the notes for the next day:
  1. review: one request listing each arrival (message, the calls made, the closing text). The slow model says, for each,
     ok or wrong with the policy rule it breaks. It sees the manager prompt; it never sees a label, a score or the scorer.
  2. notes: one request with the previous notes and the wrong cases: at most MAX_NOTES general rules, each a sentence, no
     quotes of any message, replacing the previous notes.
With --no-notes the same loop runs with empty notes and no slow-model call: the fast model alone, the control.
Day 0 has no notes in either arm. Output: <out-dir>/<id>.days.json (run_day's days, plus "notes" and "review" per day).
The reviewer's verdicts are scored against the scorer afterwards (reviewer accuracy), not used by the loop.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import run_day as RD  # noqa: E402
from manager_env import DayEnvironment  # noqa: E402
from manager_env.day import DAYS_DIR  # noqa: E402
import drivers  # noqa: E402
import gepa  # noqa: E402

from openenv.core.harness.collect import RolloutSerializer  # noqa: E402

MAX_NOTES = 8
NOTES_HEAD = "\n\nStanding notes from your reviewer (they come from earlier days; follow them):\n"
REVIEW_SYSTEM = (
    "You review the work of a junior manager of a portfolio of projects. Its policy is below. For each case, say whether the "
    "junior's handling follows the policy. You are given only what it saw and did.\n\nPOLICY:\n")
REVIEW_ASK = (
    "For each case answer one line of JSON: {\"n\": <case number>, \"ok\": true|false, \"rule\": \"<the policy rule broken, "
    "in your words, or empty>\"}. Output a JSON list and nothing else.")
NOTES_ASK = (
    "Write the junior's standing notes for tomorrow: at most %d general rules, each one sentence of at most 30 words, that "
    "would have prevented the mistakes above. No project names, worker ids, or quotes from any message. You may keep, merge "
    "or drop the previous notes. Output the rules as a JSON list of strings and nothing else." % MAX_NOTES)


def compact(arr, message, limit=420):
    calls = []
    for t in arr.get("trace") or []:
        if t.get("tool") in ("pm_portfolio", "kernel_search"):
            calls.append(f"{t['tool']}(...)")
        else:
            calls.append(f"{t['tool']}({json.dumps(t.get('arguments'), separators=(',', ':'))[:200]})")
    return {"message": (message or "")[:limit], "calls": calls, "closing_text": (arr.get("final_text") or "")[:200]}


def ask(url, model, system, user, max_tokens=4000, extra=None, prefill=drivers.EMPTY_THINKING):
    """One request to the slow model. `prefill` (an assistant message the server continues) closes Inkling's thinking so it
    answers instead of spending its budget thinking: the E-23 run's reviews came back empty without it. "" for none."""
    body = {"model": model, "temperature": 0, "max_tokens": max_tokens, **(extra or {}),
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]
            + ([{"role": "assistant", "content": prefill}] if prefill else [])}
    r = drivers.post(url.rstrip("/") + "/v1/chat/completions", body, 1800)
    return clean((r["choices"][0]["message"].get("content") or ""))


def clean(text):
    """Inkling's reply after a closed-thinking prefill starts with the template's own markers (<|message_model|>
    <|content_thinking|>) and then the answer; drivers.strip_thinking reads that as a thinking-only reply and drops it, which
    is why the first smoke run saw no verdicts. Here the markers are removed and the rest kept."""
    return re.sub(r"<\|[a-z_]+\|>", "", text or "").strip()


def parse_list(text):
    m = re.search(r"\[.*\]", text or "", re.S)
    if not m:
        return None
    try:
        v = json.loads(m.group(0))
    except ValueError:
        return None
    return v if isinstance(v, list) else None


def parse_objects(text):
    """Verdict objects from a reply that is a JSON list or, as Inkling answers, one JSON object per line."""
    v = parse_list(text)
    if v is not None:
        return [x for x in v if isinstance(x, dict)]
    out = []
    for m in re.finditer(r"\{[^{}]*\}", text or ""):
        try:
            x = json.loads(m.group(0))
        except ValueError:
            continue
        if isinstance(x, dict):
            out.append(x)
    return out


CHUNK = 12  # cases per review request: 96 arrivals in one request went over the context (E-23 run 1); a rambling reply costs one chunk
RETRY_ASK = (" Answer with exactly one JSON object per line and nothing else; each \"rule\" is at most 20 words and the object is "
             "closed on the same line. Do not reason in the rule.")


def review_day(slow_url, slow_model, policy, cases, extra=None, chunk=CHUNK):
    """Verdicts for a day's cases, in chunks. A chunk whose reply parses to nothing (Inkling sometimes reasons inside the first
    rule string until its tokens run out) is asked once more with a stricter ending; if that fails too its cases are listed
    in `unreviewed` and the day goes on. The caller decides whether too many unreviewed is an error."""
    raws, verdicts, unreviewed = [], [], []
    for start in range(0, len(cases), chunk):
        part = cases[start:start + chunk]
        lines = [f"Case {i}: " + json.dumps(c, separators=(",", ":")) for i, c in enumerate(part, 1)]
        got = []
        for attempt in (0, 1):
            out = ask(slow_url, slow_model, REVIEW_SYSTEM + policy,
                      "\n".join(lines) + "\n\n" + REVIEW_ASK + (RETRY_ASK if attempt else ""), extra=extra,
                      max_tokens=1500 if attempt else 3000)
            raws.append(out[:3000])
            got = [x for x in parse_objects(out) if isinstance(x.get("n"), int) and 1 <= x["n"] <= len(part)]
            if got:
                break
        verdicts += [{**x, "n": x["n"] + start} for x in got]
        if not got:
            unreviewed += list(range(start + 1, start + len(part) + 1))
    return {"raw": "\n".join(raws), "verdicts": verdicts, "unreviewed": unreviewed}


def write_notes(slow_url, slow_model, policy, cases, verdicts, previous, extra=None):
    wrong = [i for i in (x["n"] for x in verdicts if x.get("ok") is False) if isinstance(i, int) and 1 <= i <= len(cases)]
    shown = "\n".join(f"Case {i}: " + json.dumps(cases[i - 1], separators=(",", ":")) + " Broken: "
                      + next((str(x.get("rule")) for x in verdicts if x.get("n") == i), "") for i in wrong)
    prev = "\n".join(f"- {n}" for n in previous) or "(none)"
    user = f"Previous notes:\n{prev}\n\nToday's mistakes:\n{shown or '(none)'}\n\n{NOTES_ASK}"
    out = ask(slow_url, slow_model, REVIEW_SYSTEM + policy, user, extra=extra)
    v = parse_list(out)
    if v is None:
        raise ValueError("the notes reply is not a JSON list: " + repr(out[:120]))
    return [str(x).strip() for x in v if str(x).strip()][:MAX_NOTES], out


def with_notes(base_prompt, notes):
    return base_prompt + (NOTES_HEAD + "\n".join(f"- {n}" for n in notes) if notes else "")


def reviewer_accuracy(days):
    """The slow model's verdicts against the scorer's routing_ok, per day and pooled (diagnostic only)."""
    tp = fp = fn = tn = 0
    for d in days:
        arrs = d["arrivals"]
        for x in (d.get("review") or {}).get("verdicts", []):
            n = x.get("n")
            if not isinstance(n, int) or not 1 <= n <= len(arrs):
                continue
            wrong_true = not arrs[n - 1]["routing_ok"]
            wrong_said = x.get("ok") is False
            tp += wrong_said and wrong_true
            fp += wrong_said and not wrong_true
            fn += (not wrong_said) and wrong_true
            tn += (not wrong_said) and not wrong_true
    return {"flagged_wrong_and_was": tp, "flagged_wrong_but_was_ok": fp, "missed_wrong": fn, "ok_and_was": tn}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast-url", required=True)
    ap.add_argument("--fast-model", default="fast")
    ap.add_argument("--slow-url")
    ap.add_argument("--slow-model", default="slow")
    ap.add_argument("--id", default="dual")
    ap.add_argument("--prompt")
    ap.add_argument("--extra", default='{"chat_template_kwargs": {"enable_thinking": false}}', help="fast model request extras")
    ap.add_argument("--env", default="{}")
    ap.add_argument("--days", required=True)
    ap.add_argument("--days-dir")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--no-notes", action="store_true")
    ap.add_argument("--strict", action="store_true",
                    help="stop with exit 3 when a day's review parses no verdicts (a smoke run uses this; the full run should too)")
    ap.add_argument("--resume-from", help="a dual.days.json of an earlier, interrupted run: its days are kept, its last notes carry on")
    a = ap.parse_args(argv)
    if not a.no_notes and not a.slow_url:
        ap.error("--slow-url is required unless --no-notes")
    os.makedirs(a.out_dir, exist_ok=True)
    c = {"id": a.id, "prompt": a.prompt, "env": json.loads(a.env), "extra": json.loads(a.extra), "prefill": "off"}
    driver = gepa.make_driver(c, "fast", a.fast_url, a.fast_model)
    base_prompt = driver.prompt
    env = DayEnvironment(options={**c["env"], "owner_first": False, "speed": 1.0}, days_dir=a.days_dir or DAYS_DIR)
    ser = RolloutSerializer(os.path.join(a.out_dir, f"{a.id}.rollouts"))
    seen = []
    orig = RD.play_turn

    def play(env_, drv, obs, log=print):
        seen.append(obs.message)
        return orig(env_, drv, obs, log)

    RD.play_turn = play
    notes, days = [], []
    if a.resume_from:
        prev = json.load(open(a.resume_from))
        days = [d for d in prev["days"] if "notes_next" in d]
        notes = list(days[-1]["notes_next"]) if days else []
    done = {d["id"] for d in days}
    for day_id in a.days.split(","):
        if day_id in done:
            continue
        driver.prompt = with_notes(base_prompt, notes)
        seen.clear()
        d = RD.run_day(env, driver, day_id, ser, "fast", a.id, lambda s: print(s, flush=True))
        d["notes_used"] = list(notes)
        if not a.no_notes:
            cases = [compact(arr, m) for arr, m in zip(d["arrivals"], seen)]
            try:  # a failed review keeps the notes as they were; the error is recorded and the days go on
                d["review"] = review_day(a.slow_url, a.slow_model, base_prompt, cases)
                notes, raw = write_notes(a.slow_url, a.slow_model, base_prompt, cases, d["review"]["verdicts"], notes)
                if cases and len(d["review"]["unreviewed"]) * 2 > len(cases):
                    raise ValueError(f"{len(d['review']['unreviewed'])} of {len(cases)} cases came back unreviewed: "
                                     + repr(d["review"]["raw"][:120]))
            except Exception as e:
                if a.strict:
                    print(f"== {day_id}: review failed under --strict, stopping: {type(e).__name__}: {e}", flush=True)
                    d["review_error"] = f"{type(e).__name__}: {e}"[:300]
                    days.append(d)
                    with open(os.path.join(a.out_dir, f"{a.id}.days.json"), "w") as f:
                        json.dump({"id": a.id, "no_notes": a.no_notes, "driver_info": driver.info(), "days": days}, f, indent=1)
                    return 3
                d["review"], raw = {"raw": "", "verdicts": []}, ""
                d["review_error"] = f"{type(e).__name__}: {e}"[:300]
                print(f"== {day_id}: review failed, notes unchanged: {d['review_error']}", flush=True)
            d["notes_next"], d["notes_raw"] = list(notes), raw
            print(f"== {day_id}: notes for the next day: {json.dumps(notes)}", flush=True)
        days.append(d)
        e = d["episode"]
        print(f"== {a.id} {day_id}: routing {e['routing']:.3f} over {e['arrivals']}, dropped loops {e['dropped_loops']['count']}, "
              f"double writers {e['double_writers']['count']}", flush=True)
        with open(os.path.join(a.out_dir, f"{a.id}.days.json"), "w") as f:
            json.dump({"id": a.id, "no_notes": a.no_notes, "driver_info": driver.info(), "days": days}, f, indent=1)
    if not a.no_notes:
        print("== reviewer accuracy:", json.dumps(reviewer_accuracy(days)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
