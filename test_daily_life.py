import unittest
from observer import starter_world
from map_world import MapWorld,HOME,LIVING,BED
from walk_scene import seed_existing_crops
from daily_life import phase,GROW_MINUTES
from agent import available_actions
class DailyTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True,survival=True)
        self.w.realtime=True
        self.w.enable_living(new=True)
    def test_day_crop(self):
        w=self.w
        self.assertEqual(phase(w.minute),"白天")
        self.assertEqual(phase(23*60),"夜晚")
        seed_existing_crops(w)
        self.assertEqual(w.observe("a")["food_production"]["ready"],3)
        self.assertTrue(w.act("a",{"action":"harvest","units":1})["ok"])
        self.assertTrue(any(o.get("ready_minute")==w.minute+30+GROW_MINUTES for o in w.objects.values()))
    def test_sleep_is_elapsed_not_instant(self):
        w=self.w
        for dest in (LIVING,BED): self.assertTrue(w.act("a",{"action":"move","destination":dest})["ok"])
        c=w.characters["a"]; c.stamina=20
        w.daily["a"]["sleep_pressure"]=90
        oid=w.observe("a")["sleep_beds"][0]
        self.assertIn({"action":"sleep","object_id":oid},available_actions(w.observe("a")))
        self.assertTrue(w.act("a",{"action":"sleep","object_id":oid})["ok"])
        self.assertEqual(c.stamina,20)
        self.assertFalse(w.act("a",{"action":"move","destination":LIVING})["ok"])
        w.advance_time(240)
        self.assertEqual(c.stamina,40)
        self.assertEqual(w.daily["a"]["sleep_pressure"],40)
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
        self.assertTrue(w.act("a",{"action":"wake"})["ok"])
        self.assertEqual(w.current_activity("a"),"awake")
    def test_wake_after_duration(self):
        w=self.w
        for dest in (LIVING,BED): w.act("a",{"action":"move","destination":dest})
        w.act("a",{"action":"sleep","object_id":w.observe("a")["sleep_beds"][0]})
        w.advance_time(480)
        self.assertEqual(w.current_activity("a"),"awake")
