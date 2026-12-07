"""Paired, side/ID-balanced PvP trials; timeouts never scored as wins."""
import argparse,json,time
from pathlib import Path
from collections import Counter,defaultdict
from godot_bridge import Lab
import pvp_duel,spatial_combat as sc,ranged_combat as ranged

def run(out,build_a,build_b,policy_a,policy_b,opening,swap,seed=42,limit=600):
    lab=Lab(lobby=True,seed=seed);lab.enter("rival")
    pvp_duel.configure(lab,build_a,build_b,policy_a,policy_b,opening,swap)
    w=lab.w;s=sc.state(w);cursor=len(w.life_events);timing=[];dist=[];close=0;hits=Counter();shots=Counter()
    with out.open("x",encoding="utf-8") as f:
        for _ in range(limit):
            if any(w.characters[k].hp<=0 for k in ("a","b")):break
            start=time.perf_counter_ns();lab.step();timing.append(time.perf_counter_ns()-start)
            events=w.life_events[cursor:];cursor=len(w.life_events)
            for e in events:
                if e["type"]=="arrow_hit":hits[e["actor"]]+=1
                if e["type"]=="arrow_release":shots[e["actor"]]+=1
            if len(s["positions"])==2:
                d=sc.distance(s["positions"]["a"],s["positions"]["b"]);dist.append(d);close+=d<=2
            f.write(json.dumps({"tick":s["tick"],"hp":{k:w.characters[k].hp for k in ("a","b")},"pos":s["positions"],"stamina":{k:w.characters[k].stamina for k in ("a","b")},"mana":{k:w.characters[k].mana for k in ("a","b")},"commands":lab.duel["last"],"events":events,"projectiles":s.get("projectiles",[])},ensure_ascii=False)+"\n")
    hp={k:w.characters[k].hp for k in ("a","b")}
    winner="draw" if hp["a"]<=0 and hp["b"]<=0 else "a" if hp["b"]<=0 else "b" if hp["a"]<=0 else "timeout"
    return {"a":build_a,"b":build_b,"policy_a":policy_a,"policy_b":policy_b,"opening":opening,"swap":swap,"seed":seed,"winner":winner,"winner_policy":lab.duel["policies"].get(winner,winner),"hp":hp,"ticks":s["tick"],"shots":dict(shots),"arrow_hits":dict(hits),"ammo":{k:len(ranged.ammo(w,k)) for k in ("a","b")},"actions":lab.duel["actions"],"rejected":lab.duel["rejected"],"mean_distance":round(sum(dist)/max(1,len(dist)),2),"close_fraction":round(close/max(1,len(dist)),4),"step_p95_ms":round(sorted(timing)[int(.95*(len(timing)-1))]/1e6,4) if timing else 0}
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--quick",action="store_true");a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    builds=list(pvp_duel.BUILDS);cases=[]
    if a.quick:
        # All five role mirrors, plus bow vs each melee/caster at two ranges, mirrored IDs.
        for k in builds:
            for rev in (False,True):
                cases.append((k,k,"utility" if rev else "baseline","baseline" if rev else "utility","near",False))
        for k in builds:
            if k=="archer":continue
            for opening in ("near","far"):
                for rev in (False,True):
                    cases.append((k,"archer","baseline","utility",opening,False) if not rev else ("archer",k,"utility","baseline",opening,True))
    else:
        # 25 build pairings x 3 openings x 2 policy/ID assignments x 2 positions = 300.
        for x in builds:
            for y in builds:
                for opening in ("near","far","offset"):
                    for rev in (False,True):
                        for swap in (False,True):
                            cases.append((x,y,"baseline","utility",opening,swap) if not rev else (y,x,"utility","baseline",opening,swap))
        # 30 same-role, same-policy controls.
        for k in builds:
            for policy in ("baseline","utility"):
                for opening in ("near","far","offset"):cases.append((k,k,policy,policy,opening,False))
    rows=[]
    for i,case in enumerate(cases):
        row=run(a.out/f"{i:04d}.jsonl",*case,limit=600);rows.append(row);print("PVP_TRIAL "+json.dumps(row,ensure_ascii=False),flush=True)
    cross=[r for r in rows if r["policy_a"]!=r["policy_b"]]
    summary={"total":len(rows),"cross_policy":len(cross),"cross_outcomes":dict(Counter(r["winner_policy"] for r in cross)),"all_outcomes":dict(Counter(r["winner"] for r in rows))}
    (a.out/"summary.json").write_text(json.dumps({"summary":summary,"trials":rows},ensure_ascii=False,indent=2),encoding="utf-8")
    print("PVP_SUMMARY "+json.dumps(summary),flush=True)
if __name__=="__main__":main()
