import contextlib
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "manager-env"))
import run_day_system1 as R  # noqa: E402
import test_run_day as T  # noqa: E402


class FallbackTests(unittest.TestCase):
    def test_model_fallback_and_no_skill_control(self):
        srv = HTTPServer(("127.0.0.1", 0), T.Fake)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        with tempfile.TemporaryDirectory() as d:
            days = os.path.join(d, "days")
            os.makedirs(days)
            json.dump({**T.DAY, "id": "mini"}, open(os.path.join(days, "mini.json"), "w"))
            for extra in ([], ["--no-skill"]):
                with contextlib.redirect_stdout(io.StringIO()):
                    R.main(["--fallback", "model", "--url", f"http://127.0.0.1:{srv.server_port}", "--model", "m", "--days", "mini",
                            "--days-dir", days, "--out-dir", d, "--id", "t" + str(len(extra)), "--extra", "{}"] + extra)
            res = json.load(open(os.path.join(d, "t0.days.json")))
            self.assertEqual(len(res["days"][0]["arrivals"]), len(res["days"][0]["system1"]))
            self.assertTrue(all(r["policy"] is None for r in res["days"][0]["system1"]))   # two persons' messages: no policy takes them
            self.assertEqual(res["days"][0]["arrivals"][0]["tokens"]["turns"] > 0, True)   # the model answered
        srv.shutdown()


if __name__ == "__main__":
    unittest.main()
