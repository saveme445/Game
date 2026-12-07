import unittest
from godot_bridge import Lab
import spatial_combat as sc,parallel_magic as m,cast_modes as modes
class CastModeTests(unittest.TestCase):
    def fixture(self):
        l=Lab(lobby=True);l.command({"action":"lab_preset","id":"arcanist"});l.enter("solo")
        s=sc.state(l.w);c=l.w.characters["a"];c.attributes["MANA_CTL"]=100;c.mana=100;c.stamina=100
        m.init(s)["known"]["a"]=list(m.SPELLS)
        return l,s,c
    def test_quick_and_silent(self):
        l,s,c=self.fixture();p=modes.options(l.w,s,"a","ward","quick",1)
        self.assertLess(p["ticks"],m.SPELLS["ward"]["ticks"])
        self.assertGreater(p["mana"],m.cost(s,"a","ward"))
        self.assertTrue(modes.submit(l.w,s,"a","ward","silent",1))
        self.assertTrue(m.active_effect(s,"a","ward"))
        self.assertFalse(modes.submit(l.w,s,"a","ward","silent",1))
        self.assertFalse(modes.submit(l.w,s,"a","ember","silent",1))
    def test_small_circle(self):
        l,s,c=self.fixture()
        self.assertTrue(modes.submit(l.w,s,"a","ward","normal",5))
        cast=m.init(s)["casting"]["a"]
        self.assertEqual(len(cast["circle_cells"]),25)
        self.assertFalse(m.allow_move(l.w,s,"a"))
        s["positions"]["a"]=[9,9];m.tick(l.w,s)
        self.assertNotIn("a",m.init(s)["casting"])
