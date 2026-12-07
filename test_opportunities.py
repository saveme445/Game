import unittest
from scenario_tree import start,totals
from map_world import MapWorld
from game import HOME,WILD
from opportunities import state
from agent import grounded_choices
from walk_scene import layout,reachable
class ParcelTests(unittest.TestCase):
    def setUp(self):
        self.w=start(42,480); self.p=state(self.w)
    def act(self,actor,v,**kwargs):
        return self.w.act(actor,{"action":v,**kwargs})
    def find(self,actor="a"):
        self.assertTrue(self.act(actor,"move",destination=WILD)["ok"])
        oid=self.p["object_id"]
        self.assertIn({"action":"parcel_recover","object_id":oid},[x["action"] for x in grounded_choices(self.w.observe(actor))])
        self.assertFalse(reachable(layout(self.w,WILD),(29,17),{"action":"parcel_recover","object_id":oid},self.w))
        self.assertTrue(self.act(actor,"parcel_recover",object_id=oid)["ok"])
        self.assertNotIn(oid,self.w.objects)
    def test_return(self):
        before=totals(self.w); self.find()
        self.assertFalse(self.act("a","parcel_return",target="e")["ok"])
        self.assertTrue(self.act("a","move",destination=HOME)["ok"])
        money=self.w.settlement["accounts"]["a"]["coins"]
        e=self.act("a","parcel_return",target="e")
        self.assertTrue(e["ok"]); self.assertEqual(e["coins"],5)
        self.assertEqual(self.w.settlement["accounts"]["a"]["coins"],money+5)
        self.assertGreater(self.w.bonds["e"]["a"]["trust"],0)
        self.assertFalse(self.act("a","parcel_return",target="e")["ok"])
        self.assertEqual(totals(self.w),before)
        self.assertEqual(MapWorld.loads(self.w.dumps()).dumps(),self.w.dumps())
    def test_keep_and_story(self):
        before=totals(self.w); self.find()
        food=self.w.characters["a"].inventory["food"]
        self.assertTrue(self.act("a","parcel_keep")["ok"])
        self.assertEqual(self.w.characters["a"].inventory["food"],food+3)
        self.assertEqual(self.p["status"],"kept")
        self.assertFalse(self.act("a","parcel_keep")["ok"])
        self.assertEqual(totals(self.w),before)
        self.assertEqual(self.w.settlement["manor"]["alpha_story"]["ending"],"outside")
    def test_competition_drop_and_reload(self):
        before=totals(self.w); oid=self.p["object_id"]
        self.find("b")
        self.assertTrue(self.act("a","move",destination=WILD)["ok"])
        self.assertFalse(self.act("a","parcel_recover",object_id=oid)["ok"])
        self.assertTrue(self.act("b","parcel_drop")["ok"])
        self.assertTrue(self.act("a","parcel_recover",object_id=self.p["object_id"])["ok"])
        self.assertEqual(state(MapWorld.loads(self.w.dumps()))["carrier"],"a")
        self.w.characters["a"].hp=0
        self.w.advance_time(1)
        self.assertEqual(self.p["status"],"lost")
        self.assertEqual(totals(self.w),before)
