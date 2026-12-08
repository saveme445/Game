"""Controlled checks and complete autonomous endurance trials. 10 ticks/sec."""
import argparse,json,unittest
from pathlib import Path
from godot_bridge import Lab
from combat_replay import Recorder
import endurance_raid as en, eclipse_raid as e, spatial_combat as sc
def make():
    l=Lab(lobby=True,seed=42);assert l.enter("raid_endurance");return l
class EnduranceTests(unittest.TestCase):
    def test_full_map_and_no_ward(self):
        l=make();w=l.w;s=sc.state(w);d=s["twenty"]
        self.assertEqual(sc.dimensions(s),(96,64));self.assertEqual(len(d["party"]),20)
        self.assertFalse(d.get("prepared"));self.assertEqual(d["wards"],{})
        self.assertEqual(len(l.snapshot(render=True)["people"]),21)
        self.assertEqual(len(l.snapshot(render=True)["endurance"]["shields"]),6)
    def test_pause_resume(self):
        l=make();w=l.w;s=sc.state(w);r=s["raid_ritual"];d=s["twenty"]
        for cid,p in zip(r["participants"],r["nodes"]):s["positions"][cid]=p[:]
        for i in range(150):s["tick"]+=1;en.ritual(w,s)
        work=r["work"];mana=w.characters["b"].mana
        self.assertGreater(work,0);self.assertEqual(r["node_work"][0],100)
        s["positions"]["b"][0]+=1
        for i in range(30):s["tick"]+=1;en.ritual(w,s)
        self.assertEqual(r["work"],work);self.assertTrue(r["paused"]);self.assertEqual(r["node_work"][0],100)
        s["positions"]["b"]=r["nodes"][0][:]
        s["tick"]+=1;en.ritual(w,s)
        self.assertGreater(r["work"],work);self.assertEqual(w.characters["b"].mana,mana)
        self.assertGreater(d["events"]["ritual_resumes"],0)
    def test_physical_intercept(self):
        l=make();w=l.w;s=sc.state(w);d=s["twenty"];b=e.BOSS
        s["positions"][b]=[48,32];s["positions"]["a"]=[48,25];s["positions"]["b"]=[48,24]
        self.assertTrue(en.brace(w,s,"a",[48,32]));hp=w.characters["a"].hp;mh=w.characters["b"].hp;st=w.characters["a"].stamina
        self.assertFalse(en.hit(w,s,b,"b",100,[48,32]));self.assertEqual(w.characters["b"].hp,mh)
        self.assertLess(w.characters["a"].hp,hp);self.assertLess(w.characters["a"].stamina,st);self.assertLess(d["shield"]["a"]["durability"],1800)
        s["positions"]["b"]=[48,23]
        self.assertTrue(en.hit(w,s,b,"b",100,[48,32]));self.assertLess(w.characters["b"].hp,mh)
    def test_global_limit(self):
        l=make();w=l.w;s=sc.state(w);d=s["twenty"];p=s["positions"][e.BOSS]
        footprint=en.cells(w,s,"cataclysm",p,p)
        self.assertIn((48,32),footprint);self.assertNotIn((12,12),footprint)
        for i in range(3):
            self.assertTrue(en.cast(w,s,"cataclysm",p));d["zones"]=[];s["tick"]+=1800;w.characters[e.BOSS].mana=230;w.characters[e.BOSS].stamina=200
        self.assertFalse(en.cast(w,s,"cataclysm",p))
    def test_ai_progress(self):
        l=make();s=sc.state(l.w)
        for _ in range(250):l.step()
        self.assertEqual(s["tick"],250);self.assertGreater(sum(s["twenty"]["events"].values()),0)
        print("ENDURANCE_SHORT",json.dumps(summary(l)),flush=True)
def summary(l):
    w=l.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
    return {"tick":s["tick"],"seconds":s["tick"]/10,"outcome":d["outcome"],"boss_hp":w.characters[e.BOSS].hp,"alive":sum(w.characters[x].hp>0 for x in d["party"]),"escaped":len(d["escaped"]),"phase":d["phase"],"work":r["work"],"nodes":len(r["completed"]),"pulses":d["pulse_damage"],"global_casts":d["global_casts"],"summons":d["summons"],"events":dict(d["events"]),"friendly_hits":s["friendly_hits"],"shields":sum(x["durability"] for x in d["shield"].values()),"supplies":sum(d["supplies"].values()),"casters":[[x,w.characters[x].hp,w.characters[x].mana,s["positions"].get(x)] for x in r["participants"]]}
def run(out,limit):
    out.mkdir(parents=True,exist_ok=True);l=make();s=sc.state(l.w);d=s["twenty"]
    # 2-second engine samples, real elapsed seconds printed in every frame.
    with Recorder(out/"endurance.gz",Path("VERSION").read_text().strip(),{"mode":"autonomous-endurance","seed":42,"sample_interval_ticks":20,"video_speed":10}) as tape:
        tape.add(l.snapshot(render=True))
        for i in range(limit):
            l.step()
            if s["tick"]%20==0 or d["outcome"]!="ongoing":tape.add(l.snapshot(render=True))
            if s["tick"]%1000==0:print("ENDURANCE_PROGRESS",json.dumps(summary(l)),flush=True)
            if d["outcome"]!="ongoing":break
    result=summary(l)
    if result["outcome"]=="ongoing":result["outcome"]="timeout"
    result["in_target_window"]=result["outcome"]=="win" and 600<=result["seconds"]<=1800
    (out/"results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("ENDURANCE_RESULT",json.dumps(result),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--limit",type=int,default=18000);a=p.parse_args();run(a.out,a.limit)
