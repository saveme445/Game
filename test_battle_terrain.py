import unittest
from godot_bridge import Lab
import battle_terrain as bt,spatial_combat as sc,pvp_duel
class TerrainTests(unittest.TestCase):
    def test_cover_and_vis(self):
        s={"terrain_objects":{"2,0":{"height":8}}}
        self.assertFalse(bt.visible(s,(0,0),(4,0),100))
        self.assertFalse(bt.visible({},(0,0),(150,0),50))
        self.assertTrue(bt.visible({},(0,0),(150,0),100))
        self.assertTrue(bt.visible(s,(0,0),(1,0),100))
    def test_height_range(self):
        self.assertEqual(bt.range_at_height(140,0),140)
        self.assertGreater(bt.range_at_height(140,100),140)
        self.assertLess(bt.range_at_height(140,-20),140)
    def test_contact_and_destroy(self):
        s={"terrain_objects":{"1,0":{"height":6,"hp":10}},"arena_terrain":[[1,0]],"terrain_rev":0}
        hits,blocked=bt.contact(s,(0,0),{(1,0),(2,0)})
        self.assertEqual(hits,set());self.assertEqual(blocked,{(1,0)})
        self.assertEqual(bt.damage(None,s,"a",(1,0),11),"障礙破壞")
        self.assertEqual(bt.contact(s,(0,0),{(2,0)})[0],{(2,0)})
    def test_large_fixture_lancer(self):
        l=Lab(lobby=True);l.command({"action":"lab_preset","id":"lancer"});l.enter("large")
        self.assertEqual(l.kit,"spear");self.assertEqual(l.snapshot()["terrain_view"]["height"],bt.elevation(sc.state(l.w),sc.state(l.w)["positions"]["a"]))
    def test_visibility_in_duel(self):
        l=Lab(lobby=True);l.enter("rival");pvp_duel.configure(l,"vanguard","sniper","classic","utility","long")
        s=sc.state(l.w);s["terrain_features"]=[];s["terrain_objects"]={};s["arena_terrain"]=[]
        self.assertNotIn("b",[r["id"] for r in pvp_duel.view(l,"a")["people"]])
        self.assertIn("a",[r["id"] for r in pvp_duel.view(l,"b")["people"]])
        for _ in range(10):l.step()
    def test_arc_end_and_cover(self):
        p={"length":20,"start_z":11.7,"end_z":1,"arc":5}
        self.assertAlmostEqual(bt.arc_height(p,0),11.7)
        self.assertAlmostEqual(bt.arc_height(p,20),1)
        self.assertGreater(bt.arc_height(p,10),(11.7+1)/2)
    def test_stationary_precision_arc_hits(self):
        l=Lab(lobby=True);l.command({"action":"lab_preset","id":"sniper"});l.enter("large");s=sc.state(l.w)
        s["terrain_features"]=[];s["terrain_objects"]={};s["arena_terrain"]=[]
        s["positions"]["a"]=[200,125];s["beast"]=[280,125];s["ready"]["beast"]=10000;s["move_ready"]["beast"]=10000
        hp=l.w.settlement["hunt"]["beast_hp"]
        self.assertTrue(l.command({"action":"sniper_shot"}))
        self.assertEqual(s["pending"]["a"]["shot_profile"]["length"],80)
        for _ in range(45):l.step()
        self.assertLess(l.w.settlement["hunt"]["beast_hp"],hp)
