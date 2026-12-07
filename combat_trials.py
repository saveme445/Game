"""Deterministic offline matchup evaluation. Each tick is logged; no stat mutation mid-fight."""
import argparse,json,time
from pathlib import Path
from collections import Counter
from godot_bridge import Lab
import spatial_combat as sc,parallel_magic as m,hunt
def run(out,preset,kit,talent,monster,limit=1200,opening="standard",style="mixed"):
    lab=Lab(lobby=True)
    for key,value in (("lab_preset",preset),("lab_kit",kit),("lab_talent",talent),("lab_monster",monster)):
        assert lab.command({"action":key,"id":value})
    assert lab.enter("observe")
    s=sc.state(lab.w);h=hunt.state(lab.w);c=lab.w.characters["a"]
    # Declared pre-fight scenario variant only. Never mutate a live fight.
    if opening=="offset":s["positions"]["a"]=[8,11];s["beast"]=[13,9]
    lab.observer=style
    cursor=len(lab.w.life_events);counts=Counter();patterns=Counter();start=time.perf_counter();prior_hp=c.hp;prior_beast=h["beast_hp"]
    with out.open("w",encoding="utf-8") as log:
        for i in range(limit):
            if c.hp<=0 or h["beast_hp"]<=0:break
            lab.step();v=lab.snapshot()
            events=lab.w.life_events[cursor:];cursor=len(lab.w.life_events)
            for a in lab.decision_log:
                if a["accepted"]:counts[a["command"]["action"]+":"+str(a["command"].get("spell",""))]+=1
            if v["swing"] and v["swing"]["due"]-v["tick"] in (5,6,7,9,10,11):
                if v["swing"]["due"]!=getattr(lab,"last_swing_due",None):
                    patterns[v["swing"]["kind"]]+=1;lab.last_swing_due=v["swing"]["due"]
            log.write(json.dumps({"tick":v["tick"],"people":v["people"],"beast":v["beast"],"beast_facing":v["beast_facing"],"beast_hp":v["beast_hp"],"beast_armor":v["beast_armor"],"beast_open":v["beast_open"],"swing":v["swing"],"hp":v["hp"],"stamina":v["stamina"],"mana":v["mana"],"cast":v["cast"],"physical_queue":v["queue"],"magic_queue":v["magic_queue"],"operation":v["move_intent"],"intent":lab.observer_plan,"commands":lab.decision_log,"events":events,"effects":v["effects"],"previews":v["attack_preview"],"damage_taken":max(0,prior_hp-c.hp),"beast_damage":max(0,prior_beast-h["beast_hp"])},ensure_ascii=False)+"\n")
            prior_hp=c.hp;prior_beast=h["beast_hp"]
    return dict(opening=opening,style=style,preset=preset,kit=kit,talent=talent,monster=monster,ticks=s["tick"],result="player_win" if h["beast_hp"]<=0 else "monster_win" if c.hp<=0 else "timeout",hp=c.hp,beast_hp=h["beast_hp"],moves=lab.observer_moves,retreats=lab.observer_retreats,parallel=lab.parallel_ticks,actions=dict(counts),monster_patterns=dict(patterns),seconds=round(time.perf_counter()-start,3),trace=out.name)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    builds=[("arcanist","staff","concentration"),("spellblade","short_sword","concentration"),("skirmisher","dagger","footwork"),("vanguard","greatsword","economy")]
    rows=[]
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
