"""Lossless 10 Hz post-production telemetry; no gameplay mutation, no invented hits."""
import gzip,json,hashlib,argparse
from pathlib import Path
from test_world_raid import make
from test_endurance_raid import summary
import spatial_combat as sc, eclipse_raid as e
def compact(w,s):
    d=s["twenty"];r=s["raid_ritual"];t=s["tick"]
    return {"tick":t,"actors":{cid:[*p,w.characters[cid].hp,w.characters[cid].max_hp,*s["facing"].get(cid,[1,0]),int(cid in r["channels"]),int(d["shield"].get(cid,{}).get("until",0)>t)] for cid,p in s["positions"].items()},"boss_hp":w.characters[e.BOSS].hp,"phase":d["phase"],"work":r["work"],"nodes":r["node_work"][:],"paused":r["paused"],"focus":r["focus"],"pulses":d["pulse_damage"][:],"alive":sum(w.characters[cid].hp>0 for cid in d["party"]),"escaped":len(d["escaped"]),"outcome":d["outcome"],"cast":d["zones"][0]["start"] if d["zones"] else None,"events":dict(d["events"]),"corpses":s["corpses"],"shields":{cid:row["durability"] for cid,row in d["shield"].items()},"projectiles":[[row["id"],*row["tile"]] for row in s.get("projectiles",[])],"flash":{cid:row["text"] for cid,row in s.get("flash",{}).items() if row["until"]>t},"fx":[row for row in s.get("visual_events",[]) if row["tick"]==t]}
def capture(out,roster="shield",seed=42,limit=18000):
    out.mkdir(parents=True,exist_ok=True)
    lab=make(roster,seed);w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
    header={"schema":1,"tick_hz":10,"roster":roster,"seed":seed,"engine":Path("VERSION").read_text().strip(),"field":d["field"],"center":r["center"],"anchors":r["nodes"],"shelters":d["shelters"],"terrain":[list(p) for p in sorted(sc.terrain(w))],"roles":d["roles"],"names":{cid:w.characters[cid].name for cid in d["party"]+[e.BOSS]},"boss_max":w.characters[e.BOSS].max_hp,"work_max":2000,"node_max":100}
    casts={};digest=hashlib.sha256();n=0
    path=out/"combat-10hz.jsonl.gz"
    with gzip.open(path,"wb") as f:
        f.write((json.dumps(header,ensure_ascii=False)+"\n").encode())
        for i in range(limit+1):
            if i:lab.step()
            for z in d["zones"]:
                if z["start"] not in casts:
                    casts[z["start"]]=z.copy()
                    # Zone data is written once rather than copying thousands of cells per tick.
                    zone_line=(json.dumps({"zone":z},ensure_ascii=False,separators=(",",":"))+"\n").encode()
                    digest.update(zone_line);f.write(zone_line)
            frame=compact(w,s)
            line=(json.dumps(frame,ensure_ascii=False,separators=(",",":"))+"\n").encode()
            digest.update(line);f.write(line);n+=1
            if d["outcome"]!="ongoing":break
        f.write((json.dumps({"end":n,"sha256":digest.hexdigest()})+"\n").encode())
    result=summary(lab);result["frames"]=n;result["roster"]=roster;result["sha256"]=digest.hexdigest()
    (out/"result.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print("CINEMATIC_CAPTURE",json.dumps(result,ensure_ascii=False),flush=True)
    return result
def load(path):
    with gzip.open(path,"rb") as f:
        header=json.loads(f.readline());frames=[];zones={};digest=hashlib.sha256()
        for line in f:
            row=json.loads(line)
            if "zone" in row:
                digest.update(line);z=row["zone"];zones[z["start"]]=z;continue
            if "end" in row:
                if row["end"]!=len(frames) or row["sha256"]!=digest.hexdigest() or f.read(1):raise ValueError("recording checksum")
                if not frames:raise ValueError("empty recording")
                return header,frames,zones
            if row["tick"]!=len(frames):raise ValueError("non-contiguous ticks")
            digest.update(line);frames.append(row)
    raise ValueError("missing recording footer")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--roster",default="shield");p.add_argument("--seed",type=int,default=42);a=p.parse_args();capture(a.out,a.roster,a.seed)
