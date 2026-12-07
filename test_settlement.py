import unittest,json
from observer import starter_world,ObserverSession
from game import HOME,WILD,ROOMS,LODGE
from map_world import MapWorld
from agent import grounded_choices
from settlement import owner_at,account
from player_ui_logic import dialogue_reply
class SettlementTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True,survival=True)
        self.w.realtime=True; self.w.enable_living(new=True)
        self.w.enable_settlement("a",new=True)
    def plot(self,actor="a",ready=True):
        return next(o for o in self.w.objects.values() if o["kind"]=="farm_plot" and o["farm_owner"]==actor and (not ready or o["ready_minute"]<=self.w.minute))
    def test_harvest_sow_and_tax(self):
        w=self.w; o=self.plot(); acc=account(w,"a"); old=w.characters["a"].inventory["food"]
        self.assertFalse(w.act("b",{"action":"harvest","object_id":o["id"]})["ok"])
        self.assertTrue(w.act("a",{"action":"harvest","object_id":o["id"]})["ok"])
        self.assertEqual(w.characters["a"].inventory["food"],old+4)
        self.assertEqual(acc["tax"],1); self.assertIsNone(o["crop"])
        w.advance_time(1440)
        self.assertIsNone(o["crop"])
        self.assertFalse(w.act("a",{"action":"harvest","object_id":o["id"]})["ok"])
        seed=acc["seed"]
        self.assertTrue(w.act("a",{"action":"sow","object_id":o["id"]})["ok"])
        self.assertEqual(acc["seed"],seed-1)
        self.assertEqual(o["ready_minute"],w.minute+15+w.grow_minutes)
        office=next(o["id"] for o in w.objects.values() if o["kind"]=="tax_office")
        self.assertTrue(w.act("a",{"action":"pay_tax","object_id":office})["ok"])
        self.assertEqual(w.settlement["treasury"],1); self.assertEqual(acc["tax"],0)
        self.assertEqual(w.characters["a"].inventory["food"],old+3)
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
    def test_seed_market_and_land(self):
        w=self.w; acc=account(w,"a"); oid=next(o["id"] for o in w.objects.values() if o["kind"]=="market")
        money=acc["coins"]+w.settlement["market"]["coins"]
        seeds=acc["seed"]+w.settlement["market"]["seed"]
        for verb in ("buy","sell"):
            self.assertTrue(w.act("a",{"action":verb,"object_id":oid,"item":"seed"})["ok"])
        self.assertEqual(acc["coins"]+w.settlement["market"]["coins"],money)
        self.assertEqual(acc["seed"]+w.settlement["market"]["seed"],seeds)
        self.assertFalse(w.act("a",{"action":"farm","tile":[12,7]})["ok"])
        self.assertTrue(w.act("a",{"action":"farm","tile":[12,6]})["ok"])
        self.assertIsNone(next(o for o in w.objects.values() if o.get("tile")==[12,6] and o["location"]==HOME)["crop"])
    def test_housing_and_hunger(self):
        w=self.w
        self.assertNotIn(ROOMS[0],w.observe("b")["destinations"])
        self.assertFalse(w.act("b",{"action":"move","destination":ROOMS[0]})["ok"])
        self.assertTrue(w.act("b",{"action":"move","destination":LODGE})["ok"])
        self.assertTrue(w.observe("b")["sleep_beds"])
        w.advance_time(480); self.assertEqual(w.characters["a"].hunger,30)
        self.assertTrue(w.act("a",{"action":"eat"})["ok"])
        self.assertEqual(w.characters["a"].hunger,0)
    def test_combat_and_interrupt(self):
        w=self.w; s=ObserverSession(w)
        self.assertTrue(w.act("b",{"action":"rest"})["ok"])
        e=s.act("a",{"action":"attack","target":"b"},"human")
        self.assertTrue(e["ok"]); self.assertGreater(e["damage"],0)
        self.assertEqual(w.current_activity("b"),"awake")
        self.assertEqual(w.observe("b")["economy"]["threat"]["actor"],"a")
        self.assertIn({"action":"attack","target":"a"},[x["action"] for x in grounded_choices(w.observe("b"))])
        self.assertFalse(w.act("a",{"action":"attack","target":"b"})["ok"])
        self.assertTrue(w.act("b",{"action":"guard"})["ok"])
        hp=w.characters["b"].hp; w.advance_time(5)
        self.assertTrue(w.act("a",{"action":"attack","target":"b"})["ok"])
        self.assertLess(hp-w.characters["b"].hp,e["damage"])
        self.assertTrue(w.act("b",{"action":"rest"})["ok"])
        self.assertTrue(w.act("a",{"action":"talk","target":"b","text":"你好"} )["ok"])
        self.assertEqual(w.current_activity("b"),"awake")
    def test_silence_reason(self):
        class Mock:
            n=0
            def complete(self,*a):
                self.n+=1
                return '{"speak":false,"text":""}' if self.n==1 else '{"speak":true,"text":"別打擾我","reason":"I want to rest"}'
        p=Mock()
        d=dialogue_reply(p,self.w.observe("c"),"Alden","喂",detailed=True)
        self.assertEqual(d["reply"],"別打擾我"); self.assertEqual(p.n,2)
