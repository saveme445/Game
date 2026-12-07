import sqlite3,unittest
from collections import Counter
import battle_coach as c,ai_qualification as q
class CoachTests(unittest.TestCase):
    def test_ingest_deduplicates(self):
        db=sqlite3.connect(":memory:");rows=[{"winner":"a"}]
        self.assertEqual(c.ingest(db,"e","r",rows),1)
        self.assertEqual(c.ingest(db,"e","r",rows),0)
        self.assertEqual(c.ingest(db,"e2","r",rows),1)
    def test_recommend_uses_opponent_context(self):
        t={("a","b","utility"):Counter(loss=8),("a","b","baseline"):Counter(win=8)}
        self.assertEqual(c.recommend(t,"a","b","utility")["historical_preference"],"baseline")
        self.assertEqual(c.recommend(t,"a","c","utility")["historical_preference"],"utility")
    def test_no_rank_without_holdout(self):
        self.assertEqual(q.assess([],"utility","archer")["rank"],"unrated")
        self.assertEqual(q.assess([{"a":"archer","b":"archer","policy_a":"utility","policy_b":"baseline","winner":"a","seed":42}]*200,"utility","archer")["rank"],"unrated")
