import unittest
from godot_bridge import Lab
import pvp_duel,spatial_combat as sc,duel_field,ranged_combat as r
class FieldTests(unittest.TestCase):
    def lab(self):
        lab=Lab(lobby=True);lab.enter("rival");pvp_duel.configure(lab,"sniper","vanguard","utility","baseline","long")
        return lab,sc.state(lab.w)
    def test_range_and_melee(self):
        lab,s=self.lab();w=lab.w
        self.assertEqual(sc.dimensions(s),(500,250))
        self.assertEqual(r.reach(s,"bow_shot"),60)
        self.assertEqual(r.reach(s,"sniper_shot"),140)
        self.assertFalse(sc.submit(w,"a","hunt_strike"))
        self.assertTrue(sc.submit(w,"a","sniper_shot"))
        self.assertEqual(s["pending"]["a"]["reach"],140)
    def test_hidden_and_revealed(self):
        lab,s=self.lab();w=lab.w;p=s["positions"]["a"]
        s["terrain_features"]=[];s["terrain_objects"]={};s["arena_terrain"]=[]
        s["positions"]["b"]=[p[0]+30,p[1]]
        s["arena_terrain"].append([p[0],p[1]+1])
        self.assertTrue(duel_field.hidden(w,s,"a","b"))
        self.assertNotIn("a",[r["id"] for r in pvp_duel.view(lab,"b")["people"]])
        s["revealed_until"]={"a":30}
        self.assertIn("a",[r["id"] for r in pvp_duel.view(lab,"b")["people"]])
    def test_snare(self):
        lab,s=self.lab();w=lab.w
        self.assertTrue(duel_field.place(w,s,"a"))
        self.assertEqual(s["trap_charges"]["a"],1)
        s["positions"]["b"]=s["positions"]["a"][:];s["positions"]["a"]=[190,125]
        s["tick"]=8;duel_field.tick(w,s)
        self.assertEqual(s["move_ready"]["b"],20)
        self.assertEqual(s["traps"],[])
    def test_large_death_drop(self):
        lab,s=self.lab();w=lab.w
        pos=s["positions"]["b"][:]
        sc.human_hit(w,s,"a","b","normal",1,direct_damage=10000)
        self.assertTrue(any(o.get("tile")==pos and o["state"]=="dropped" for o in w.objects.values()))
        w.sync()
