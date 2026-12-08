"""Paired fixed-engine experiments; preserve only aggregate experience and selected real tapes."""
import argparse,json
from pathlib import Path
from collections import Counter
from godot_bridge import Lab
import spatial_combat as sc,pvp_duel,arena_monsters
from combat_replay import Recorder
def fight(mode,role,other,policy,seed,opening,keep=False,limit=350):
    l=Lab(lobby=True,seed=seed);l.tactical_policy=policy
    if mode=="pvp":
        l.enter("rival");pvp_duel.configure(l,role,other,policy,"utility",opening,seed%2==0)
    else:
        for action,value in (("lab_preset",role),("lab_kit",pvp_duel.BUILDS[role]),("lab_monster",other)):assert l.command({"action":action,"id":value})
        assert l.enter("observe_large" if opening=="long" else "observe")
        if role in ("vanguard","lancer","archer","sniper"):l.observer="blade"
    s=sc.state(l.w);w=l.w;events=Counter();seen=set();tape=[];actions=Counter();rejected=Counter()
    for _ in range(limit):
        l.step()
        for e in s.get("visual_events",[]):
            serial=e.get("serial")
            if serial is not None and serial not in seen:
                seen.add(serial);events[e["kind"]]+=1
                if e["kind"].startswith("commit_") and e.get("mode"):events[e["kind"]+":"+e["mode"]]+=1
        if mode=="pve":
            for row in l.decision_log:
                (actions if row["accepted"] else rejected)[row["command"]["action"]]+=1
        if keep:tape.append(__import__("combat_replay").project(l.snapshot(render=True)))
        enemy=w.characters["b"].hp if mode=="pvp" else w.settlement["hunt"]["beast_hp"]
        if w.characters["a"].hp<=0 or enemy<=0:break
    if mode=="pvp":actions=Counter(l.duel["actions"]["a"]);rejected=Counter(l.duel["rejected"]["a"])
    hp=w.characters["a"].hp;cap=w.characters["b"].max_hp if mode=="pvp" else arena_monsters.PROFILES[other]["hp"]
    result="win" if enemy<=0 and hp>0 else "loss" if hp<=0 else "timeout"
    return dict(role=role,opponent=other,opening=opening,policy=policy,result=result,hp=hp,enemy_hp=enemy,score=(1 if result=="win" else 0 if result=="loss" else .25)+.25*(hp/w.characters["a"].max_hp-enemy/cap),events=dict(events),actions=dict(actions),rejected=dict(rejected)),tape
def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=["pve","pvp"],required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--candidate",default="tuned:advanced");a=p.parse_args();a.out.mkdir(parents=True)
    roles=list(pvp_duel.BUILDS);others=list(arena_monsters.PROFILES) if a.mode=="pve" else roles
    summary=Counter();counts=Counter();contexts=[];best=None
    for i,role in enumerate(roles):
        for j in (1,2,3):
            other=others[(i+j)%len(others)]
            opening="long" if role in ("archer","sniper") or (a.mode=="pvp" and other in ("archer","sniper")) else "near"
            seed=100+j
            old,_=fight(a.mode,role,other,"utility",seed,opening)
            new,tape=fight(a.mode,role,other,a.candidate,seed,opening,True)
            delta=new["score"]-old["score"];summary["better" if delta>1e-6 else "worse" if delta< -1e-6 else "same"]+=1
            summary["old_wins"]+=old["result"]=="win";summary["new_wins"]+=new["result"]=="win"
            counts.update(new["events"]);contexts.append({"old":old,"new":new,"delta":round(delta,4)})
            quality=sum(new["events"].get(k,0)*n for k,n in {"commit_hit":15,"perfect_guard":8,"backstab":8,"armor_break":7,"silent_cast":4,"area_cast":10,"commit_beat":1,"defeat":3}.items())
            # Only select natural fights; do not alter positions, health or timing for marketing.
            if best is None or quality>best[0]:best=(quality,new,tape)
            print("SHOW_PAIR "+json.dumps({"role":role,"other":other,"delta":round(delta,4),"events":new["events"]}),flush=True)
    data={"schema":1,"mode":a.mode,"pairs":len(contexts),"results":dict(summary),"events":dict(counts),"contexts":contexts,"promoted":False}
    (a.out/"experience.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    quality,row,tape=best
    with Recorder(a.out/(a.mode+".gz"),Path("VERSION").read_text().strip(),{"mode":a.mode,"selection":row,"score":quality}) as r:
        for v in tape:r.add(v)
    print("SHOW_SUMMARY "+json.dumps({"mode":a.mode,"pairs":len(contexts),"results":dict(summary),"events":dict(counts),"selected":row,"quality":quality}),flush=True)
if __name__=="__main__":main()
