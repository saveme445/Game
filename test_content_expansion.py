import unittest
from godot_bridge import Lab
import spatial_combat as sc,parallel_magic as m
class ExpandedContent(unittest.TestCase):
    def test_real_spells_and_physical_profiles(self):
        lab=Lab();s=sc.state(lab.w);c=lab.w.characters["a"]
        self.assertEqual(len(m.SPELLS),35)
        c.hp=50;c.stamina=30
        self.assertTrue(lab.command({"action":"magic","spell":"mend"}))
        for _ in range(15):lab.step()
        self.assertGreaterEqual(c.hp,60)
        self.assertTrue(lab.command({"action":"magic","spell":"vigor"}))
        for _ in range(10):lab.step()
        self.assertGreaterEqual(c.stamina,46)
        for verb in ("quick_cut","thrust","sweep"):
            self.assertIn(verb,sc.COMMANDS)
            self.assertIn(verb,sc.ATTACKS)
    def test_directional_magic_obstruction_and_frost(self):
        lab=Lab(lobby=True);lab.enter("rival");s=sc.state(lab.w)
        s["hostile"].clear();s["positions"]["a"]=[8,9];s["positions"]["b"]=[11,9];s["facing"]["a"]=[1,0]
        before=lab.w.characters["b"].hp
        self.assertTrue(m.resolve_ray(lab.w,s,"a","frost"))
        self.assertLess(lab.w.characters["b"].hp,before)
        self.assertGreaterEqual(s["move_ready"]["b"],s["tick"]+14)
        s["arena_terrain"].append([9,9]);self.assertFalse(m.resolve_ray(lab.w,s,"a","ember"))
    def test_utility_effects_and_unknown(self):
        lab=Lab();s=sc.state(lab.w);c=lab.w.characters["a"]
        self.assertTrue(lab.command({"action":"magic","spell":"focus"}))
        for _ in range(11):lab.step()
        self.assertTrue(m.active_effect(s,"a","focus"))
        self.assertEqual(m.effective_capacity(lab.w,s,"a"),m.capacity(c)+15)
        self.assertTrue(lab.command({"action":"magic","spell":"stride"}))
        for _ in range(9):lab.step()
        self.assertTrue(m.active_effect(s,"a","stride"))
        self.assertFalse(lab.command({"action":"magic","spell":"unknown"}))
