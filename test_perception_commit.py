import unittest
from godot_bridge import Lab
import pvp_duel,spatial_combat as sc,duel_field,battle_terrain as bt
class PerceptionTests(unittest.TestCase):
    def test_never_seen_is_not_memory(self):
        l=Lab(lobby=True);l.enter("rival");pvp_duel.configure(l,"vanguard","sniper","utility","utility","long")
        s=sc.state(l.w);s["terrain_features"]=[];s["terrain_objects"]={};s["arena_terrain"]=[]
        v=pvp_duel.view(l,"a")
        self.assertNotIn("b",[p["id"] for p in v["people"]]);self.assertNotIn("b",v["last_seen"])
        self.assertIn("a",[p["id"] for p in pvp_duel.view(l,"b")["people"]])
        s["positions"]["b"]=[210,125];pvp_duel.view(l,"a")
        s["positions"]["b"]=[305,125];v=pvp_duel.view(l,"a")
        self.assertEqual(v["last_seen"]["b"],[210,125])
    def test_active_conceal_and_move(self):
        l=Lab(lobby=True);l.enter("rival");pvp_duel.configure(l,"sniper","vanguard","utility","utility","long")
        s=sc.state(l.w);s["terrain_features"]=[];s["terrain_objects"]={};s["arena_terrain"]=[];s["positions"]["b"]=[215,125]
        self.assertTrue(duel_field.conceal(l.w,s,"a"))
        self.assertTrue(duel_field.hidden(l.w,s,"a","b"))
        s["tick"]=7;self.assertTrue(sc.move(l.w,"a",0,1,True))
        self.assertTrue(duel_field.hidden(l.w,s,"a","b"))
        self.assertGreaterEqual(s["positions"]["a"][1],127)
