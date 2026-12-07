import unittest
from godot_bridge import Lab
import spatial_combat as sc,special_commitment as special,combat_presentation as fx
from advanced_tactics import plan
class ShowcaseTests(unittest.TestCase):
    def test_real_rhythm(self):
        l=Lab(lobby=True);l.command({"action":"lab_kit","id":"short_sword"});l.enter("solo")
        s=sc.state(l.w);s["positions"]["a"]=[10,10];s["beast"]=[11,10]
        l.w.characters["a"].stamina=100;l.w.characters["a"].hp=25
        self.assertTrue(special.begin(l.w,s,"a","rhythm"))
        start=s["tick"]
        for i,key in enumerate(s["special_attempt"]["a"]["pattern"][:]):
            s["tick"]=start+8+8*i
            self.assertTrue(special.press(l.w,s,"a",key))
        self.assertTrue(s["pending"]["a"]["special"])
        self.assertTrue(any(e["kind"]=="commit_release" for e in fx.view(s)))
        self.assertFalse(any(e["kind"]=="commit_hit" for e in fx.view(s)))
    def test_early_key_fails(self):
        l=Lab(lobby=True);l.enter("solo");s=sc.state(l.w);s["positions"]["a"]=[10,10];s["beast"]=[11,10]
        l.w.characters["a"].hp=25
        self.assertTrue(special.begin(l.w,s,"a","rhythm"))
        self.assertFalse(special.press(l.w,s,"a","J"))
        self.assertNotIn("a",s["special_attempt"])
    def test_new_monster(self):
        l=Lab(lobby=True);self.assertTrue(l.command({"action":"lab_monster","id":"ironhorn"}));self.assertTrue(l.enter("observe"))
        for _ in range(40):l.step()
        self.assertEqual(l.snapshot()["monster_choice"],"ironhorn")
