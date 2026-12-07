import unittest
from godot_bridge import Lab
import spatial_combat as sc,parallel_magic as m
class ParallelMagicTests(unittest.TestCase):
    def test_parallel_and_mana(self):
        lab=Lab();s=sc.state(lab.w);c=lab.w.characters["a"];mana=c.mana
        self.assertTrue(lab.command({"action":"hunt_strike"}))
        self.assertTrue(lab.command({"action":"magic","spell":"enchant"}))
        lab.step()
        self.assertIn("a",s["pending"])
        self.assertIn("a",m.init(s)["casting"])
        self.assertLess(c.mana,mana)
        for _ in range(12):lab.step()
        self.assertIn("enchant",m.init(s)["effects"]["a"])
    def test_two_hand_conflict(self):
        lab=Lab();s=sc.state(lab.w);self.assertTrue(lab.command({"action":"magic","spell":"disrupt"}));lab.step()
        self.assertFalse(lab.command({"action":"hunt_strike"}))
        self.assertNotIn("a",s["pending"])
        for _ in range(7):lab.step()
        self.assertTrue(lab.command({"action":"hunt_strike"}))
        self.assertEqual(len(sc.queued(lab.w,"a")),1)
        for _ in range(3):lab.step()
        self.assertIn("a",s["pending"])
    def test_knowledge_and_interrupt(self):
        lab=Lab();s=sc.state(lab.w);m.init(s)["known"]["a"]=[]
        self.assertFalse(lab.command({"action":"magic","spell":"enchant"}))
        m.init(s)["known"]["a"]=["enchant"];lab.command({"action":"magic","spell":"enchant"});lab.step()
        m.interrupted(s,"a");self.assertNotIn("a",m.init(s)["casting"])
        self.assertFalse(lab.command({"action":"arbitrary","path":"save.json"}))
