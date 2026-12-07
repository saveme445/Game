"""Offline experience extraction; observed completion is not a causal win-value estimate."""
import argparse,json
from pathlib import Path
from collections import defaultdict,Counter

def key(context,spell):
    return json.dumps([context,spell],ensure_ascii=False,separators=(",",":"))

def records(trace):
    pending=None
    with trace.open(encoding="utf-8") as f:
        for line in f:
            row=json.loads(line)
            for entry in row["commands"]:
                cmd=entry["command"]
                if entry["accepted"] and cmd["action"] in ("magic","magic_fusion") and row.get("context") is not None:
                    # Observer submits at most one magic intention, no linked casts.
                    if pending is not None:yield pending,None
                    pending=key(row["context"],cmd["spell"])
            for event in row.get("release_events",[]):
                if pending is None or event.get("actor")!="a":continue
                if event["kind"]=="interrupt":
                    yield pending,False;pending=None
                elif event["kind"]=="magic" and json.loads(pending)[1]==event.get("spell"):
                    yield pending,bool(event.get("ok"));pending=None
    if pending is not None:yield pending,None

def summarize(rows,folder):
    counts=defaultdict(Counter)
    for row in rows:
        for k,outcome in records(folder/row["trace"]):
            counts[k]["censored" if outcome is None else "success" if outcome else "failure"]+=1
    return {k:dict(c,observations=c["success"]+c["failure"],completion_rate=(c["success"]+2)/(c["success"]+c["failure"]+4)) for k,c in sorted(counts.items())}

def train(folder,out):
    rows=json.loads((folder/"summary.json").read_text(encoding="utf-8"))
    training=[r for r in rows if r.get("seed") in (42,123)]
    holdout=[r for r in rows if r.get("seed")==2026]
    if not training or not holdout:raise ValueError("requires batch train and held-out seeds")
    table=summarize(training,folder);test=summarize(holdout,folder)
    support=sum(x["observations"] for x in test.values())
    covered=sum(x["observations"] for k,x in test.items() if table.get(k,{}).get("observations",0)>=5)
    data={"schema":1,"train_seeds":[42,123],"heldout_seeds":[2026],"train_fights":len(training),"heldout_fights":len(holdout),"heldout_observations":support,"heldout_supported":covered,"table":table,"warning":"Completion labels are not fight value; no live deployment or claimed policy improvement."}
    with out.open("x",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2)
    return data
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=train(a.folder,a.out);print({k:v for k,v in result.items() if k!="table"})
