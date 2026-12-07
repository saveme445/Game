import unittest
import json
from observer import starter_world,ObserverSession
from game import HOME,WILD,ROOMS
from agent import choose_grounded,grounded_choices
from village_context import context,route
from daily_life import time_label,tint,elapsed_minutes
from walk_scene import seed_existing_crops
LIVING,KITCHEN,BATH,BED=ROOMS
class VillageContextTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True,survival=True)
        self.w.realtime=True
        self.w.enable_living(new=True)
        seed_existing_crops(self.w)
    def test_known_routes_and_goals(self):
        o=self.w.observe("d")
        self.assertEqual(route(WILD,BED),[HOME,LIVING,BED])
        ctx=context(o)
        self.assertIn(WILD,[p["place"] for p in ctx["possible_purposes"]])
        self.assertEqual(ctx["possible_purposes"][0]["next_step"],WILD)
        choices=grounded_choices(o)
        self.assertEqual(choices[0]["action"],{"action":"move","destination":WILD})
        self.assertTrue(any(c["action"]["action"]=="farm" for c in choices))
        self.assertNotIn("luck",json.dumps(ctx))
    def test_model_adapter_cross_scene_and_sleep(self):
        w=self.w; sess=ObserverSession(w)
        def choose(cid,action):
            def mock(messages,schema):
                p=json.loads(messages[-1]["content"])
                self.assertIn("local_life",p["observation"])
                idx=next(c["index"] for c in p["choices"] if c["action"]==action)
                return json.dumps(dict(focus="goal",intent="travel",goal="life",expected="result",important_memory=0,choice=idx,text=""))
            dec=choose_grounded(w.observe(cid),mock)
            self.assertTrue(sess.act(cid,dec["action"],"ai",dec)["ok"])
        choose("d",{"action":"move","destination":WILD})
        self.assertEqual(w.characters["d"].location,WILD)
        self.assertTrue(any(c["action"]["action"]=="gather" for c in grounded_choices(w.observe("d"))))
        w.daily["d"]["sleep_pressure"]=85
        self.assertEqual(context(w.observe("d"))["possible_purposes"][0]["next_step"],HOME)
        for dest in (HOME,LIVING,BED): choose("d",{"action":"move","destination":dest})
        choose("d",{"action":"sleep","object_id":w.observe("d")["sleep_beds"][0]})
        w.advance_time(480)
        self.assertEqual(w.current_activity("d"),"awake")
        self.assertLess(w.daily["d"]["sleep_pressure"],85)
    def test_clock(self):
        self.assertEqual(elapsed_minutes(1,1),1)
        self.assertEqual(elapsed_minutes(2,6),12)
        self.assertEqual(elapsed_minutes(100,3),15)
        self.assertIn("夜晚",time_label(23*60))
        self.assertEqual(tint("#64845c",8*60),"#64845c")
        self.assertNotEqual(tint("#64845c",23*60),"#64845c")
