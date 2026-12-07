"""Deterministic offline matchup evaluation. Each tick is logged; no stat mutation mid-fight."""
import argparse,json,time
from pathlib import Path
from collections import Counter
from godot_bridge import Lab
import spatial_combat as sc,parallel_magic as m,hunt
def run(out,preset,kit,talent,monster,limit=1200,opening="standard",style="mixed",seed=42,policy="utility"):
    lab=Lab(lobby=True,seed=seed);lab.tactical_policy=policy
    for key,value in (("lab_preset",preset),("lab_kit",kit),("lab_talent",talent),("lab_monster",monster)):
        assert lab.command({"action":key,"id":value})
    assert lab.enter("observe")
    s=sc.state(lab.w);h=hunt.state(lab.w);c=lab.w.characters["a"]
    # Declared pre-fight scenario variant only. Never mutate a live fight.
    if opening=="offset":s["positions"]["a"]=[8,11];s["beast"]=[13,9]
    lab.observer=style
    cursor=len(lab.w.life_events);counts=Counter();patterns=Counter();start=time.perf_counter();prior_hp=c.hp;prior_beast=h["beast_hp"]
    releases=Counter();rejections=Counter();decision_ns=[]
    with out.open("x",encoding="utf-8") as log:
        for i in range(limit):
            if c.hp<=0 or h["beast_hp"]<=0:break
            before=time.perf_counter_ns();lab.step();decision_ns.append(time.perf_counter_ns()-before);v=lab.snapshot()
            for e in v["visual_events"]:
                if e.get("tick")==v["tick"] and e.get("kind")=="magic":releases[str(e.get("spell"))+":"+str(e.get("ok"))]+=1
            events=lab.w.life_events[cursor:];cursor=len(lab.w.life_events)
            for a in lab.decision_log:
                if a["accepted"]:counts[a["command"]["action"]+":"+str(a["command"].get("spell",""))]+=1
                else:rejections[a["command"]["action"]+":"+str(a["command"].get("spell",""))]+=1
            if v["swing"] and v["swing"]["due"]-v["tick"] in (5,6,7,9,10,11):
                if v["swing"]["due"]!=getattr(lab,"last_swing_due",None):
                    patterns[v["swing"]["kind"]]+=1;lab.last_swing_due=v["swing"]["due"]
            log.write(json.dumps({"tick":v["tick"],"people":v["people"],"beast":v["beast"],"beast_facing":v["beast_facing"],"beast_hp":v["beast_hp"],"beast_armor":v["beast_armor"],"beast_open":v["beast_open"],"swing":v["swing"],"hp":v["hp"],"stamina":v["stamina"],"mana":v["mana"],"cast":v["cast"],"physical_queue":v["queue"],"magic_queue":v["magic_queue"],"operation":v["move_intent"],"intent":lab.observer_plan,"commands":lab.decision_log,"candidate_scores":lab.tactical_audit,"context":lab.tactical_context,"release_events":[e for e in v["visual_events"] if e.get("tick")==v["tick"] and e.get("kind") in ("magic","interrupt")],"events":events,"effects":v["effects"],"previews":v["attack_preview"],"damage_taken":max(0,prior_hp-c.hp),"beast_damage":max(0,prior_beast-h["beast_hp"])},ensure_ascii=False)+"\n")
            prior_hp=c.hp;prior_beast=h["beast_hp"]
    return dict(seed=seed,policy=policy,releases=dict(releases),rejections=dict(rejections),step_p95_ms=round(sorted(decision_ns)[int(.95*(len(decision_ns)-1))]/1e6,4) if decision_ns else 0,opening=opening,style=style,preset=preset,kit=kit,talent=talent,monster=monster,ticks=s["tick"],result="player_win" if h["beast_hp"]<=0 else "monster_win" if c.hp<=0 else "timeout",hp=c.hp,beast_hp=h["beast_hp"],moves=lab.observer_moves,retreats=lab.observer_retreats,parallel=lab.parallel_ticks,actions=dict(counts),monster_patterns=dict(patterns),seconds=round(time.perf_counter()-start,3),trace=out.name)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--batch",action="store_true");a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    builds=[("arcanist","staff","concentration"),("spellblade","short_sword","concentration"),("skirmisher","dagger","footwork"),("vanguard","greatsword","economy")]
    rows=[]
    if a.batch:
        for seed in (42,123,2026):
            for opening in ("standard","offset"):
                for monster in ("ridgeback","elder","stalker","spell_hunter"):
                    for preset,kit,talent in builds:
                        for policy in ("baseline","utility"):
                            name=f"{seed}-{opening}-{monster}-{preset}-{policy}.jsonl"
                            row=run(a.out/name,preset,kit,talent,monster,limit=600,opening=opening,seed=seed,policy=policy)
                            rows.append(row);print("COMBAT_TRIAL",json.dumps(row,ensure_ascii=True),flush=True)
        (a.out/"summary.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
        return
    for monster in ("ridgeback","elder","stalker"):
        for preset,kit,talent in builds:
            row=run(a.out/(monster+"-"+preset+".jsonl"),preset,kit,talent,monster);rows.append(row);print("COMBAT_TRIAL",json.dumps(row,ensure_ascii=True))
    (a.out/"summary.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
    # Counter-match suggestions use measured outcomes, not live stat changes.
    report=[]
    for preset,kit,talent in builds:
        r=[x for x in rows if x["preset"]==preset]
        counter=min(r,key=lambda x:(x["result"]=="player_win",x["hp"],-x["beast_hp"]))
        report.append({"build":preset,"hardest_tested_monster":counter["monster"],"outcome":counter["result"],"player_hp":counter["hp"]})
    for monster in ("ridgeback","elder","stalker"):
        r=[x for x in rows if x["monster"]==monster]
        best=max(r,key=lambda x:(x["result"]=="player_win",x["hp"],-x["beast_hp"]))
        report.append({"monster":monster,"best_tested_build":best["preset"],"outcome":best["result"],"player_hp":best["hp"]})
    (a.out/"countermatch.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    rematches=[]
    # Player chooses best recorded build for each opponent; monster chooses
    # strongest tested species against each build. Both are selected before a
    # new encounter, from measured outcomes, with an offset starting position.
    for monster in ("ridgeback","elder","stalker"):
        options=[x for x in rows if x["monster"]==monster]
        best=max(options,key=lambda x:(x["result"]=="player_win",x["hp"],-x["beast_hp"]))
        row=run(a.out/("player-rematch-"+monster+".jsonl"),best["preset"],best["kit"],best["talent"],monster,opening="offset")
        row["selected_for"]="player";row["baseline"]=best["result"];rematches.append(row)
    for preset,kit,talent in builds:
        options=[x for x in rows if x["preset"]==preset]
        best=min(options,key=lambda x:(x["result"]=="player_win",x["hp"],-x["beast_hp"]))
        row=run(a.out/("monster-rematch-"+preset+".jsonl"),preset,kit,talent,best["monster"],opening="offset")
        row["selected_for"]="monster";row["baseline"]=best["result"];rematches.append(row)
    for row in rematches:print("COMBAT_REMATCH",json.dumps(row,ensure_ascii=True))
    (a.out/"rematches.json").write_text(json.dumps(rematches,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
