"""Train within a fixed engine, optimize actual utility weights, hold out opponents.
Only compact counters/reflections persisted. Balance findings never alter base stats automatically.
"""
import json,tempfile,argparse
from pathlib import Path
from collections import Counter,defaultdict
from pvp_trials import run
from terrain_trials import hunt_trial
from tactical_profiles import PROFILES
import pvp_duel,arena_monsters
def pvp_value(r):
    return (1 if r["winner"]=="a" else .5 if r["winner"]=="draw" else 0 if r["winner"]=="b" else .25)+(r["hp"]["a"]-r["hp"]["b"])/400
def pve_value(r):
    maxhp=arena_monsters.PROFILES[r["monster"]]["hp"]
    return (1 if r["result"]=="player_win" else 0 if r["result"]=="monster_win" else .25)+(r["hp"]/100-r["beast_hp"]/maxhp)*.25
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--mode",choices=["pve","pvp"],required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    roles=list(pvp_duel.BUILDS);monsters=list(arena_monsters.PROFILES)
    training=0;validation=0;records=[];totals=Counter();balance=defaultdict(Counter)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"trace.jsonl"
        def fight(role,other,policy,opening,seed,swap=False):
            if a.mode=="pve":return hunt_trial(role,other,policy,seed,opening,limit=450)
            r=run(path,role,other,policy,"utility",opening,swap,seed=seed,limit=450);path.unlink();return r
        def value(r):return pve_value(r) if a.mode=="pve" else pvp_value(r)
        def win(r):return r["result"]=="player_win" if a.mode=="pve" else r["winner"]=="a"
        def learn(roles,opponents):
            nonlocal training,validation
            for i,role in enumerate(roles):
                opening="long" if role in ("archer","sniper","lancer") else "near"
                opp=opponents[(i+1)%len(opponents)]
                opp2=opponents[(i+2)%len(opponents)]
                candidates={}
                for profile in PROFILES:
                    policy="utility" if profile=="utility" else "tuned:"+profile
                    vals=[]
                    for j,other in enumerate((opp,opp2)):
                        r=fight(role,other,policy,opening,41+j);training+=1;vals.append(value(r))
                    candidates[profile]=round(sum(vals)/len(vals),4)
                pick=max(candidates,key=lambda k:(candidates[k],k=="utility"))
                rec={"role":role,"opening":opening,"training_scores":candidates,"candidate":pick,"heldout":dict()}
                test=Counter()
                for j in (3,4,5):
                    other=opponents[(i+j)%len(opponents)];seed=3000+j
                    r=fight(role,other,"utility",opening,seed,True)
                    q=fight(role,other,"utility" if pick=="utility" else "tuned:"+pick,opening,seed,True);validation+=2
                    delta=value(q)-value(r)
                    outcome="better" if delta>1e-6 else "worse" if delta< -1e-6 else "same"
                    test[outcome]+=1;totals[outcome]+=1;totals["old_wins"]+=win(r);totals["new_wins"]+=win(q)
                    for label,x in (("baseline",r),("candidate",q)):
                        k=(role,other,label);b=balance[k];b["games"]+=1;b["wins"]+=win(x)
                        b["timeouts"]+=x.get("result")=="timeout" or x.get("winner")=="timeout"
                        b["hp_sum"]+=x["hp"] if a.mode=="pve" else x["hp"]["a"]
                        if a.mode=="pve":
                            b["enemy_hp_sum"]+=x["beast_hp"];b["shots"]+=x["shots"];b["hits"]+=x["hits"];b["monster_hits"]+=x["monster_hits"]
                            for key,count in x["actions"].items():b["action:"+key]+=count
                        else:
                            b["enemy_hp_sum"]+=x["hp"]["b"];b["shots"]+=x["shots"].get("a",0);b["hits"]+=x["arrow_hits"].get("a",0)
                            for key,count in x["actions"]["a"].items():
                                if key not in ("aim","move_intent"):b["action:"+key]+=count
                    print("MASTER_PAIR "+json.dumps({"role":role,"opponent":other,"profile":pick,"delta":round(delta,4),"baseline_win":win(r),"candidate_win":win(q)}),flush=True)
                rec["heldout"]=dict(test);rec["reflection"]="promising candidate, repeat independent verification" if test["better"]>test["worse"] else "no reliable improvement; retain original"
                records.append(rec)
        learn(roles,monsters if a.mode=="pve" else roles)
    data={"schema":1,"mode":a.mode,"training_fights":training,"heldout_fights":validation,"results":dict(totals),"profiles":records,"balance":[{"context":list(k),"counts":dict(v)} for k,v in balance.items()],"promoted":False}
    (a.out/"experience.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    print("MASTER_SUMMARY "+json.dumps({k:v for k,v in data.items() if k!="balance"}),flush=True)
if __name__=="__main__":main()
