import unittest
from godot_bridge import Lab
import spatial_combat as sc,ranged_support as r
class SupportTests(unittest.TestCase):
    def test_delayed_finite_zone(self):
        l=Lab(lobby=True);l.command({"action":"lab_preset","id":"archer"});l.enter("large")
        s=sc.state(l.w);s["terrain_features"]=[];s["terrain_objects"]={};s["arena_terrain"]=[]
        s["positions"]["a"]=[230,125];s["beast"]=[245,125]
        self.assertTrue(r.place(l.w,s,"a"));self.assertEqual(s["support_charges"]["a"],2)
        r.tick(l.w,s);self.assertEqual(s["support_zones"][0]["affected"],[])
        s["tick"]=8;r.tick(l.w,s);self.assertIn("beast",s["support_zones"][0]["affected"])
        self.assertGreaterEqual(s["move_ready"]["beast"],18)
