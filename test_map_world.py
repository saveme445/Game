import random
import unittest
from game import Character, HOME, WILD
from map_world import MapWorld, LINKS, LIVING, KITCHEN, BATH, BED
from agent import available_actions
from observer import starter_world, ObserverSession


class MapWorldTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True)

    def do(self,actor,verb,**kwargs):
        return self.w.act(actor,{"action":verb,**kwargs})

    def test_two_stones_sizes_and_identity(self):
        stones=[o for o in self.w.objects.values() if o["kind"]=="stone"]
        self.assertEqual(len(stones),2)
        self.assertNotEqual(stones[0]["size"],stones[1]["size"])
        oid=stones[0]["id"]; size=stones[0]["size"]
        self.assertTrue(self.do("a","move",destination=WILD)["ok"])
        self.assertFalse(self.do("a","pick_up",object_id=oid)["ok"])
        self.assertTrue(self.do("a","gather",object_id=oid)["ok"])
        self.assertEqual(self.w.ground[WILD]["stone"],1)
        self.assertFalse(self.do("a","gather",object_id=oid)["ok"])
        self.assertTrue(self.do("a","drop",item="stone",object_id=oid)["ok"])
        self.assertEqual(self.w.objects[oid]["size"],size)
        self.assertTrue(self.do("a","pick_up",object_id=oid)["ok"])
        self.assertEqual(self.w.objects[oid]["owner"],"a")

    def test_rooms_and_furniture(self):
        self.assertFalse(self.do("a","move",destination=BED)["ok"])
        self.assertTrue(self.do("a","move",destination=LIVING)["ok"])
        self.assertTrue(self.do("a","move",destination=BED)["ok"])
        self.assertNotIn("b",[x["id"] for x in self.w.observe("a")["nearby"]])
        self.w.characters["a"].stamina=50
        bed=next(o["id"] for o in self.w.objects.values() if o["kind"]=="bed")
        self.assertTrue(self.do("a","use",object_id=bed)["ok"])
        self.assertEqual(self.w.characters["a"].stamina,70)
        self.assertFalse(self.do("a","gather",object_id=bed)["ok"])
        self.assertEqual(MapWorld.loads(self.w.dumps()).dumps(),self.w.dumps())

    def test_gift_is_subjective(self):
        b=self.w.characters["b"]
        b.personality["agreeableness"]=0
        b.personality["independence"]=100
        self.assertTrue(self.do("a","give",item="food",target="b")["ok"])
        self.assertLess(self.w.bonds["b"]["a"]["affinity"],0)
        self.assertNotIn("a",self.w.bonds)
        self.assertEqual(len(self.w.life_events),1)
        self.assertEqual(self.w.observe("a")["relationships"],{})
        self.assertIn("a",self.w.observe("b")["relationships"])
        self.assertEqual(MapWorld.loads(self.w.dumps()).bonds,self.w.bonds)

    def test_observer_object_names(self):
        s=ObserverSession(self.w)
        s.act("a",{"action":"move","destination":WILD},"test")
        oid=next(o["id"] for o in self.w.objects.values() if o["kind"]=="stone")
        e=s.act("a",{"action":"gather","object_id":oid},"test")
        self.assertTrue(e["ok"])
        self.assertIn("石頭",s.story())

    def test_seeded_legal_actions_and_conservation(self):
        rng=random.Random(11)
        for i in range(500):
            actor=list(self.w.characters)[i%6]
            actions=available_actions(self.w.observe(actor))
            a=rng.choice(actions)
            before=len(self.w.objects)
            r=self.w.act(actor,a)
            self.assertTrue(r["ok"],(actor,a,r))
            self.assertEqual(len(self.w.objects),before-int(a["action"]=="eat"))
            count=sum(sum(c.inventory.values()) for c in self.w.characters.values())
            count+=sum(sum(g.values()) for g in self.w.ground.values())
            self.assertEqual(count,sum(o["state"]!="furniture" for o in self.w.objects.values()))
        self.assertEqual(MapWorld.loads(self.w.dumps()).dumps(),self.w.dumps())


if __name__=="__main__":
    unittest.main()
