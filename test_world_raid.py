"""World-raid integration and comparative actual AI trials."""
import unittest,json,argparse
from collections import Counter
from pathlib import Path
from godot_bridge import Lab
from combat_replay import Recorder
import spatial_combat as sc, endurance_raid as en, world_raid as wr, damage_falloff as f, eclipse_raid as e
from test_endurance_raid import summary
def make(roster="mixed",seed=42):
    l=Lab(lobby=True,seed=seed);assert l.enter("raid_world_"+roster);return l
class WorldRaidTests(unittest.TestCase):
    def test_quadratic(self):
        for x,y in [(0,1),(.25,.940625),(.5,.7625),(.75,.465625),(1,.05),(1.01,0)]:
            self.assertAlmostEqual(f.factor(x*100,100),y)
        self.assertEqual(f.damage(200,100,100),10)
        self.assertEqual(f.damage(200,101,100),0)
        with self.assertRaises(ValueError):f.factor(1,0)
    def test_world_and_boundary(self):
        l=make();w=l.w;s=sc.state(w);d=s["twenty"]
        self.assertEqual(sc.dimensions(s),(2500,2000))
        self.assertEqual(s["raid_ritual"]["center"],[1250,1000])
        self.assertEqual(len(l.snapshot(render=True)["people"]),21)
        self.assertEqual(l.snapshot(render=True)["endurance"]["field"],[1202,968,96,64])
        s["positions"]["b"]=[1297,1000]
        self.assertTrue(en.go(w,s,"b",[1298,1000]))
        self.assertEqual(s["positions"]["b"],[1298,1000])
        z={"kind":"cataclysm","origin":[1250,1000],"damage":200}
        self.assertTrue(wr.full_zone(w,s,z,[1330,1000]))
        self.assertFalse(wr.full_zone(w,s,z,[1331,1000]))
        self.assertEqual(wr.damage(z,[1330,1000]),10)
    def test_rosters(self):
        for key,roles in wr.ROSTERS.items():
            l=make(key);s=sc.state(l.w);d=s["twenty"]
            self.assertEqual(len(d["party"]),20)
            self.assertEqual(tuple(d["roles"][x] for x in wr.SUPPORT),roles)
            self.assertEqual(len(d["shield"]),roles.count("vanguard"))
            self.assertEqual(len(d["roles"]),20)
            self.assertFalse(d.get("prepared"))
            for _ in range(120):l.step()
            self.assertEqual(s["tick"],120)
    def test_actual_hit_falloff(self):
        l=make("shield");w=l.w;s=sc.state(w);d=s["twenty"];boss=e.BOSS
        s["positions"][boss]=[1250,1000];s["positions"]["b"]=[1250,1000-1];s["positions"]["c"]=[1330,1000]
        self.assertTrue(en.cast(w,s,"cataclysm",[1250,1000]))
        z=d["zones"][0];s["tick"]=z["due"];a=w.characters["b"].hp;b=w.characters["c"].hp
        en.resolve(l)
        self.assertGreater(a-w.characters["b"].hp,b-w.characters["c"].hp)
        self.assertGreater(b-w.characters["c"].hp,0)
def run(out,limit):
    out.mkdir(parents=True,exist_ok=True);rows=[]
    for roster in wr.ROSTERS:
        l=make(roster);w=l.w;s=sc.state(w);d=s["twenty"]
        # Each recording contains actual engine states, not a scripted result.
        with Recorder(out/(roster+".gz"),Path("VERSION").read_text().strip(),{"mode":"world-raid","roster":roster,"seed":42,"sample_interval_ticks":40,"video_speed":20}) as tape:
            tape.add(l.snapshot(render=True))
            for _ in range(limit):
                l.step()
                if s["tick"]%40==0 or d["outcome"]!="ongoing":tape.add(l.snapshot(render=True))
                if s["tick"]%3000==0:print("WORLD_PROGRESS",roster,json.dumps(summary(l)),flush=True)
                if d["outcome"]!="ongoing":break
        r=summary(l)
        if r["outcome"]=="ongoing":r["outcome"]="timeout"
        r.update(roster=roster,roles=dict(Counter(d["roles"].values())),in_target_window=r["outcome"]=="win" and 600<=r["seconds"]<=1800)
        rows.append(r);print("WORLD_RESULT",json.dumps(r),flush=True)
    (out/"results.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--limit",type=int,default=18000);a=p.parse_args();run(a.out,a.limit)
