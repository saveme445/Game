"""Offline coach: compare alternatives after a loss or unresolved fight.
No training result is promoted without unseen openings; persist only aggregates.
"""
from collections import Counter
import argparse,json
from pathlib import Path
from showcase_trials import fight
import pvp_duel,arena_monsters
CANDIDATES=("tuned:pressure","tuned:control","tuned:advanced","tuned:disciplined")
def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=["pve","pvp"],required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True)
    roles=list(pvp_duel.BUILDS);others=list(arena_monsters.PROFILES) if a.mode=="pve" else roles
    counts=Counter();memories=[]
    for i,role in enumerate(roles):
        other=others[(i+2)%len(others)];opening="long" if role in ("archer","sniper") or (a.mode=="pvp" and other in ("archer","sniper")) else "near"
        seed=730+i;old,_=fight(a.mode,role,other,"utility",seed,opening);counts["fights"]+=1
        if old["result"]=="win":
            memories.append({"role":role,"opponent":other,"reflection":"retain winning policy; no loss review","policy":"utility"})
            counts["initial_wins"]+=1;continue
        counts["reviews"]+=1
        issues=[]
        if old["result"]=="timeout":issues.append("unresolved engagement")
        if old["events"].get("arrow_release",0)>0 and old["events"].get("arrow_hit",0)*2<old["events"]["arrow_release"]:issues.append("low aggregate hit conversion")
        if old["events"].get("commit_fail",0)>old["events"].get("commit_hit",0):issues.append("commitment risk")
        scores={"utility":old["score"]};rows={}
        for policy in CANDIDATES:
            r,_=fight(a.mode,role,other,policy,seed,opening);counts["fights"]+=1
            scores[policy]=r["score"];rows[policy]=r
        choice=max(scores,key=lambda p:(scores[p],p=="utility"))
        # Independent different starting geometry where supported, not just the same deterministic seed.
        heldout="long_offset" if a.mode=="pvp" and opening=="long" else "offset" if a.mode=="pvp" else ("long" if opening=="near" else "near")
        x,_=fight(a.mode,role,other,"utility",9100+i,heldout)
        y,_=fight(a.mode,role,other,choice,9100+i,heldout)
        counts["fights"]+=2
        delta=y["score"]-x["score"];counts["heldout_better" if delta>1e-6 else "heldout_worse" if delta< -1e-6 else "heldout_same"]+=1
        counts["rematch_wins"]+=choice!="utility" and rows[choice]["result"]=="win"
        counts["loss_to_win"]+=old["result"]=="loss" and choice!="utility" and rows[choice]["result"]=="win"
        memory={"role":role,"opponent":other,"issues":issues,"scores":scores,"candidate":choice,"initial":old["result"],"heldout_before":x["result"],"heldout_after":y["result"],"heldout_delta":round(delta,4),"reflection":"candidate requires repeated independent validation" if delta>0 else "retain original; no proven improvement"}
        memories.append(memory)
        print("COACH33_REVIEW "+json.dumps(memory),flush=True)
    data={"schema":1,"mode":a.mode,"summary":dict(counts),"memories":memories,"promoted":False}
    (a.out/"experience.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    print("COACH33_SUMMARY "+json.dumps(data),flush=True)
if __name__=="__main__":main()
