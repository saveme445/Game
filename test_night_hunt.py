import unittest
from scenario_tree import start,totals
from map_world import MapWorld
from game import HOME,WILD
import alpha_story,night_world as night,hunt,manor
from daily_life import elapsed_minutes
class NightHuntTests(unittest.TestCase):
    def setUp(self):
        self.w=start(42,480); alpha_story.enable_extended(self.w); self.h=hunt.state(self.w)
    def go(self,minute): self.w.advance_time(minute-self.w.minute)
    def test_seed_and_boundaries(self):
        forms=[night.form(self.w,1200+i*1440) for i in range(3)]
        self.assertEqual(set(forms),set(night.KINDS))
        self.assertIsNone(night.form(self.w,1199))
        self.assertEqual(night.form(self.w,1200),night.form(self.w,1739))
        self.assertIsNone(night.form(self.w,1740))
        self.assertEqual(night.form(MapWorld.loads(self.w.dumps()),1200),forms[0])
    def test_confiscation_and_dawn(self):
        w=self.w; before=totals(w); self.go(1080)
        self.assertEqual(totals(w),before)
        self.assertEqual(self.h["phase"],"active")
        self.assertEqual(w.characters["a"].location,WILD)
        self.assertEqual(w.settlement["accounts"]["a"]["coins"],0)
        self.assertEqual(w.settlement["accounts"]["a"]["seed"],0)
        self.assertEqual(w.characters["a"].inventory.get("food"),2)
        self.assertFalse(w.act("a",{"action":"move","destination":HOME})["ok"])
        self.assertFalse(any(o.get("farm_owner")=="a" for o in w.objects.values()))
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
        self.go(1740)
        self.assertEqual(self.h["phase"],"ended")
        self.assertGreater(w.characters["a"].hp,0)
        self.assertTrue(w.act("a",{"action":"move","destination":HOME})["ok"])
        self.assertIn("無籍",w.characters["a"].identity)
        self.assertIn("a",self.h["returned"])
        self.assertFalse(manor.steward_on_duty(w))
        self.assertEqual(len(self.h["loot"]),2)
    def test_pursuit_and_cargo(self):
        w=self.w; self.go(1080)
        self.assertTrue(w.act("a",{"action":"hunt_evade"})["ok"])
        hp=w.characters["a"].hp
        self.go(1110)
        self.assertEqual(w.characters["a"].hp,hp)
        self.assertTrue(self.h["pursuit_resolved"])
        warrior=self.h["warrior"]
        w.characters[warrior].location=HOME
        self.go(1260)
        self.assertTrue(self.h["cargo_departed"])
        self.assertEqual(self.h["beast_target"],warrior)
        self.assertTrue(all(w.objects[oid]["owner"]==warrior for oid in self.h["cargo"]))
    def test_knowledge_and_cooldown(self):
        w=self.w
        self.assertTrue(w.act("a",{"action":"learn_night","target":"e"})["ok"])
        self.assertTrue(w.act("a",{"action":"study_night"})["ok"])
        self.assertFalse(w.act("a",{"action":"study_night"})["ok"])
        self.assertIn("night_survival",w.characters["a"].skills)
    def test_ward_and_escape(self):
        w=self.w; self.go(1200)
        sheltered=w.characters["c"].hp
        self.assertTrue(w.act("a",{"action":"hunt_evade"})["ok"])
        self.assertFalse(w.act("a",{"action":"hunt_evade"})["ok"])
        self.go(1230)
        self.assertEqual(w.characters["c"].hp,sheltered)
        self.assertIn("escape",w.characters["a"].skills)
        self.assertFalse(any(y>=14 for x,y in night.tiles(w)))
    def test_fourteen_day_timer_and_accelerated_clock(self):
        w=self.w
        self.assertEqual(elapsed_minutes(1,60),60)
        self.go(1740)
        w.act("a",{"action":"move","destination":HOME})
        # Controlled test: retain actual hunger and survival by eating existing world stock.
        # No claims about economic balance: this fixture transfers food from market.
        while w.minute<night.state(w)["started"]+night.DURATION and w.characters["a"].hp>0:
            c=w.characters["a"]
            if c.hunger>=30:
                if not c.inventory.get("food",0) and w.settlement["market"]["food"]>0:
                    w.settlement["market"]["food"]-=1
                    w.add("food",None,"carried",owner="a"); w.sync()
                w.act("a",{"action":"eat"})
            w.advance_time(60)
        self.assertEqual(night.state(w)["ending"],"survived")
        self.assertEqual(MapWorld.loads(w.dumps()).dumps(),w.dumps())
