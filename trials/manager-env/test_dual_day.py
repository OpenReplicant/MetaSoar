import contextlib
import io
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import dual_day

HERE = os.path.dirname(os.path.abspath(__file__))
import test_run_day as T


class Slow(BaseHTTPRequestHandler):
    """A reviewer: says case 1 is wrong, case 2 ok; then writes two notes."""
    seen = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Slow.seen.append(body)
        last = [m for m in body["messages"] if m["role"] == "user"][-1]["content"]
        if "answer one line of JSON" in last or "Output a JSON list" in last and "Case 1:" in last and "Previous notes" not in last:
            txt = '[{"n": 1, "ok": false, "rule": "answered from memory"}, {"n": 2, "ok": true, "rule": ""}]'
        else:
            txt = '["Read the portfolio before answering about state.", "Open a decision for merges."]'
        txt = "<|message_model|><|content_thinking|>" + txt   # as Inkling answers after a closed-thinking prefill
        out = json.dumps({"choices": [{"message": {"role": "assistant", "content": txt}}], "usage": {}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


class DualTests(unittest.TestCase):
    def test_clean_keeps_the_answer(self):
        self.assertEqual(dual_day.clean('<|message_model|><|content_thinking|>[{"n": 1}]'), '[{"n": 1}]')

    def test_parse_objects_lines_and_list(self):
        raw = open(os.path.join(HERE, "fixtures", "review_lines.txt")).read()   # a real Inkling review reply (smoke run 2)
        v = dual_day.parse_objects(raw)
        self.assertGreaterEqual(len(v), 20)
        self.assertEqual(v[0]["n"], 1)
        self.assertTrue(any(x.get("ok") is False and x.get("rule") for x in v))
        self.assertEqual(len(dual_day.parse_objects('[{"n": 1, "ok": true}]')), 1)

    def test_a_rambling_chunk_is_retried_then_skipped(self):
        calls = []
        orig = dual_day.ask
        def fake(url, model, system, user, max_tokens=4000, extra=None, prefill=None):
            calls.append(user)
            if "Case 13:" in user or "Case 1:" in user and "case-b" in user:
                return '{"n": 1, "ok": false, "rule": "the junior should not ' + "ramble " * 50
            return "\n".join(json.dumps({"n": i, "ok": True, "rule": ""}) for i in range(1, 13))
        dual_day.ask = fake
        try:
            cases = [{"message": f"m{i}", "calls": [], "closing_text": ""} for i in range(12)] + \
                    [{"message": "case-b", "calls": [], "closing_text": ""}] * 3
            r = dual_day.review_day("u", "m", "policy", cases)
        finally:
            dual_day.ask = orig
        self.assertEqual(len(r["verdicts"]), 12)          # the first chunk parsed
        self.assertEqual(r["unreviewed"], [13, 14, 15])   # the second rambled twice and was skipped
        self.assertEqual(sum(1 for u in calls if "closed on the same line" in u), 1)   # asked once more, stricter

    def test_helpers(self):
        self.assertEqual(dual_day.parse_list('x [1, "a"] y'), [1, "a"])
        self.assertIsNone(dual_day.parse_list("no list"))
        self.assertIn("Standing notes", dual_day.with_notes("P", ["n1"]))
        self.assertEqual(dual_day.with_notes("P", []), "P")
        days = [{"arrivals": [{"routing_ok": False}, {"routing_ok": True}],
                 "review": {"verdicts": [{"n": 1, "ok": False}, {"n": 2, "ok": False}]}}]
        self.assertEqual(dual_day.reviewer_accuracy(days), {"flagged_wrong_and_was": 1, "flagged_wrong_but_was_ok": 1,
                                                           "missed_wrong": 0, "ok_and_was": 0})

    def test_two_day_loop(self):
        fast = HTTPServer(("127.0.0.1", 0), T.Fake)
        slow = HTTPServer(("127.0.0.1", 0), Slow)
        for s in (fast, slow):
            threading.Thread(target=s.serve_forever, daemon=True).start()
        T.Fake.seen.clear()
        with tempfile.TemporaryDirectory() as d:
            days_dir = os.path.join(d, "days")
            os.makedirs(days_dir)
            for i in (0, 1):
                json.dump({**T.DAY, "id": f"mini-{i}"}, open(os.path.join(days_dir, f"mini-{i}.json"), "w"))
            out = os.path.join(d, "out")
            with contextlib.redirect_stdout(io.StringIO()):
                rc = dual_day.main(["--fast-url", f"http://127.0.0.1:{fast.server_port}", "--slow-url",
                                    f"http://127.0.0.1:{slow.server_port}", "--days", "mini-0,mini-1", "--days-dir", days_dir,
                                    "--out-dir", out, "--extra", "{}"])
            self.assertEqual(rc, 0)
            res = json.load(open(os.path.join(out, "dual.days.json")))
            self.assertEqual(res["days"][0]["notes_used"], [])
            self.assertEqual(len(res["days"][0]["notes_next"]), 2)
            self.assertEqual(len(res["days"][0]["review"]["verdicts"]), 2)   # the reviewer's reply parsed
            self.assertEqual(res["days"][1]["notes_used"], res["days"][0]["notes_next"])
            day1_systems = [b["messages"][0]["content"] for b in T.Fake.seen[-4:]]
            self.assertTrue(any("Standing notes from your reviewer" in s for s in day1_systems))
            # the reviewer never saw a label
            for b in Slow.seen:
                self.assertNotIn("routing_ok", json.dumps(b))
                self.assertNotIn("expected", json.dumps(b))
            # control: no notes, no slow call
            n = len(Slow.seen)
            with contextlib.redirect_stdout(io.StringIO()):
                dual_day.main(["--fast-url", f"http://127.0.0.1:{fast.server_port}", "--no-notes", "--id", "ctl", "--days",
                               "mini-0,mini-1", "--days-dir", days_dir, "--out-dir", out, "--extra", "{}"])
            self.assertEqual(len(Slow.seen), n)
            ctl = json.load(open(os.path.join(out, "ctl.days.json")))
            self.assertEqual(ctl["days"][1]["notes_used"], [])
        fast.shutdown()
        slow.shutdown()


if __name__ == "__main__":
    unittest.main()
