import unittest
from godot_bridge import Lab
import spatial_combat as sc,special_commitment as special,combat_presentation as fx
class RoleCommitTests(unittest.TestCase):
    def setup_lab(self,kit):
        l=Lab(lobby=True);l.command({"action":"lab_kit","id":kit});l.enter("solo")
        return l,sc.state(l.w)
    def test_earned_and_cooldown(self):
        l,s=self.setup_lab("greatsword")
        self.assertFalse(special.begin(l.w,s,"a","sequence"))
        for _ in range(3):fx.emit(s,"perfect_guard","a",origin=s["positions"]["a"])
        self.assertTrue(special.begin(l.w,s,"a","sequence"))
        self.assertFalse(special.press(l.w,s,"a","J"))
        self.assertFalse(special.eligible(l.w,s,"a"))
        self.assertEqual(special.status(l.w,s,"a")["count"],0)
    def test_minimum_spacing_and_weapon_geometry(self):
        l,s=self.setup_lab("spear");l.w.characters["a"].hp=25
        self.assertTrue(special.begin(l.w,s,"a","sequence"));a=s["special_attempt"]["a"];start=s["tick"]
        for i,key in enumerate(a["pattern"]):
            s["tick"]=start+6*(i+1);self.assertTrue(special.press(l.w,s,"a",key))
        self.assertEqual(s["pending"]["a"]["reach"],5)
        self.assertEqual(s["pending"]["a"]["commit_shape"],"lance")
        self.assertIn("a",s["commit_desperate"])
