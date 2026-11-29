import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from registry import encode, verdict  # noqa: E402

REGISTER = os.path.join(HERE, "..", "..", "..", "docs", "experiments.md")
TABLE = """## Tier 1: parts

| ID | Claim | It fails if | Needs | Informs | Status |
| --- | --- | --- | --- | --- | --- |
| E-99 | **Two cheap changes help.** Over a set. | no gain \\| over noise | x | y | proposed |

## Tier 3

| ID | Removed | Replaced by | What it tells |
| --- | --- | --- | --- |
| A-99 | a | b | c |
"""


def reg(**kw):
    return {"id": "E-99", "applied_seq": 1, "approved": True, "falsifier": "no gain", "commit": "c1", "items_sha256": "i1",
            "rule": verdict.RULE, **kw}


def trial(a, b, **kw):
    return {"id": "t1", "applied_seq": 2, "commit": "c1", "items_sha256": "i1", "rule": verdict.RULE, "a": a, "b": b,
            "item_ids": [str(i) for i in range(len(a))], **kw}


class EncodeTests(unittest.TestCase):
    def test_parse_small_table(self):
        rows = encode.parse(TABLE)
        self.assertEqual([r["id"] for r in rows], ["E-99"])  # the ablation table has no claim and is skipped
        self.assertEqual(rows[0]["falsifier"], "no gain | over noise")  # an escaped pipe survives
        self.assertEqual(encode.title(rows[0]["claim"]), "Two cheap changes help.")

    def test_ops_cite_the_row(self):
        sha, ops = encode.ops(TABLE)
        self.assertEqual(len(sha), 64)
        fals = [o for o in ops if o.get("qualifiers", {}).get("http://purl.org/dc/terms/type") == encode.FALSIFIER]
        self.assertEqual(len(fals), 1)
        self.assertEqual(fals[0]["references"][0]["span"]["value"], "line=5")

    def test_the_real_register(self):
        rows = encode.parse(open(REGISTER).read())
        ids = [r["id"] for r in rows]
        self.assertIn("E-22", ids)
        self.assertIn("E-23", ids)
        self.assertTrue(all(r["falsifier"] for r in rows if r["id"].startswith("E-2")))


class VerdictTests(unittest.TestCase):
    def test_supported(self):
        a, b = [0] * 20 + [1] * 10, [1] * 28 + [0] * 2
        v = verdict.verdict(reg(), trial(a, b))
        self.assertEqual(v["outcome"], "supported")
        self.assertEqual(len(verdict.verdict_ops("urn:kk:exp:E-99", "urn:kk:trial:E-99:1", v)), 2)

    def test_unsettled_and_refuted(self):
        a = [1, 0] * 10
        self.assertEqual(verdict.verdict(reg(), trial(a, [0, 1] * 10))["outcome"], "unsettled")
        self.assertEqual(verdict.verdict(reg(), trial([1] * 30, [0] * 30))["outcome"], "refuted")

    def test_order_refusals(self):
        a, b = [0] * 10, [1] * 10
        for kw_reg, kw_trial, frag in [({"applied_seq": 5}, {}, "at or after"), ({"approved": False}, {}, "not approved"),
                                       ({"falsifier": ""}, {}, "no falsifier"), ({}, {"commit": "c2"}, "different commit"),
                                       ({}, {"items_sha256": "i2"}, "item set"), ({}, {"rule": "other"}, "decision rule")]:
            v = verdict.verdict(reg(**kw_reg), trial(a, b, **kw_trial))
            self.assertEqual(v["outcome"], "refused")
            self.assertTrue(any(frag in r for r in v["reasons"]), (frag, v))
            self.assertEqual(verdict.verdict_ops("e", "t", v), [])


if __name__ == "__main__":
    unittest.main()
