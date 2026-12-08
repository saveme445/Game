import unittest
from godot_bridge import Lab
import pvp_duel,spatial_combat as sc,duel_field as df,shadow_ultimate as su,special_commitment as sp,battle_terrain as bt
class ShadowTests(unittest.TestCase):
    def fixture(self):
        l=Lab(lobby=True);l.enter("rival");pvp_duel.configure(l,"sniper","vanguard","utility","utility","long")
        s=sc.state(l.w);s["terrain_features"]=[];s["terrain_objects"]={};s["arena_terrain"]=[];s["positions"]={"a":[100,100],"b":[180,100]};s["facing"]={"a":[1,0],"b":[1,0]};return l,s
    def test_cone_and_range(self):
        l,s=self.fixture();w=l.w
        self.assertTrue(bt.actor_visible(w,s,"a",[300,100]))
        self.assertFalse(bt.actor_visible(w,s,"a",[100,130]))
        self.assertFalse(bt.actor_visible(w,s,"a",[99,100]))
        self.assertEqual(bt.sight_range(w,s,"a"),450)
    def test_five_breaks_and_charge(self):
        l,s=self.fixture();w=l.w
        for i in range(5):
            s["tick"]=i*170;w.characters["a"].stamina=100
            self.assertTrue(df.conceal(w,s,"a"))
            sc.human_hit(w,s,"b","a","normal",1,direct_damage=1)
            self.assertFalse(su.active(s,"a"))
            self.assertFalse(su.break_on_hit(w,s,"a","b",1))
        self.assertEqual(sp.status(w,s,"a")["count"],5)
        self.assertFalse(sp.eligible(w,s,"a"))
        for i in range(299):su.tick(w,s)
        self.assertEqual(su.charge(s,"a"),299)
        s["positions"]["b"]=[150,100];su.tick(w,s);self.assertEqual(su.charge(s,"a"),0)
        s["positions"]["b"]=[180,100]
        for i in range(300):su.tick(w,s)
        s["tick"]+=30;self.assertTrue(sp.begin(w,s,"a","sequence"))
        a=s["special_attempt"]["a"];start=s["tick"]
        for i,key in enumerate(a["pattern"]):
            s["tick"]=start+6*(i+1);self.assertTrue(sp.press(w,s,"a",key))
        self.assertTrue(s["pending"]["a"]["laser"])
        s["terrain_objects"]["130,100"]={"tile":[130,100],"hp":120,"height":6,"kind":"rock"};s["arena_terrain"]=[[130,100]]
        s["tick"]=s["pending"]["a"]["due"]-1
        sc.tick(w,None)
        self.assertEqual(w.characters["b"].max_hp,289)
        self.assertEqual(w.characters["b"].hp,289-round(289*.60))
        self.assertNotIn("130,100",s["terrain_objects"])
        self.assertEqual(s["terrain_debris"]["130,100"],"scorched")
        self.assertTrue(su.marked(s,"b","a"))
        self.assertFalse(su.marked(s,"a","b"))
    def test_low_hp_not_bypass(self):
        l,s=self.fixture();l.w.characters["a"].hp=1;self.assertFalse(sp.eligible(l.w,s,"a"))

    def test_wall_and_intermediate_snare(self):
        l,s=self.fixture();w=l.w
        self.assertTrue(df.conceal(w,s,"a"));s["tick"]=7
        s["arena_terrain"]=[[102,100]]
        self.assertTrue(sc.move(w,"a",1,0));self.assertEqual(s["positions"]["a"],[101,100])
        s["arena_terrain"]=[];s["tick"]+=5
        s["traps"]=[{"actor":"b","tile":[102,100],"arm":0,"until":999}]
        self.assertTrue(sc.move(w,"a",1,0));self.assertEqual(s["positions"]["a"],[102,100])
        self.assertGreater(s["move_ready"]["a"],s["tick"]+1)
        self.assertTrue(su.active(s,"a"))
    def test_pursuit_only_toward(self):
        l,s=self.fixture();w=l.w;s["laser_pursuit"]={"b":{"source":"a","until":100}}
        s["tick"]=10;s["move_ready"]["b"]=0
        self.assertIn("a",[r["id"] for r in pvp_duel.view(l,"b")["people"]])
        # High-speed pursuit subject to terrain and burden; fixture uses light gear.
        w.characters["b"].attributes["SPD"]=100
        self.assertTrue(sc.move(w,"b",-1,0))
        self.assertEqual(s["positions"]["b"],[178,100])
        s["tick"]=20
        self.assertTrue(sc.move(w,"b",1,0));self.assertEqual(s["positions"]["b"],[179,100])
