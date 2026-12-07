import unittest
from godot_bridge import Lab
import spatial_combat as sc
import parallel_magic as m
import combat_presentation as fx
class ObserverTests(unittest.TestCase):
    def test_real_observer_actions_pause_takeover(self):
        lab=Lab(lobby=True);self.assertTrue(lab.command({"action":"enter","scenario":"observe"}))
        s=sc.state(lab.w);before=lab.w.characters["a"].mana
        self.assertFalse(lab.command({"action":"hunt_heavy"}))
        saw_ring=False;saw_release=False
        for _ in range(180):
            lab.step();v=lab.snapshot()
            saw_ring|=bool(v["cast_visual"])
            saw_release|=any(e["kind"]=="magic" for e in v["visual_events"])
        self.assertGreater(lab.observer_actions,0)
        self.assertLess(lab.w.characters["a"].mana,before)
        self.assertTrue(saw_ring);self.assertTrue(saw_release)
        self.assertTrue(lab.command({"action":"observer_pause"}))
        tick=s["tick"];lab.step();self.assertEqual(s["tick"],tick)
        self.assertTrue(lab.command({"action":"observer_takeover"}))
        lab.step();self.assertGreater(s["tick"],tick)
    def test_rival_uses_physical(self):
        lab=Lab(lobby=True);lab.enter("observe_rival")
        for _ in range(100):lab.step()
        self.assertGreater(lab.observer_actions,0)
        self.assertEqual(lab.snapshot()["observer"],"blade")
    def test_ring_payload_and_interrupt(self):
        lab=Lab(lobby=True);lab.enter("solo");s=sc.state(lab.w)
        self.assertTrue(lab.command({"action":"magic","spell":"ember"}))
        lab.step();v=fx.casting(s,"a")
        self.assertEqual(len(v["rings"][0]["nodes"]),7)
        self.assertGreater(v["due"],v["start"])
        m.interrupted(s,"a")
        self.assertIsNone(fx.casting(s,"a"))
        self.assertEqual(fx.view(s)[-1]["kind"],"interrupt")
