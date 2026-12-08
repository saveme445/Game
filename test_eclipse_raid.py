"""Controlled mechanical checks and autonomous 20 vs 1 trials."""
import unittest,json,argparse
from pathlib import Path
from godot_bridge import Lab
from combat_replay import Recorder
import eclipse_raid as e, raid_arena as raid, ritual_chorus as chorus
import spatial_combat as sc, arena_grid as grid, beast_magic as bm

def make(seed=42):
    l=Lab(lobby=True,seed=seed);assert l.enter("raid_twenty");return l
def advance(l,n):
    s=sc.state(l.w)
    for _ in range(n):sc.tick(l.w,None);e.resolve(l);raid.resolve_ritual(l.w,s)
def control():
    l=make();w=l.w;s=sc.state(w);d=s["twenty"];b=w.characters[e.BOSS]
    assert len(d["party"])==20 and len(s["positions"])==21 and b.max_hp==20000
    assert e.phase(w,s)==1
    b.hp=15000;assert e.phase(w,s)==2
    b.hp=9000;assert e.phase(w,s)==3
    b.hp=4000;assert e.phase(w,s)==4
    b.hp=20000
    p=s["positions"][e.BOSS];ring=e.geometry(s,"ring",p,p)
    assert tuple(p) not in ring and (p[0]+7,p[1]) in ring
    # Fixed damage input with and without carapace; no invulnerability.
    d["phase"]=1;before=b.hp;sc.human_hit(w,s,"a",e.BOSS,"normal",1,direct_damage=100)
    armored=before-b.hp
    d["exposure_until"]=s["tick"]+120;before=b.hp;sc.human_hit(w,s,"a",e.BOSS,"normal",1,direct_damage=100)
    exposed=before-b.hp
    assert 0<armored<exposed
    # Start finite summon with real resource payment and delayed release.
    advance(l,5);assert e.start(w,s,"summon",p);advance(l,14);assert d["summons"]==0
    advance(l,1);assert d["summons"]==1 and len(s["positions"])==24
    # Controlled impact geometry: boss hits a human and its own summon.
    l=make();w=l.w;s=sc.state(w);d=s["twenty"];b=w.characters[e.BOSS]
    p=s["positions"][e.BOSS]
    s["positions"]["a"]=[p[0]-7,p[1]];s["positions"]["guard2"]=[p[0]-1,p[1]]
    a=w.characters["a"];g=w.characters["guard2"];ah=a.hp;gh=g.hp
    assert e.start(w,s,"ring",p);advance(l,17);assert a.hp==ah
    advance(l,1);assert a.hp<ah and g.hp==gh and bm.active(s,"a","slow")
    ring_damage=ah-a.hp
    # Complete synchronized paid ritual and open break window.
    l=make();w=l.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"];b=w.characters[e.BOSS]
    for cid,p in zip(r["participants"],r["nodes"]):s["positions"][cid]=p[:]
    # Place defending units outside release footprint to isolate boss damage.
    for i,cid in enumerate(x for x in d["party"] if x not in r["participants"]):s["positions"][cid]=[1225,990+i]
    assert chorus.start_group(w,s);advance(l,189);assert b.hp==20000
    advance(l,1);assert b.hp<20000;advance(l,1);assert d["exposure_until"]>s["tick"]
    result={"party":20,"boss_max":20000,"armored_hit":armored,"exposed_hit":exposed,"ring_damage":ring_damage,"ritual_damage":20000-b.hp,"summons_per_wave":3,"ritual_ticks":190}
    print("ECLIPSE_CONTROL",json.dumps(result),flush=True);return result

class EclipseTests(unittest.TestCase):
    def test_control(self):control()
    def test_ai_steps(self):
        l=make();s=sc.state(l.w)
        for _ in range(30):l.step()
        self.assertEqual(s["tick"],30)
        self.assertGreater(sum(s["twenty"]["events"].values()),0)

def run(out,limit):
    out.mkdir(parents=True,exist_ok=True)
    result=control();rows=[]
    for seed in (42,71,103):
        l=make(seed);w=l.w;s=sc.state(w);d=s["twenty"]
        def fight(tape=None):
            for _ in range(limit):
                l.step()
                if tape and s["tick"]%2==0:tape.add(l.snapshot(render=True))
                if d["outcome"]!="ongoing":break
        if seed==42:
            with Recorder(out/"eclipse.gz",Path("VERSION").read_text().strip(),{"mode":"autonomous-20-v-1","seed":seed,"sample_hz":5}) as tape:fight(tape)
        else:fight()
        row={"seed":seed,"tick":s["tick"],"outcome":d["outcome"] if d["outcome"]!="ongoing" else "timeout","boss_hp":w.characters[e.BOSS].hp,"phase":d["phase"],"alive":sum(w.characters[c].hp>0 for c in d["party"]),"escaped":len(d["escaped"]),"retreat":d["retreat"],"summons":d["summons"],"events":dict(d["events"]),"ritual":dict(s["raid"]["events"]),"friendly_hits":s["friendly_hits"]}
        rows.append(row);print("ECLIPSE_AUTO",json.dumps(row),flush=True)
    (out/"results.json").write_text(json.dumps({"control":result,"autonomous":rows},ensure_ascii=False,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--limit",type=int,default=600);a=p.parse_args();run(a.out,a.limit)
