import unittest
from observer import ObserverSession, starter_world
from map_world import MapWorld, FARM_CAPACITY
from agent import grounded_choices

class FarmConflictTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True,survival=True)
        self.s=ObserverSession(self.w)
    def act(self,actor,verb,**kw):
        return self.s.act(actor,{"action":verb,**kw},"test")
    def test_parallel_nine(self):
        self.assertTrue(self.act("a","farm",units=9)["ok"])
        self.assertEqual(self.w.minute,540)
        plots=[o for o in self.w.objects.values() if o["kind"]=="farm_plot"]
        self.assertEqual(len(plots),9)
        self.assertEqual({p["ready_minute"] for p in plots},{1020})
        self.assertFalse(self.act("b","harvest",units=9)["ok"])
        for _ in range(8): self.act("b","rest")
        e=self.act("b","harvest",units=9)
        self.assertTrue(e["ok"])
        self.assertEqual(e["produced"],36)
        self.assertEqual(self.w.characters["b"].inventory["food"],37)
        self.assertEqual({p["ready_minute"] for p in plots},{1770})
        self.assertEqual(MapWorld.loads(self.w.dumps()).dumps(),self.w.dumps())
    def test_land_cap_and_atomic(self):
        for a in "abcd": self.assertTrue(self.act(a,"farm",units=9)["ok"])
        self.assertEqual(sum(o["kind"]=="farm_plot" for o in self.w.objects.values()),FARM_CAPACITY)
        before=self.w.minute
        self.assertFalse(self.act("e","farm")["ok"])
        self.assertEqual(before,self.w.minute)
        self.assertFalse(any(x["action"]["action"]=="farm" for x in grounded_choices(self.w.observe("e"))))
    def test_contest_transfer_and_memory(self):
        self.w.characters["a"].attributes["STR"]=100
        n=len(self.w.objects)
        e=self.act("a","seize_food",target="b")
        self.assertTrue(e["ok"])
        self.assertEqual(e["conflict"]["transferred"],1)
        self.assertEqual(self.w.characters["a"].inventory["food"],2)
        self.assertEqual(self.w.characters["b"].inventory.get("food",0),0)
        self.assertEqual(len(self.w.objects),n)
        self.assertLess(self.w.bonds["b"]["a"]["trust"],0)
        self.assertEqual(self.w.minds["b"]["memories"][-1]["verb"],"seize_food")
        self.assertEqual(self.act("a","seize_food",target="b")["conflict"]["transferred"],0)
    def test_resist_and_absent(self):
        self.w.characters["b"].attributes["STR"]=100
        e=self.act("a","seize_food",target="b")
        self.assertTrue(e["ok"])
        self.assertFalse(e["conflict"]["won"])
        self.assertEqual(self.w.characters["a"].inventory["food"],1)
        self.act("b","move",destination="World/Wilderness")
        self.assertFalse(self.act("a","seize_food",target="b")["ok"])
if __name__=="__main__":
    unittest.main()
