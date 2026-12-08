"""Dev37 end-to-end engine checks; retain original dev36 fixtures."""
import json
import unittest
from godot_bridge import Lab
import spatial_combat as sc,open_survival as survival,raid_arena as raid,parallel_magic as m,cast_modes
import combat_stats, arena_grid as grid
from game import Character
from dataclasses import asdict

class SurvivalTests(unittest.TestCase):
    def make(self,mode="open_survival",role="arcanist"):
        l=Lab(lobby=True,seed=42);l.command({"action":"lab_preset","id":role})
        assert l.enter(mode)
        return l
    def test_hp_and_serialization(self):
        l=self.make();s=sc.state(l.w)
        self.assertEqual(len(s["multi_species"]),6)
        for cid in s["multi_species"]:
            c=l.w.characters[cid];self.assertGreaterEqual(c.max_hp,1000)
            self.assertEqual(Character(**asdict(c)).max_hp,c.max_hp)
        self.assertEqual(s["teams"]["beast1"],s["teams"]["beast2"])
    def test_charge_real_damage(self):
        results=[]
        for mode in ("normal","charged","overcharge"):
            l=self.make();w=l.w;s=sc.state(w);s["arena_terrain"]=[];s["terrain_features"]=[];s["terrain_objects"]={}
            s["positions"]["a"]=[1200,1000];s["positions"]["beast1"]=[1201,1000];s["facing"]["a"]=[1,0]
            c=w.characters["a"];b=w.characters["beast1"];hp=b.hp;mana=c.mana
            spec=cast_modes.options(w,s,"a","ember",mode,1)
            self.assertIsNotNone(spec)
            self.assertTrue(cast_modes.submit(w,s,"a","ember",mode,1))
            self.assertEqual(mana-c.mana,spec["mana"])
            for _ in range(spec["ticks"]-1):sc.tick(w,"a")
            self.assertEqual(b.hp,hp)
            sc.tick(w,"a");self.assertLess(b.hp,hp)
            results.append({"mode":mode,"ticks":spec["ticks"],"mana":spec["mana"],"damage":hp-b.hp})
        self.assertLess(results[0]["damage"],results[1]["damage"]);self.assertLess(results[1]["damage"],results[2]["damage"])
        print("CHARGE_RESULT "+json.dumps(results),flush=True)
    def test_retreat_not_reset(self):
        l=self.make("open_survival_ai","scout");w=l.w;s=sc.state(w);r=s["survival"]
        hp={cid:w.characters[cid].hp for cid in s["multi_species"]}
        for _ in range(600):
            l.step()
            if r["escaped"] and grid.distance(s["positions"]["a"],r["home"])<=1:break
        print("RETREAT_RESULT "+json.dumps(dict(survival.view(s),hp=w.characters["a"].hp,tick=s["tick"],position=s["positions"].get("a"))),flush=True)
        self.assertTrue(r["retreat"]);self.assertTrue(r["escaped"]);self.assertGreater(w.characters["a"].hp,0)
        self.assertGreater(r["travel"],0)
        self.assertEqual(set(hp),set(s["multi_species"]))
        t=s["tick"];l.step();self.assertEqual(s["tick"],t+1)
    def test_manual_travel(self):
        l=self.make();s=sc.state(l.w);p=s["positions"]["a"][:]
        self.assertTrue(l.command({"action":"move_intent","direction":[-1,0]}))
        for _ in range(4):l.step()
        self.assertLess(s["positions"]["a"][0],p[0]);self.assertGreater(s["tick"],0)
    def test_finite_camp_rest(self):
        l=self.make();w=l.w;s=sc.state(w);r=s["survival"];c=w.characters["a"]
        s["positions"]["a"]=r["home"][:];c.hp=c.max_hp//2;c.hunger=30
        hp=c.hp
        self.assertTrue(l.command({"action":"camp_rest"}))
        self.assertEqual(r["rations"],2)
        for _ in range(99):l.step()
        self.assertEqual(c.hp,hp)
        l.step();self.assertGreater(c.hp,hp);self.assertEqual(r["rests"],1);self.assertEqual(c.hunger,10)
        self.assertTrue(l.command({"action":"camp_rest"}))
        s["positions"]["a"][0]-=1
        l.step();self.assertIsNone(r["rest"]);self.assertEqual(r["rations"],1)
        print("CAMP_RESULT "+json.dumps({"hp":c.hp,"hunger":c.hunger,"rations":r["rations"],"completed":r["rests"]}),flush=True)
    def test_long_ritual_real_effect(self):
        l=self.make("raid_long");w=l.w;s=sc.state(w);r=s["raid_ritual"];b=w.characters[raid.BOSS]
        self.assertEqual(b.max_hp,5000)
        def advance(n):
            for _ in range(n):sc.tick(w,None);raid.resolve_ritual(w,s)
        for i in range(6):
            for cid,slot in (("b",i),("c",i+6)):
                s["positions"][cid]=r["nodes"][slot][:];self.assertTrue(raid.channel(w,s,cid,slot))
            advance(39);self.assertEqual(len(r["completed"]),2*i)
            advance(1);self.assertEqual(len(r["completed"]),2*(i+1))
        s["positions"]["b"]=r["center"][:];s["positions"]["c"]=[1250,1017]
        self.assertTrue(raid.channel(w,s,"b",12));advance(149)
        self.assertEqual(b.hp,5000);advance(1);self.assertTrue(r["finished"]);self.assertLess(b.hp,5000)
        print("RITUAL_RESULT "+json.dumps({"ticks":s["tick"],"boss_before":5000,"boss_after":b.hp,"nodes":len(r["completed"]),"remaining_material":r["materials"]}),flush=True)
if __name__=="__main__":unittest.main()
