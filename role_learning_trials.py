"""Small genuine policy-selection training and isolated paired evaluation.
Learn only from same-ruleset simulations. The candidate selects an existing controller,
not arbitrary attacks; no policy is promoted automatically.
"""
import json,tempfile,argparse
from collections import Counter
from pathlib import Path
from pvp_trials import run
import pvp_duel
def value(row,cid):
    return 1 if row["winner"]==cid else .5 if row["winner"]=="draw" else .25 if row["winner"]=="timeout" else 0
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    roles=list(pvp_duel.BUILDS);memory=[];scores=Counter()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"trace.jsonl"
        def fight(role,other,policy,opening,seed,swap=False):
            r=run(path,role,other,policy,"utility",opening,swap,seed=seed,limit=400);path.unlink();return r
        # Training: two different opponent configurations per role and arena.
        for i,role in enumerate(roles):
            for opening in ("near","long"):
                counts={}
                for policy in ("bt","utility"):
                    vals=[value(fight(role,roles[(i+j)%len(roles)],policy,opening,42+j),"a") for j in (1,2)]
                    counts[policy]=sum(vals)/len(vals)
                choice="bt" if counts["bt"]>counts["utility"] else "utility"
                memory.append({"role":role,"opening":opening,"training_games":4,"scores":counts,"choice":choice,"reflection":"candidate only; validate on unseen opponent and seed"})
        # Held-out: different opponents AND seeds; same fixture for baseline/candidate.
        for i,role in enumerate(roles):
            for opening in ("near","long"):
                m=next(x for x in memory if x["role"]==role and x["opening"]==opening)
                for j in (3,4):
                    other=roles[(i+j)%len(roles)];seed=2027+j
                    old=fight(role,other,"utility",opening,seed,True)
                    new=fight(role,other,m["choice"],opening,seed,True)
                    delta=value(new,"a")-value(old,"a")
                    scores["improved" if delta>0 else "worse" if delta<0 else "unchanged"]+=1
                    scores["baseline_wins"]+=old["winner"]=="a";scores["candidate_wins"]+=new["winner"]=="a"
                    scores["heldout_pairs"]+=1
                    print("LEARN_PAIR "+json.dumps({"role":role,"opponent":other,"opening":opening,"choice":m["choice"],"old":old["winner"],"new":new["winner"],"delta":delta}),flush=True)
    data={"schema":1,"training_fights":56,"heldout_fights":56,"results":dict(scores),"memory":memory,"promoted":False}
    (a.out/"learning.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    print("LEARN_SUMMARY "+json.dumps({k:v for k,v in data.items() if k!="memory"}),flush=True)
if __name__=="__main__":main()
