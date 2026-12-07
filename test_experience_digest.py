import unittest
from experience_digest import summarize
class DigestTests(unittest.TestCase):
    def test_compact_counts(self):
        r={"a":"archer","b":"lancer","policy_a":"classic","policy_b":"utility","opening":"long","winner":"b","shots":{"a":8},"arrow_hits":{"a":1},"hp":{"a":0,"b":80}}
        result=summarize([r]*5,"pvp")
        self.assertEqual(len(result),2)
        self.assertEqual(sum(x["counts"]["n"] for x in result),10)
        self.assertTrue(any(x["reflection"] for x in result))
