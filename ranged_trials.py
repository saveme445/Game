"""Separate PvE ranged fixture: four species, three openings, two controllers."""
import argparse,json
from pathlib import Path
from collections import Counter
from godot_bridge import Lab
import spatial_combat as sc,ranged_combat as ranged
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for monster in ("ridgeback","elder","stalker","spell_hunter"):
        for opening,spawn in (("near",[8,9]),("far",[2,9]),("offset",[5,6])):
            for policy in ("baseline","utility"):
                lab=Lab(lobby=True,seed=42);lab.tactical_policy=policy
                lab.command({"action":"lab_preset","id":"archer"});lab.command({"action":"lab_monster","id":monster});lab.enter("observe")
                w=lab.w;s=sc.state(w);h=w.settlement["hunt"];c=w.characters["a"];s["positions"]["a"]=spawn[:];s["beast"]=[13,9]
                cursor=len(w.life_events);counts=Counter();dist=[]
                with (a.out/f"{monster}-{opening}-{policy}.jsonl").open("x",encoding="utf-8") as f:
                    for _ in range(600):
                        if c.hp<=0 or h["beast_hp"]<=0:break
                        lab.step();events=w.life_events[cursor:];cursor=len(w.life_events)
                        counts.update(e["type"] for e in events)
                        if "a" in s["positions"]:dist.append(sc.distance(s["positions"]["a"],s["beast"]))
                        f.write(json.dumps({"tick":s["tick"],"positions":s["positions"],"beast":s["beast"],"hp":c.hp,"beast_hp":h["beast_hp"],"ammo":len(ranged.ammo(w,"a")),"commands":lab.decision_log,"events":events},ensure_ascii=False)+"\n")
                row={"monster":monster,"opening":opening,"policy":policy,"winner":"archer" if h["beast_hp"]<=0 else "beast" if c.hp<=0 else "timeout","hp":c.hp,"beast_hp":h["beast_hp"],"arrows":counts["arrow_release"],"hits":counts["arrow_hit"],"mean_distance":round(sum(dist)/max(1,len(dist)),2)}
                rows.append(row);print("RANGED_TRIAL "+json.dumps(row),flush=True)
    (a.out/"summary.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
