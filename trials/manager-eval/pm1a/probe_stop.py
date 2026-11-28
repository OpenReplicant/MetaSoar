"""First-turn probe of Inkling's thinking behaviour: one request per PM-1a scenario under each prefill condition, with the
stop reason, the tokens used and what came back. It answers one question: when does a first turn end with no tool call
and no reply, and does a prefill change that? It does not score routing.

Conditions (the prefill is an assistant message the server continues; Inkling writes thinking and answer as separate
messages: <|message_model|><|content_thinking|>...<|end_message|><|message_model|><|content_text|>...):
  none   no prefill
  empty  EMPTY_THINKING: a closed, empty thinking message
  instr  a closed thinking message that holds one instruction line

    python3 probe_stop.py --url http://127.0.0.1:8081 --model slow --out results/probe/inkling.json [--only s01,s02]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import drivers  # noqa: E402
import replay  # noqa: E402
import score as S  # noqa: E402

INSTR = "Decision only: choose exactly one tool call now. No further deliberation."
PREFILL = {
    "none": "",
    "empty": drivers.EMPTY_THINKING,
    "instr": "<|message_model|><|content_thinking|>" + INSTR + "<|end_message|><|message_model|><|content_text|>",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", default="local")
    ap.add_argument("--prompt", default=os.path.join(HERE, "prompts", "p4.md"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--only")
    ap.add_argument("--max-tokens", type=int, default=2048)
    a = ap.parse_args()
    scenarios, portfolio = replay.load_world()
    only = set(a.only.split(",")) if a.only else None
    system = open(a.prompt).read()
    tools = drivers.openai_tools()
    rows = []
    for sc in scenarios:
        if only and sc["id"] not in only:
            continue
        pf = replay.fresh(portfolio, sc)
        user = S.message_for(sc) + "\n\nCurrent portfolio (what pm_portfolio returns):\n" + json.dumps(pf)
        for cond, pre in PREFILL.items():
            msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
            if pre:
                msgs.append({"role": "assistant", "content": pre})
            body = {"model": a.model, "tools": tools, "temperature": 0, "max_tokens": a.max_tokens, "messages": msgs}
            try:
                r = drivers.post(a.url.rstrip("/") + "/v1/chat/completions", body, 900)
                ch = r["choices"][0]
                m = ch["message"]
                content = m.get("content") or ""
                row = {"id": sc["id"], "cond": cond, "finish": ch.get("finish_reason"),
                       "completion_tokens": (r.get("usage") or {}).get("completion_tokens"),
                       "tool_calls": [c["function"]["name"] for c in (m.get("tool_calls") or [])],
                       "content_len": len(content), "content_head": content[:160],
                       "has_thinking_tokens": "<|content_thinking|>" in content, "has_text_tokens": "<|content_text|>" in content,
                       "has_end_message": "<|end_message|>" in content, "reasoning_field": bool(m.get("reasoning_content"))}
            except Exception as e:  # keep going: a failed request is a finding
                row = {"id": sc["id"], "cond": cond, "error": str(e)[:200]}
            rows.append(row)
            print(row["id"], cond, row.get("finish"), row.get("completion_tokens"), row.get("tool_calls"), row.get("content_len"), flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump({"prompt": a.prompt, "instr": INSTR, "rows": rows}, open(a.out, "w"), indent=1)
    for cond in PREFILL:
        rs = [r for r in rows if r["cond"] == cond and "error" not in r]
        empty = [r for r in rs if not r["tool_calls"] and not r["content_len"]]
        thinking_only = [r for r in rs if not r["tool_calls"] and r["has_thinking_tokens"] and not r["has_text_tokens"]]
        fin = {}
        for r in rs:
            fin[r["finish"]] = fin.get(r["finish"], 0) + 1
        print(f"== {cond}: {len(rs)} turns; no call and no reply {len(empty)}; thinking only {len(thinking_only)}; "
              f"tool call {sum(1 for r in rs if r['tool_calls'])}; plain reply {sum(1 for r in rs if not r['tool_calls'] and r['content_len'] and not r['has_thinking_tokens'])}; finish {fin}")


if __name__ == "__main__":
    main()
