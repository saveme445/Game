import unittest
from godot_bridge import Lab
import spatial_combat as sc
class LabLifecycle(unittest.TestCase):
    def test_wait_for_input_and_reset(self):
        lab=Lab();first=lab.snapshot()
        for _ in range(30):lab.step()
        self.assertEqual(lab.snapshot()["tick"],first["tick"])
        self.assertFalse(lab.snapshot()["started"])
        self.assertTrue(lab.command({"action":"start"}))
        lab.step();self.assertEqual(sc.state(lab.w)["tick"],1)
        seq=lab.snapshot()["seq"]
        self.assertTrue(lab.command({"action":"reset"}))
        snap=lab.snapshot();self.assertGreater(snap["seq"],seq)
        self.assertFalse(snap["started"]);self.assertEqual(snap["tick"],0)
