import unittest,json
from observer import starter_world,ObserverSession
from map_world import MapWorld
from game import HOME,WILD
from player_progress import chat_row
from player_ui_logic import dialogue_reply
import manor

class ManorTests(unittest.TestCase):
    def setUp(self):
        w=starter_world(42,mapped=True,survival=True)
        w.realtime=True; w.enable_living(new=True); w.enable_settlement("a",new=True)
        manor.enable(w,"a")
        self.w=w; self.m=manor.state(w); self.s=ObserverSession(w)
    def announce(self):
        actor,a=manor.next_order(self.w)
        e=self.s.act(actor,a,"system")
        self.assertTrue(e["ok"])
        self.assertIn("十八點",chat_row(e,"a")["text"])
        return actor
    def test_labor_and_rent(self):
        w=self.w; m=self.m; d=self.announce()
        o=next(o for o in w.objects.values() if o["kind"]=="farm_plot" and o["farm_owner"]=="a" and o["ready_minute"]<=w.minute)
        food=w.characters["a"].inventory["food"]
        e=self.s.act("a",{"action":"harvest","object_id":o["id"]},"human")
        self.assertEqual(e["produced"],3)
        self.assertEqual(m["reserve"],25)
        self.assertEqual(w.settlement["accounts"]["a"]["tax"],1)
        self.assertTrue(w.act("a",{"action":"manor_serve","target":d})["ok"])
        self.assertEqual(w.current_activity("a"),"labor")
        self.assertFalse(w.act("a",{"action":"move","destination":WILD})["ok"])
        w.advance_time(119)
        self.assertEqual(w.characters["a"].inventory["food"],food+3)
        w.advance_time(1)
        self.assertEqual(m["status"],"served")
        self.assertEqual(w.characters["a"].inventory["food"],food+5)
        self.assertEqual(m["reserve"],23)
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
        w.advance_time(1440)
        self.assertEqual(m["status"],"pending")
        self.assertEqual(m["missed_days"],0)
    def test_refusal_punishment_and_escape(self):
        w=self.w; m=self.m; d=self.announce()
        self.assertFalse(w.act("b",{"action":"manor_punish","target":"a"})["ok"])
        self.assertTrue(w.act("a",{"action":"manor_refuse","target":d})["ok"])
        self.assertTrue(w.act("a",{"action":"move","destination":WILD})["ok"])
        self.assertIsNone(manor.next_order(w))
        self.assertTrue(w.act("a",{"action":"move","destination":HOME})["ok"])
        actor,action=manor.next_order(w); hp=w.characters["a"].hp
        e=self.s.act(actor,action,"system")
        self.assertTrue(e["ok"])
        self.assertLess(w.characters["a"].hp,hp)
        self.assertTrue(m["punished"])
        self.assertIsNone(manor.next_order(w))
        self.assertFalse(w.act(d,action)["ok"])
        self.assertIn("處罰",self.s.story())
    def test_cancel_no_ration(self):
        w=self.w; d=self.announce(); food=w.characters["a"].inventory["food"]
        self.assertTrue(w.act("a",{"action":"manor_serve","target":d})["ok"])
        w.advance_time(30); self.assertTrue(w.act("a",{"action":"wake"})["ok"])
        w.advance_time(120)
        self.assertEqual(self.m["status"],"refused")
        self.assertEqual(w.characters["a"].inventory["food"],food)
    def test_dialogue_has_roles_and_requires_response(self):
        w=self.w
        class Mock:
            n=0
            def complete(self,messages,schema,n):
                self.n+=1
                p=json.loads(messages[-1]["content"])
                assert p["local_facts"]["manor"]["role"]=="steward"
                assert p["message"]=="我不想工作"
                if self.n==1: return json.dumps({"speak":False,"text":"","reason":"I prefer to ignore questions"})
                assert schema["properties"]["speak"]["enum"]==[True]
                return json.dumps({"speak":True,"text":"那你今日的口糧就沒了。","reason":"Enforce known duties"})
        mock=Mock()
        r=dialogue_reply(mock,w.observe(self.m["steward"]),"Alden","我不想工作",detailed=True)
        self.assertEqual(mock.n,2)
        self.assertTrue(r["reply"])

    def test_steward_returns_for_next_day(self):
        w=self.w; d=self.announce()
        self.assertTrue(w.act("a",{"action":"manor_serve","target":d})["ok"])
        w.advance_time(120)
        self.assertTrue(w.act(d,{"action":"move","destination":WILD})["ok"])
        w.advance_time(1440)
        actor,a=manor.next_order(w)
        self.assertEqual(actor,d); self.assertEqual(a,{"action":"move","destination":HOME})
        self.assertTrue(w.act(actor,a)["ok"])
        self.assertEqual(manor.next_order(w)[1]["action"],"manor_demand")
    def test_incoming_events_fifo_persist_and_no_loss(self):
        w=self.w
        for i in range(6):
            self.assertTrue(w.act("a",{"action":"talk","target":"b","text":str(i)})["ok"])
        first=w.observe("b")["incoming_interactions"]
        self.assertEqual([m["speech"] for m in first["events"]],["0","1","2","3"])
        self.assertEqual(first["remaining"],2)
        w.act("a",{"action":"talk","target":"b","text":"6"})
        w.acknowledge_interactions("b",[m["id"] for m in first["events"]])
        w=MapWorld.loads(w.dumps())
        later=w.observe("b")["incoming_interactions"]
        self.assertEqual([m["speech"] for m in later["events"]],["4","5","6"])
        self.assertEqual(later["remaining"],0)
        self.assertFalse(w.observe("c")["incoming_interactions"]["events"])
