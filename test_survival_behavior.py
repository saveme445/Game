import unittest
from observer import starter_world, ObserverSession
from map_world import MapWorld
from agent import grounded_choices

class SurvivalBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True,survival=True)
        self.s=ObserverSession(self.w)

    def act(self,actor,verb,**kw):
        return self.s.act(actor,{"action":verb,**kw},"test")

    def test_farm_and_save(self):
        self.assertTrue(self.act("a","farm")["ok"])
        self.assertFalse(self.act("a","farm")["ok"])
        self.assertFalse(self.act("a","harvest")["ok"])
        for _ in range(8): self.act("a","rest")
        self.assertTrue(any(x["action"]["action"]=="harvest" for x in grounded_choices(self.w.observe("a"))))
        self.assertTrue(self.act("a","harvest")["ok"])
        self.assertEqual(self.w.characters["a"].inventory["food"],5)
        self.assertFalse(self.act("a","harvest")["ok"])
        self.assertEqual(MapWorld.loads(self.w.dumps()).dumps(),self.w.dumps())

    def test_starvation_and_death(self):
        a=self.w.characters["a"]
        a.hunger=100
        a.hp=3
        self.assertTrue(self.act("a","rest")["ok"])
        self.assertEqual(a.hp,1)
        self.act("b","rest")
        self.assertEqual(a.hp,0)
        self.assertFalse(self.act("a","eat")["ok"])
        self.assertNotIn("a",[x["id"] for x in self.w.observe("b")["nearby"]])

    def test_surplus_and_repetition(self):
        self.assertTrue(self.act("a","eat")["ok"])
        p=self.w.minds["a"]["behavior"]
        self.assertGreater(p["body_mass_index"],100)
        self.assertFalse(self.act("a","eat")["ok"])
        mass=p["body_mass_index"]
        self.assertEqual(mass,p["body_mass_index"])
        self.act("a","talk",target="b",text="Hello")
        self.act("a","talk",target="b",text="Hello")
        self.assertGreater(p["repetition"],0)
        self.assertLess(self.w.bonds["b"]["a"]["affinity"],0)

    def test_proposal_no_free_items(self):
        n=len(self.w.objects)
        self.assertTrue(self.act("a","propose",text="Build a mill")["ok"])
        self.assertEqual(len(self.w.objects),n)
        self.assertEqual(self.w.projects[0]["status"],"pending_review")
        self.assertEqual(MapWorld.loads(self.w.dumps()).projects,self.w.projects)

    def test_forgotten_promise_weight(self):
        self.act("a","promise",target="b",text="Bring food")
        self.w.minds["a"]["promise_reliability"]=0
        low=self.w.observe("a")["thought_context"]["recalled"][0]["priority"]
        self.w.minds["a"]["promise_reliability"]=1
        high=self.w.observe("a")["thought_context"]["recalled"][0]["priority"]
        self.assertGreater(high,low)

if __name__=="__main__":
    unittest.main()
