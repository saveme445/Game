import unittest
from godot_bridge import Lab
import arena_grid as g,spatial_combat as sc,battle_terrain as bt
class HugeTests(unittest.TestCase):
    def test_huge_pve(self):
        l=Lab(lobby=True);self.assertTrue(l.enter("observe_huge"));s=sc.state(l.w)
        self.assertEqual(sc.dimensions(s),g.HUGE);self.assertLess(len(s["arena_terrain"]),3000)
        self.assertEqual(len(l.snapshot(render=True)["terrain_view"]["cells"]),540)
        for _ in range(12):l.step()
        sc.validate(l.w,s)
    def test_huge_pvp(self):
        l=Lab(lobby=True);self.assertTrue(l.enter("pvp_huge"));s=sc.state(l.w)
        self.assertEqual(sc.dimensions(s),g.HUGE)
        for _ in range(12):l.step()
        self.assertTrue(all(g.legal(p,set(),g.HUGE) for p in s["positions"].values()))
