"""Reproducible raid candidate checks and authoritative replay tapes."""
import argparse,json
from pathlib import Path
from godot_bridge import Lab
from combat_replay import Recorder,Replay
import raid_arena as raid,spatial_combat as sc,lab_builds,combat_stats as stats,pvp_duel as duel
from game import HOME
import parallel_magic as magic

def lab(seed=42):
    l=Lab(lobby=True,seed=seed)
    assert l.enter("raid_boss")
    return l

def advance(l,n,tape=None):
    s=sc.state(l.w)
    for _ in range(n):
        sc.tick(l.w,None);raid.resolve_zones(l.w,s);raid.resolve_ritual(l.w,s)
        if tape:tape.add(l.snapshot(render=True))

def controlled(out):
    l=lab();w=l.w;s=sc.state(w);r=s["raid_ritual"]
    assert len(s["positions"])==4 and w.characters[raid.BOSS].max_hp==500
    c=w.characters["a"]
    assert lab_builds.apply(c,{k:0 for k in lab_builds.EDITABLE})
    low=stats.summary(c);slow=stats.movement_ticks(c)
    assert lab_builds.apply(c,{k:100 for k in lab_builds.EDITABLE})
    high=stats.summary(c);fast=stats.movement_ticks(c)
    assert low["max_hp"]==25 and high["max_hp"]==325 and slow==6 and fast==1
    assert high["attack"]>low["attack"] and high["defense"]>low["defense"]
    lab_builds.apply(c,lab_builds.PRESETS["vanguard"])
    # Controlled positions isolate cast cost and effect from AI movement. Not an autonomous win.
    before=w.characters[raid.BOSS].hp
    version=Path("VERSION").read_text().strip()
    with Recorder(out/"ritual.gz",version,{"mode":"controlled-real-ritual","not_ai_match":True}) as tape:
        for i in range(6):
            for cid,slot in (("b",i),("c",i+6)):
                s["positions"][cid]=r["nodes"][slot][:]
                assert raid.channel(w,s,cid,slot)
            advance(l,6,tape)
        assert len(r["completed"])==12
        s["positions"]["b"]=r["center"][:];s["positions"]["c"]=[1250,1017]
        assert raid.channel(w,s,"b",12)
        advance(l,35,tape)
    assert r["finished"] and w.characters[raid.BOSS].hp<before
    assert s["raid"]["events"]["ritual_release"]==1
    assert s["friendly_hits"]>0
    assert Replay(out/"ritual.gz").header["meta"]["not_ai_match"]
    summary={"low":low,"high":high,"movement_ticks":[slow,fast],"boss_before":before,"boss_after":w.characters[raid.BOSS].hp,"friendly_hits":s["friendly_hits"],"nodes":len(r["completed"])}
    # Separate controlled boss area test: a summon ally in an area also takes damage.
    l=lab();w=l.w;s=sc.state(w)
    assert raid.boss_action(l,{"action":"raid_summon"})
    assert set(raid.RESERVES)<=set(s["positions"])
    advance(l,10)
    p=s["positions"][raid.BOSS]
    s["positions"]["beast2"]=[p[0]+1,p[1]];s["positions"]["beast3"]=[p[0]-1,p[1]]
    hp=w.characters["beast2"].hp
    assert raid.boss_action(l,{"action":"raid_nova","tile":p})
    advance(l,6)
    assert w.characters["beast2"].hp<hp
    summary["monster_friendly_damage"]=hp-w.characters["beast2"].hp
    (out/"controlled.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print("RAID_CONTROL",json.dumps(summary,ensure_ascii=False),flush=True)

def autonomous(out,limit):
    version=Path("VERSION").read_text().strip()
    rows=[]
    for role in ("party",*lab_builds.PRESETS):
        for seed in (42,71,103):
            l=lab(seed);w=l.w;s=sc.state(w)
            if role!="party":
                for cid in ("b","c"):
                    w.characters[cid].location=HOME;s["positions"].pop(cid)
                c=w.characters["a"];lab_builds.apply(c,lab_builds.PRESETS[role]);lab_builds.kit(w,s,"a",duel.BUILDS[role])
                l.duel["builds"]["a"]=role;l.kit=duel.BUILDS[role];l.combat_role=role
                if role=="sniper":s["sniper_actors"]=["a"];c.skills["elevation_sense"]=60
                if role=="scout":s["scout_actors"]=["a"];c.skills.update(tracking=75,stealth=60)
                if role in ("archer","sniper"):magic.init(s)["known"]["a"]=[]
                w.sync()
            party=raid.HEROES if role=="party" else ("a",)
            def run(tape=None):
                for _ in range(limit):
                    l.step()
                    if tape:tape.add(l.snapshot(render=True))
                    if w.characters[raid.BOSS].hp<=0 or not any(w.characters[cid].hp>0 for cid in party):break
            if role=="party" and seed==42:
                with Recorder(out/"party.gz",version,{"mode":"autonomous-3v1","seed":seed}) as tape:run(tape)
            else:run()
            outcome="win" if w.characters[raid.BOSS].hp<=0 else "loss" if not any(w.characters[cid].hp>0 for cid in party) else "timeout"
            row={"role":role,"seed":seed,"outcome":outcome,"tick":s["tick"],"boss_hp":w.characters[raid.BOSS].hp,
                 "party_hp":{cid:w.characters[cid].hp for cid in party},"events":dict(s["raid"]["events"]),"nodes":len(s["raid_ritual"]["completed"]),"friendly_hits":s["friendly_hits"]}
            rows.append(row);print("RAID_AUTO",json.dumps(row,ensure_ascii=False),flush=True)
    (out/"autonomous.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--mode",choices=("controlled","autonomous"),required=True);p.add_argument("--limit",type=int,default=1200);a=p.parse_args();a.out.mkdir(parents=True)
    if a.mode=="controlled":controlled(a.out)
    else:autonomous(a.out,a.limit)
