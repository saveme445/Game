import unittest
from godot_bridge import Lab
import mixed_arena,spatial_combat as sc,pvp_duel,battle_terrain as bt
class MixedTests(unittest.TestCase):
    def fixture(self):
        l=Lab(lobby=True);self.assertTrue(l.enter("mixed_huge"))
        return l,sc.state(l.w)
    def test_roster_and_ticks(self):
        l,s=self.fixture()
        self.assertEqual(len(s["positions"]),19)
        self.assertEqual(len(s["multi_species"]),10)
        self.assertEqual(sc.dimensions(s),(2500,2000))
        for _ in range(20):l.step()
        self.assertEqual(s["tick"],20)
    def test_friendly_fire(self):
        l,s=self.fixture();w=l.w
        hp=w.characters["b"].hp
        sc.human_hit(w,s,"a","b","normal",1,direct_damage=20)
        self.assertLess(w.characters["b"].hp,hp)
        self.assertEqual(s["friendly_hits"],1)
    def test_radio_does_not_share_vision(self):
        l,s=self.fixture()
        s["positions"]["a"]=[100,100];s["positions"]["b"]=[110,100];s["positions"]["d"]=[300,100]
        s["radio"]=[{"sender":"b","recipient":"a","tile":[300,100],"seen":0,"deliver":2,"expires":35}]
        s["tick"]=2
        self.assertEqual(len(mixed_arena.radio_receive(s,"a")),1)
        self.assertNotIn("d",[x["id"] for x in pvp_duel.view(l,"a")["people"]])
