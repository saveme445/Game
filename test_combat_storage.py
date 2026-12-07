import unittest
from scenario_tree import start,totals
from game import HOME,WILD,ROOMS
from map_world import MapWorld
import alpha_story,hunt,storage,combat_core
class CombatStorageTests(unittest.TestCase):
    def setUp(self):
        self.w=start(42,480);alpha_story.enable_extended(self.w)
    def test_threat_changes_target(self):
        w=self.w; a,b=w.characters["a"],w.characters["b"]
        self.assertEqual(combat_core.choose_target(w,["a","b"]),"b")
        for k in ("STR","DEX","REF","AGI","CON","MANA_OUT"):a.attributes[k]=100
        a.skills["blade"]=100
        self.assertEqual(combat_core.choose_target(w,["a","b"]),"a")
        w.advance_time(720)
        h=hunt.state(w)
        self.assertEqual(h["beast_target"],"a")
        self.assertTrue(hunt.view(w,"a")["incoming"])
        hp=a.hp
        self.assertTrue(w.act("a",{"action":"hunt_evade"})["ok"])
        w.advance_time(5)
        # Only environmental exposure can reduce HP during this window.
        self.assertLess(hp-a.hp,1)
    def test_remote_food_not_available(self):
        w=self.w;a=w.characters["a"]; food=storage.stored(w,"a",ROOMS[-1])[0]
        self.assertFalse(w.act("a",{"action":"withdraw_item","object_id":food["id"]})["ok"])
        self.assertFalse(w.act("a",{"action":"eat","object_id":food["id"]})["ok"])
        a.location=ROOMS[-1]
        self.assertTrue(w.act("a",{"action":"withdraw_item","object_id":food["id"]})["ok"])
        self.assertTrue(w.act("a",{"action":"store_item","object_id":food["id"]})["ok"])
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
    def test_freight_identity_and_conservation(self):
        w=self.w;a=w.characters["a"];a.location=ROOMS[-1]
        oid=storage.stored(w,"a",a.location)[0]["id"]
        before=totals(w)
        self.assertTrue(w.act("a",{"action":"ship_item","object_id":oid,"destination":HOME})["ok"])
        self.assertEqual(w.objects[oid]["state"],"transit")
        self.assertFalse(w.act("a",{"action":"withdraw_item","object_id":oid})["ok"])
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
        w.advance_time(60)
        self.assertIn(w.objects[oid]["state"],("stored","dropped"))
        self.assertEqual(before,totals(w))
    def test_pack_capacity(self):
        w=self.w;a=w.characters["a"];a.location=WILD
        while storage.can_add(w,"a",1):
            w.add("food",None,"carried",owner="a");w.sync()
        o=next(o for o in w.objects.values() if o["state"]=="natural" and o["kind"]=="food")
        before=w.dumps()
        self.assertFalse(w.act("a",{"action":"gather","object_id":o["id"]})["ok"])
        self.assertEqual(before,w.dumps())
    def test_windup_persist_and_strike(self):
        w=self.w;w.advance_time(720);h=hunt.state(w)
        self.assertIsNotNone(h["windup"])
        before=h["beast_hp"]
        self.assertTrue(w.act("a",{"action":"hunt_strike"})["ok"])
        self.assertEqual(h["beast_hp"],before)
        restored=MapWorld.loads(w.dumps());restored.realtime=True
        restored.advance_time(5)
        self.assertLess(hunt.state(restored)["beast_hp"],before)
