"""Cross-role equal-skill controller comparisons and monster model evaluation."""
import argparse,json,tempfile
from pathlib import Path
from collections import Counter
from godot_bridge import Lab
import spatial_combat as sc, pvp_duel, arena_monsters
from pvp_trials import run as duel
from experience_digest import summarize

def hunt_trial(role,monster,policy,seed,opening,limit=600,monster_variant="original"):
    l=Lab(lobby=True,seed=seed);l.tactical_policy=policy
    for action,value in (("lab_preset",role),("lab_kit",pvp_duel.BUILDS[role]),("lab_monster",monster)):
        assert l.command({"action":action,"id":value})
    assert l.enter("observe_large" if opening=="long" else "observe")
    s=sc.state(l.w);h=l.w.settlement["hunt"];c=l.w.characters["a"]
    s["monster_variant"]=monster_variant
    hp_loss=0;previous_hp=c.hp;first_damage=None
    if role in ("lancer","vanguard","archer","sniper"):l.observer="blade"
    events=Counter();cursor=len(l.w.life_events);actions=Counter();dist=0;n=0
    for _ in range(limit):
        if c.hp<=0 or h["beast_hp"]<=0:break
        l.step()
        hp_loss+=max(0,previous_hp-c.hp)
        if first_damage is None and c.hp<previous_hp:first_damage=s["tick"]
        previous_hp=c.hp
        events.update(e["type"] for e in l.w.life_events[cursor:]);cursor=len(l.w.life_events)
        actions.update(a["command"]["action"] for a in l.decision_log if a["accepted"])
        if "a" in s["positions"]:dist+=sc.distance(s["positions"]["a"],s["beast"]);n+=1
    return {"preset":role,"monster":monster,"policy":policy,"opening":opening,"seed":seed,"result":"player_win" if h["beast_hp"]<=0 else "monster_win" if c.hp<=0 else "timeout","hp":c.hp,"beast_hp":h["beast_hp"],"shots":events["arrow_release"],"hits":events["arrow_hit"],"monster_hits":events["beast_encounter"],"mean_distance":round(dist/max(n,1),2),"ticks":s["tick"],"damage_taken":round(hp_loss,2),"first_damage_tick":first_damage,"monster_variant":monster_variant,"actions":dict(actions),"magic_events":{k:v for k,v in events.items() if "magic" in k or "cast" in k}}

def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=["pvp","pve"],required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--engine",required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    rows=[];roles=list(pvp_duel.BUILDS)
    with tempfile.TemporaryDirectory() as tmp:
        if a.mode=="pve":
            for role in roles:
                for monster in arena_monsters.PROFILES:
                    for policy in ("bt","utility"):
                        r=hunt_trial(role,monster,policy,42,"long" if role in ("archer","sniper","lancer") else "near");rows.append(r)
                        print("TERRAIN_PVE "+json.dumps(r,ensure_ascii=False),flush=True)
        else:
            for i,role in enumerate(roles):
                for other in roles[i:]:
                    for opening in ("near","long"):
                        for pa,pb,swap in (("bt","utility",False),("utility","bt",True),("utility","utility",False)):
                            path=Path(tmp)/"trace.jsonl"
                            r=duel(path,role,other,pa,pb,opening,swap,seed=123 if opening=="near" else 2026,limit=600);path.unlink()
                            rows.append(r)
                            # Only summary in logs, no action histories.
                            print("TERRAIN_PVP "+json.dumps({k:v for k,v in r.items() if k not in ("actions","rejected")},ensure_ascii=False),flush=True)
    memory=summarize(rows,a.mode)
    data={"schema":2,"engine":a.engine,"mode":a.mode,"fights":len(rows),"memories":memory}
    (a.out/"memory.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    outcome=Counter(r["result"] if a.mode=="pve" else r["winner_policy"] for r in rows)
    print("TERRAIN_SUMMARY "+json.dumps({"mode":a.mode,"fights":len(rows),"outcomes":outcome,"contexts":len(memory)},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
