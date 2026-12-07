import unittest
from game import HOME,WILD
from scenario_tree import start,totals
from map_world import MapWorld
import alpha_story,hunt,combat_core,beast_species

class DawnPlaytest(unittest.TestCase):
    def setup_world(self):
        w=start(42,480); alpha_story.enable_extended(w); return w
    def test_dawn_return(self):
        w=self.setup_world(); w.advance_time(600)
        self.assertEqual(w.characters["a"].location,WILD)
        self.assertFalse(w.act("a",{"action":"move","destination":HOME})["ok"])
        w.advance_time(120)
        self.assertEqual(hunt.view(w,"a")["beast_name"],"棘脊獵獸")
        w=MapWorld.loads(w.dumps()); w.realtime=True
        w.advance_time(540)
        self.assertEqual(hunt.state(w)["dawn_result"],"survived")
        self.assertGreater(w.characters["a"].hp,0)
        self.assertTrue(w.act("a",{"action":"move","destination":HOME})["ok"])
        self.assertIn("a",hunt.state(w)["returned"])
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
    def test_death_drops_marked_item(self):
        w=self.setup_world(); w.advance_time(600)
        c=w.characters["a"]
        oid=next(o["id"] for o in w.objects.values() if o["owner"]=="a" and o["state"]=="carried")
        self.assertTrue(w.act("a",{"action":"mark_item","object_id":oid,"text":"△北"})["ok"])
        before=totals(w)
        c.hp=0; w.advance_time(1)
        self.assertEqual(hunt.state(w)["dawn_result"],"dead")
        self.assertEqual(w.objects[oid]["state"],"dropped")
        self.assertEqual(w.objects[oid]["mark"],"△北")
        self.assertEqual(w.objects[oid]["location"],WILD)
        self.assertEqual(totals(w),before)
        self.assertFalse(w.act("a",{"action":"eat"})["ok"])
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
    def test_unique_loot(self):
        w=self.setup_world(); w.advance_time(720)
        h=hunt.state(w); h["beast_hp"]=1
        self.assertTrue(w.act("a",{"action":"hunt_strike"})["ok"])
        w.advance_time(5)
        self.assertEqual(h["beast_hp"],0)
        ids=list(h["beast_drops"]); self.assertEqual(len(ids),2)
        self.assertFalse(w.act("a",{"action":"hunt_strike"})["ok"])
        self.assertEqual(combat_core.strike(w,h,"a"),0)
        self.assertEqual(h["beast_drops"],ids)
        self.assertTrue(w.act("a",{"action":"pick_up","object_id":ids[0]})["ok"])
        self.assertEqual(w.objects[ids[0]]["owner"],"a")
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
    def test_legacy_species_migration(self):
        w=self.setup_world(); hunt.state(w)["beast_species"]="rift_scent"
        self.assertEqual(hunt.state(MapWorld.loads(w.dumps()))["beast_species"],"ridgeback_hunter")
