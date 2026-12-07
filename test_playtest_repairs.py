import unittest
from scenario_tree import start
from game import HOME,WILD
import alpha_story,settlement
from walk_scene import player_step,layout

class PlaytestRepairs(unittest.TestCase):
    def test_residents_yield_without_wall_bypass(self):
        w=start(42,480)
        s={"people":{"a":(5,5),"b":(6,5),"c":(5,4),"d":(4,5),"e":(5,6)},
           "objects":{},"doors":{},"field_gate":None}
        self.assertEqual(player_step(w,s,"a",(5,5),"right"),((6,5),("b",)))
        s["doors"]={WILD:(6,5)}
        self.assertEqual(player_step(w,s,"a",(5,5),"right"),((5,5),()))
    def test_exact_six_allocations_and_no_seventh(self):
        w=start(42,480); alpha_story.enable_extended(w)
        c=w.characters["a"]
        allocated=[p for p in settlement.PLOTS if settlement.owner_at(w,p)=="a"]
        self.assertEqual(len(allocated),6)
        for p in allocated:
            if not any(o.get("tile")==list(p) and o["kind"]=="farm_plot" for o in w.objects.values()):
                self.assertTrue(w.act("a",{"action":"farm","tile":list(p)})["ok"])
        self.assertEqual(w.observe("a")["food_production"]["planted"],6)
        c.stamina=c.max_stamina
        self.assertFalse(w.act("a",{"action":"farm","units":1})["ok"])
        self.assertFalse(w.act("a",{"action":"farm","tile":[7,7]})["ok"])
    def test_no_tax_to_person(self):
        w=start(42,480); w.settlement["accounts"]["a"]["tax"]=1
        self.assertFalse(w.act("a",{"action":"pay_tax","target":"d"})["ok"])
        self.assertEqual(w.settlement["accounts"]["a"]["tax"],1)
