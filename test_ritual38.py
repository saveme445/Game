"""Dev38 controlled engine checks plus reproducible replay evidence."""
from pathlib import Path
import argparse,json,unittest
from godot_bridge import Lab
from combat_replay import Recorder
import raid_arena as raid,ritual_chorus as chorus,beast_magic as beast
import spatial_combat as sc,parallel_magic as magic,battle_terrain as bt,arena_grid as grid

def make(mode):
    l=Lab(lobby=True,seed=42);assert l.enter(mode);return l

def advance(l,n,tape=None):
    s=sc.state(l.w)
    for _ in range(n):
        sc.tick(l.w,None)
        if s.get("raid"):raid.resolve_zones(l.w,s);raid.resolve_ritual(l.w,s)
        if tape:tape.add(l.snapshot(render=True))

def anchors(l):
    s=sc.state(l.w);r=s["raid_ritual"]
    for cid,p in zip(r["participants"],r["nodes"]):s["positions"][cid]=p[:]
    return s,r

def chorus_demo(l,tape=None):
    s,r=anchors(l);w=l.w
    hp=w.characters[raid.BOSS].hp
    if tape:tape.add(l.snapshot(render=True))
    assert chorus.start_group(w,s)
    advance(l,39,tape);assert not r["completed"]
    advance(l,1,tape);assert len(r["completed"])==12 and not r["finished"]
    advance(l,149,tape);assert w.characters[raid.BOSS].hp==hp
    advance(l,1,tape);assert r["finished"] and w.characters[raid.BOSS].hp<hp
    advance(l,20,tape)
    return {"participants":12,"ticks_to_release":190,"boss_before":hp,"boss_after":w.characters[raid.BOSS].hp,"friendly_hits":s["friendly_hits"]}

def solo_demo(l,tape=None,travel=False):
    s=sc.state(l.w);r=s["raid_ritual"];w=l.w
    before=w.characters[raid.BOSS].hp
    def walk_to(q):
        if not travel:s["positions"]["b"]=q[:];return
        for _ in range(800):
            p=s["positions"]["b"]
            if p==q:return
            blocked=sc.terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!="b"}
            n=tuple(q) if grid.distance(p,q)==1 else grid.step(p,q,blocked,sc.dimensions(s))
            if tuple(p)!=n:sc.move(w,"b",n[0]-p[0],n[1]-p[1])
            advance(l,1,tape)
        raise AssertionError("real travel to ritual anchor failed")
    for i in range(12):
        # Controlled reposition, never claim autonomous traversal. Each node must actually cast.
        walk_to(r["nodes"][i])
        for _ in range(100):
            if raid.channel(w,s,"b",i):break
            advance(l,1,tape)
        else:raise AssertionError("resource/anchor requirement")
        advance(l,39,tape);assert i not in r["completed"]
        advance(l,1,tape);assert i in r["completed"]
    walk_to(r["center"])
    for _ in range(650):
        if raid.channel(w,s,"b",12):break
        advance(l,1,tape)
    else:raise AssertionError("final resource requirement")
    advance(l,149,tape);assert not r["finished"]
    advance(l,1,tape);assert r["finished"] and w.characters[raid.BOSS].hp<before
    end=s["tick"];advance(l,20,tape)
    return {"participants":1,"ticks_to_release":end,"boss_before":before,"boss_after":w.characters[raid.BOSS].hp,"nodes":len(r["completed"])}

def monster_demo(l,tape=None):
    w=l.w;s=sc.state(w);boss=raid.BOSS
    s["positions"]["a"]=[1250,1000];s["positions"][boss]=[1257,1000]
    s["positions"]["b"]=[1249,1000]
    before=w.characters["a"].hp
    assert beast.start(w,s,boss,"rift",[1250,1000])
    advance(l,19,tape);assert w.characters["a"].hp==before
    advance(l,1,tape);assert w.characters["a"].hp<before and beast.active(s,"a","slow")
    damage=before-w.characters["a"].hp
    advance(l,30,tape);assert not beast.active(s,"a","slow")
    # Place the caster inside the sealing circle and issue a real spell.
    s["positions"]["b"]=[1253,1000]
    assert magic.submit(w,s,"b","ember")
    assert beast.start(w,s,boss,"seal",[1253,1000])
    advance(l,10,tape);assert beast.active(s,"b","silence") and "b" not in magic.init(s)["casting"]
    advance(l,40,tape);assert not beast.active(s,"b","silence")
    assert beast.start(w,s,boss,"stone_shell",s["positions"][boss])
    advance(l,8,tape);assert beast.active(s,boss,"shell")
    h=w.characters[boss].hp
    sc.human_hit(w,s,"a",boss,"normal",1,direct_damage=100)
    shell_damage=h-w.characters[boss].hp
    advance(l,70,tape)
    h=w.characters[boss].hp;sc.human_hit(w,s,"a",boss,"normal",1,direct_damage=100)
    normal_damage=h-w.characters[boss].hp
    assert shell_damage<normal_damage
    advance(l,10,tape)
    return {"rift_damage":damage,"shell_damage":shell_damage,"normal_damage":normal_damage,"events":dict(beast.init(s)["events"])}

class TestRitual38(unittest.TestCase):
    def test_chorus(self):print("CHORUS",json.dumps(chorus_demo(make("raid_chorus"))))
    def test_missing_and_interruption(self):
        l=make("raid_chorus");w=l.w;s,r=anchors(l);cid=r["participants"][-1]
        s["positions"][cid][0]+=1;mana=w.characters["b"].mana
        self.assertFalse(chorus.start_group(w,s));self.assertEqual(w.characters["b"].mana,mana)
        s["positions"][cid]=r["nodes"][-1][:];self.assertTrue(chorus.start_group(w,s))
        self.assertEqual(w.characters["b"].mana,mana-12)
        advance(l,20);w.characters[cid].hp-=1;advance(l,1)
        self.assertIsNone(r["group"]);self.assertFalse(r["completed"]);self.assertFalse(r["finished"])
        self.assertLess(w.characters["b"].mana,mana)
    def test_solo(self):print("SOLO",json.dumps(solo_demo(make("raid_solo"))))
    def test_beast_effects(self):print("MONSTER",json.dumps(monster_demo(make("raid_solo"))))
    def test_visibility(self):
        l=make("open_survival");w=l.w;s=sc.state(w);s["sniper_actors"]=["a"]
        s["positions"]["a"]=[1160,1000];s["positions"]["beast1"]=[1158,1000];s["facing"]["a"]=[1,0]
        v=l.snapshot(render=True)
        self.assertNotIn("beast1",{p["id"] for p in v["people"]})
        self.assertIn([1158,1000],v["terrain_view"]["fog"])
        self.assertIn([1158,1000],[c[:2] for c in v["terrain_view"]["cells"]])
        s["facing"]["a"]=[-1,0];v=l.snapshot(render=True)
        self.assertIn("beast1",{p["id"] for p in v["people"]})
        self.assertNotIn([1158,1000],v["terrain_view"]["fog"])
    def test_autonomous_group(self):
        l=make("raid_chorus");s=sc.state(l.w)
        for _ in range(60):l.step()
        print("GROUP_AI",json.dumps({"tick":s["tick"],"events":s["raid"]["events"],"group":s["raid_ritual"]["group"],"beast":beast.init(s)["events"]}))
        self.assertGreater(s["tick"],0)

def evidence(out):
    out.mkdir(parents=True,exist_ok=True)
    version=Path("VERSION").read_text().strip();results={}
    for name,mode,fn in (("chorus","raid_chorus",chorus_demo),("solo","raid_solo",solo_demo),("beast","raid_solo",monster_demo)):
        l=make(mode)
        with Recorder(out/(name+".gz"),version,{"mode":"controlled-"+name,"not_ai_match":True}) as tape:
            if name=="solo":
                class Sampled:
                    def add(self,v):
                        if v["tick"]%2==0:tape.add(v)
                results[name]=fn(l,Sampled(),travel=True)
            else:results[name]=fn(l,tape)
    l=make("open_survival");s=sc.state(l.w);s["sniper_actors"]=["a"];s["positions"]["beast1"]=[1158,1000]
    with Recorder(out/"fog.gz",version,{"mode":"controlled-facing-fog","not_ai_match":True}) as tape:
        for i in range(80):
            if i%20==0:s["facing"]["a"]=[[1,0],[0,1],[-1,0],[0,-1]][i//20]
            advance(l,1,tape)
    (out/"results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
    print("DEV38_EVIDENCE",json.dumps(results),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();evidence(a.out)
