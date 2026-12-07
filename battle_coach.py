"""Versioned offline fight ledger, matchup review, paired challenger evaluation.
No automatic promotion; historical results are a prior, not a claim of improvement.
"""
import argparse,hashlib,json,sqlite3
from collections import Counter,defaultdict
from pathlib import Path

SCHEMA=1
POLICIES=("baseline","utility")
def read_archive(path):
    data=json.loads(path.read_text(encoding="utf-8"))
    return data["engine"],data["rows"]

def ingest(db,engine,run,rows):
    db.execute("CREATE TABLE IF NOT EXISTS battles (id TEXT PRIMARY KEY, engine TEXT NOT NULL, run TEXT NOT NULL, payload TEXT NOT NULL)")
    before=db.total_changes
    for i,r in enumerate(rows):
        payload=json.dumps(r,sort_keys=True,ensure_ascii=False)
        ident=hashlib.sha256(f"{engine}|{run}|{i}|{payload}".encode()).hexdigest()
        db.execute("INSERT OR IGNORE INTO battles VALUES (?,?,?,?)",(ident,engine,run,payload))
    db.commit()
    return db.total_changes-before

def outcomes(rows):
    counts=defaultdict(Counter)
    for r in rows:
        for cid,other in (("a","b"),("b","a")):
            key=(r[cid],r[other],r["policy_"+cid])
            winner=r["winner"]
            result="win" if winner==cid else "timeout" if winner=="timeout" else "draw" if winner=="draw" else "loss"
            counts[key][result]+=1
    return counts

def score(c):
    n=sum(c.values())
    # Neutral prior; timeouts counted as unresolved, not wins.
    return (c["win"]+.25*c["timeout"]+.5*c["draw"]+1)/(n+2)

def recommend(table,role,opponent,current):
    alt=next(p for p in POLICIES if p!=current)
    a=table.get((role,opponent,current),Counter());b=table.get((role,opponent,alt),Counter())
    supported=min(sum(a.values()),sum(b.values()))>=6
    return {"candidate":alt,"current_score":round(score(a),4),"candidate_score":round(score(b),4),"support":[sum(a.values()),sum(b.values())],"historical_preference":alt if supported and score(b)>score(a) else current,"reason":"supported matchup prior" if supported else "exploratory challenger; insufficient history"}

def review(r,cid,table):
    other="b" if cid=="a" else "a";role=r[cid];opp=r[other];current=r["policy_"+cid]
    actions=r["actions"][cid];shots=r.get("shots",{}).get(cid,0);hits=r.get("arrow_hits",{}).get(cid,0)
    issues=[]
    if r["winner"]=="timeout":issues.append("unresolved engagement; test positional or initiative change")
    if r.get("close_fraction",0)>.5 and role in ("archer","sniper"):issues.append("range collapsed")
    if shots and hits/shots<.4:issues.append("low projectile hit rate")
    if r.get("ammo",{}).get(cid,1)==0 and role in ("archer","sniper"):issues.append("ammunition depleted")
    if sum(v for k,v in actions.items() if k not in ("aim","move_intent"))<3:issues.append("few accepted combat decisions")
    if r["winner"] not in (cid,"timeout","draw"):issues.append("lost; compare alternative policy under same fixture")
    return {"actor":cid,"role":role,"opponent":opp,"issues":issues,**recommend(table,role,opp,current)}

def value(row,cid):
    return 1 if row["winner"]==cid else .25 if row["winner"]=="timeout" else .5 if row["winner"]=="draw" else 0

def run(out,archive,engine,ledger=None):
    from pvp_trials import run as fight
    import pvp_duel
    out.mkdir(parents=True,exist_ok=False)
    prior_engine,prior=read_archive(archive)
    db=sqlite3.connect(out/"battle_history.sqlite")
    ingest(db,prior_engine,"dev24-330",prior)
    current_prior=[];historic_count=len(prior)
    if ledger and ledger.exists():
        for path in sorted(ledger.glob("coach-*.json")):
            data=json.loads(path.read_text(encoding="utf-8"))
            if data.get("schema")!=SCHEMA or not data.get("engine") or not isinstance(data.get("rows"),list):raise ValueError("invalid ledger archive "+str(path))
            historic_count+=ingest(db,data["engine"],path.stem,data["rows"])
            # Only identical engine builds contribute to direct training; older builds remain audit evidence.
            if data["engine"]==engine:current_prior.extend(data["rows"])
    table=outcomes(current_prior if current_prior else prior)
    rows=[];reviews=[];pairs=[]
    # All unordered distinct role pairings in both directions plus mirrors;
    # long maps are a separate ruleset and held-out openings, not merged into old ranking.
    roles=list(pvp_duel.BUILDS)
    for i,a in enumerate(roles):
        for b in roles[i:]:
            for opening,seed in (("near",123),("long",2026)):
                idx=len(rows)
                first=fight(out/f"{idx:04d}-initial.jsonl",a,b,"utility","baseline",opening,False,seed=seed,limit=600)
                rows.append(first)
                # Losses trigger review; unresolved both sides also qualify, with one challenger per fight.
                cid="b" if first["winner"]=="a" else "a" if first["winner"]=="b" else ("a" if (idx//2)%2==0 else "b")
                report=review(first,cid,table);reviews.append({"index":idx,**report})
                pa,pb=first["policy_a"],first["policy_b"]
                if cid=="a":pa=report["candidate"]
                else:pb=report["candidate"]
                # Same seed, loadouts, opening and IDs; change only the reviewed actor's policy.
                second=fight(out/f"{idx:04d}-rematch.jsonl",a,b,pa,pb,opening,False,seed=seed,limit=600)
                rows.append(second)
                pairs.append({"initial":idx,"rematch":idx+1,"actor":cid,"initial_result":first["winner"],"rematch_result":second["winner"],"delta":value(second,cid)-value(first,cid),"role":first[cid],"opponent":first["b" if cid=="a" else "a"]})
                print("COACH_PAIR "+json.dumps(pairs[-1],ensure_ascii=False),flush=True)
    ingest(db,engine,"dev25-coach",rows)
    db.close()
    summary={"prior_fights":historic_count,"same_engine_prior":len(current_prior),"new_fights":len(rows),"pairs":len(pairs),"improved":sum(p["delta"]>0 for p in pairs),"unchanged":sum(p["delta"]==0 for p in pairs),"worse":sum(p["delta"]<0 for p in pairs),"loss_to_win":sum(p["initial_result"] in ("a","b") and p["initial_result"]!=p["actor"] and p["rematch_result"]==p["actor"] for p in pairs),"promotion":"not approved; requires independent held-out validation and repeated seeds"}
    data={"schema":SCHEMA,"engine":engine,"summary":summary,"rows":rows,"reviews":reviews,"pairs":pairs}
    (out/"summary.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    print("COACH_SUMMARY "+json.dumps(summary),flush=True)
    return data

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--archive",type=Path,default=Path("training_data/dev24-pvp.json"));p.add_argument("--engine",required=True);p.add_argument("--ledger",type=Path);a=p.parse_args();run(a.out,a.archive,a.engine,a.ledger)
