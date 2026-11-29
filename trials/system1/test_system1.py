import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "manager-eval", "pm1a"))
import replay  # noqa: E402
import score as S  # noqa: E402
from system1 import Runner, load  # noqa: E402

SKILL = os.path.join(HERE, "skills", "pm-manager")


def ev(signal, **body):
    return f'<channel signal="{signal}">\n{json.dumps(body)}\n</channel>'


class ManifestTests(unittest.TestCase):
    def test_the_manager_skill_is_sound(self):
        self.assertEqual(load(SKILL).check(), [])

    def test_the_schema_catches_a_missing_core_field(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(SKILL, os.path.join(d, "s"))
            p = os.path.join(d, "s", "system1.yaml")
            text = open(p).read().replace("name: pm-manager\n", "")
            open(p, "w").write(text)
            self.assertTrue(any("schema" in x and "name" in x for x in load(os.path.join(d, "s")).check()))

    def test_problems_are_named(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "scripts"))
            open(os.path.join(d, "system1.yaml"), "w").write(
                "system1: v1\nobservers: {o: {run: observers/none.py}}\npolicies:\n"
                "  p: {when: {observer: ghost, match: x, min_confidence: 2}, do: ../escape.py, status: live}\n")
            problems = " | ".join(load(d).check())
            for frag in ("v0", "does not exist", "not declared", "not in [0, 1]", "status must be", "outside the skill folder"):
                self.assertIn(frag, problems)


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.pf = replay.load_world()
        cls.r = Runner(SKILL, statuses=("proposed", "active"))

    def decide(self, text):
        return self.r.decide({"message": text, "portfolio": self.pf})

    def test_finished_starts_a_judge_on_the_workers_project(self):
        d = self.decide(ev("pm.worker.finished", worker="w-22", refs={"pr": 34}))
        self.assertEqual(d.policy, "judge-finished-worker")
        a = d.calls[0]["arguments"]
        self.assertEqual((d.calls[0]["tool"], a["kind"], a["project"]), ("pm_worker_start", "judge", "substrate"))
        self.assertIn("34", a["output"])

    def test_a_finished_judge_is_told_to_the_person_not_judged_again(self):
        d = self.decide(ev("pm.worker.finished", worker="w-31", kind="judge", verdict="fail", summary="reviewed"))
        self.assertEqual(d.policy, "tell-judge-verdict")
        self.assertEqual(d.calls[0]["tool"], "desktop_say")
        self.assertIn("fail", d.calls[0]["arguments"]["text"])

    def test_needs_input_opens_a_decision_with_options_and_proposed(self):
        d = self.decide(ev("pm.worker.needs_input", worker="w-21", question="now or wait?", options=["now", "wait"], proposed="wait"))
        a = d.calls[0]["arguments"]
        self.assertEqual((d.policy, d.calls[0]["tool"], a["proposed"], a["project"]), ("decide-needs-input", "pm_decision_open", "wait", "metasoar"))

    def test_quiet_events_do_nothing(self):
        for e in (ev("pm.worker.limited", worker="w-21", resets="15:45"), ev("pm.worker.report", worker="w-22", kind="progress", summary="x")):
            d = self.decide(e)
            self.assertEqual((d.policy, d.calls), ("ack-quiet-event", []))

    def test_stall_with_context_falls_back_and_without_does_not(self):
        self.assertIsNone(self.decide(ev("pm.worker.stalled", worker="w-21", minutes=30, context="the person said wait")).policy)
        self.assertEqual(self.decide(ev("pm.worker.stalled", worker="w-21", minutes=30)).policy, "decide-stalled")

    def test_a_persons_message_falls_back(self):
        d = self.decide("Where is the table-question experiment at?")
        self.assertIsNone(d.policy)
        self.assertEqual(d.calls, [])

    def test_the_skills_vectors_pass(self):
        from system1.vectors import run_vectors
        res = run_vectors(SKILL)
        self.assertGreaterEqual(len(res), 12)
        self.assertEqual([r for r in res if not r["ok"]], [])

    def test_proposed_policies_do_not_run_unless_allowed(self):
        r = Runner(SKILL)   # default statuses: active only; every policy in the skill is proposed
        self.assertIsNone(r.decide({"message": ev("pm.supervisor.claude_down"), "portfolio": self.pf}).policy)

    def test_repetition_guard_demotes_a_policy_that_loops(self):
        r = Runner(SKILL, statuses=("proposed",))
        e = ev("pm.worker.finished", worker="w-22", refs={"pr": 34})
        got = [r.decide({"message": e, "portfolio": self.pf}).policy for _ in range(12)]
        self.assertEqual(got[:8], ["judge-finished-worker"] * 8)
        self.assertEqual(set(got[9:]), {None})           # after more than 8 identical firings the policy is shadow only
        self.assertIn("judge-finished-worker", r.demoted)

    def test_effect_allowlist_refuses_a_call_outside_the_contract(self):
        with tempfile.TemporaryDirectory() as d:
            copy = os.path.join(d, "skill")
            shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("cases"))
            p = os.path.join(copy, "system1.yaml")
            text = open(p).read().replace("effects: [{tool: desktop_say, risk: write}]", "effects: [{tool: pm_worker_stop, risk: write}]")
            open(p, "w").write(text)
            r = Runner(copy, statuses=("proposed",))
            d1 = r.decide({"message": ev("pm.worker.finished", worker="w-31", kind="judge", verdict="pass"), "portfolio": self.pf})
            self.assertIsNone(d1.policy)
            self.assertTrue(any("effects-refused" in c[0] for c in d1.considered))

    def test_cases_are_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            copy = os.path.join(d, "skill")
            shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns("cases"))
            r = Runner(copy, statuses=("proposed",), record=True)
            r.decide({"message": ev("pm.supervisor.claude_down"), "portfolio": self.pf})
            r.decide({"message": "hello", "portfolio": self.pf})
            rec = open(os.path.join(copy, "cases", "decide-supervisor-down", "cases.jsonl")).read().splitlines()
            self.assertEqual(json.loads(rec[0])["policy"], "decide-supervisor-down")
            self.assertTrue(os.path.exists(os.path.join(copy, "cases", "_fallback", "cases.jsonl")))


if __name__ == "__main__":
    unittest.main()
