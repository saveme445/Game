import unittest
from godot_bridge import Lab
class OpsTests(unittest.TestCase):
    def test_ai_configuration(self):
        l=Lab(lobby=True)
        for key,value in (("lab_policy","bt"),("duel_policy_a","utility"),("duel_policy_b","bt"),("duel_opponent","lancer"),("lab_monster","sentinel")):
            self.assertTrue(l.command({"action":key,"id":value}))
        self.assertFalse(l.command({"action":"lab_policy","id":"unknown"}))
        self.assertTrue(l.enter("pvp"))
        self.assertEqual(l.duel["policies"],{"a":"utility","b":"bt"})
        self.assertEqual(l.duel["builds"]["b"],"lancer")
        for _ in range(5):l.step()
    def test_pve_selection(self):
        l=Lab(lobby=True);self.assertTrue(l.command({"action":"lab_policy","id":"bt"}));l.enter("observe")
        self.assertEqual(l.tactical_policy,"bt")
