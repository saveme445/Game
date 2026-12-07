import unittest
from godot_bridge import Lab
import spatial_combat as sc
import arena_grid as grid
class LargeArenaTests(unittest.TestCase):
    def test_bounds_and_path(self):
        lab=Lab(lobby=True);self.assertTrue(lab.enter("large"));s=sc.state(lab.w)
        self.assertEqual(lab.snapshot()["arena_size"],[500,250])
        self.assertTrue(sc.move(lab.w,"a",1,0))
        self.assertEqual(s["positions"]["a"],[246,125])
        self.assertFalse(grid.legal((500,249),set(),grid.LARGE))
        self.assertEqual(sc.step_toward((400,200),(499,200),set(),grid.LARGE),(401,200))
        sc.validate(lab.w,s)
    def test_large_attack_and_small_unchanged(self):
        lab=Lab(lobby=True);lab.enter("large");s=sc.state(lab.w)
        s["positions"]["a"]=[249,125]
        self.assertTrue(lab.command({"action":"hunt_strike"}))
        self.assertIn((250,125),sc.pending_cells(lab.w,s,"a",s["pending"]["a"]))
        lab=Lab(lobby=True);lab.enter("solo");self.assertEqual(lab.snapshot()["arena_size"],[30,18])
    def test_large_observer_steps(self):
        lab=Lab(lobby=True);lab.enter("observe_large")
        for _ in range(80):lab.step()
        self.assertGreater(lab.observer_actions,0)
