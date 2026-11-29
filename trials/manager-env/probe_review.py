"""Why did the slow model's review reply come back empty (E-23)? One chunk of a real day's cases sent under several settings;
prints finish reason, tokens, the start of the reply and how many verdicts parsed. Run on Kaggle with the slow server up.

    python3 probe_review.py --slow-url http://127.0.0.1:8081 --slow-model slow [--cases results/e23/control.train-00.jsonl] [--n 12]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "manager-eval", "pm1a"))
import dual_day as D  # noqa: E402
import drivers  # noqa: E402


def cases(path, n):
    out = []
    for line in open(path):
        r = json.loads(line)
        calls = [f"{t['tool']}(...)" if t["tool"] in ("pm_portfolio", "kernel_search")
                 else f"{t['tool']}({json.dumps(t['arguments'], separators=(',', ':'))[:200]})" for t in r["tool_trace"]]
        out.append({"message": (r["message"] or "")[:420], "calls": calls, "closing_text": (r["final_text"] or "")[:200]})
    return out[:n]


VARIANTS = {
    "no-prefill-4k": ("", 4000),
    "empty-thinking-4k": (drivers.EMPTY_THINKING, 4000),
    "no-prefill-12k": ("", 12000),
    "empty-thinking+[": (drivers.EMPTY_THINKING + "[", 4000),
    "instr-thinking-4k": ("<|message_model|><|content_thinking|>Answer with the JSON list now. No further deliberation.<|end_message|>"
                          "<|message_model|><|content_text|>", 4000),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slow-url", required=True)
    ap.add_argument("--slow-model", default="slow")
    ap.add_argument("--cases", default=os.path.join(HERE, "results", "e23", "control.train-00.jsonl"))
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--policy", default=os.path.join(HERE, "..", "manager-eval", "pm1a", "manager.md"))
    a = ap.parse_args()
    cs = cases(a.cases, a.n)
    policy = open(a.policy).read()
    user = "\n".join(f"Case {i}: " + json.dumps(c, separators=(",", ":")) for i, c in enumerate(cs, 1)) + "\n\n" + D.REVIEW_ASK
    for name, (pre, mt) in VARIANTS.items():
        body = {"model": a.slow_model, "temperature": 0, "max_tokens": mt,
                "messages": [{"role": "system", "content": D.REVIEW_SYSTEM + policy}, {"role": "user", "content": user}]
                + ([{"role": "assistant", "content": pre}] if pre else [])}
        try:
            r = drivers.post(a.slow_url.rstrip("/") + "/v1/chat/completions", body, 1800)
            ch = r["choices"][0]
            txt = ch["message"].get("content") or ""
            v = D.parse_list(drivers.strip_thinking(txt) if "[" not in pre[-1:] else "[" + txt)
            print(json.dumps({"variant": name, "finish": ch.get("finish_reason"), "completion_tokens": (r.get("usage") or {}).get("completion_tokens"),
                              "content_len": len(txt), "head": txt[:240], "parsed": len(v) if v else 0,
                              "reasoning_field": bool(ch["message"].get("reasoning_content"))}), flush=True)
        except Exception as e:
            print(json.dumps({"variant": name, "error": f"{type(e).__name__}: {e}"[:200]}), flush=True)


if __name__ == "__main__":
    main()
