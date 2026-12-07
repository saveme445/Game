import argparse,json,time
from pathlib import Path
from collections import Counter
from godot_bridge import Lab
import spatial_combat as sc
from combat_replay import Recorder
def run(out,seed,limit):
    l=Lab(lobby=True,seed=seed);l.enter("mixed_huge");s=sc.state(l.w)
    times=[];max_bodies=len(s["positions"])
    with Recorder(out,Path("VERSION").read_text().strip(),{"mode":"mixed","seed":seed,"creatures":"species adapters"}) as r:
        for _ in range(limit):
            t=time.perf_counter_ns();l.step();times.append((time.perf_counter_ns()-t)/1e6)
            if l.actor not in s["positions"] and s["positions"]:
                l.actor=next(iter(s["positions"]));l.combat_role=l.duel["builds"][l.actor];l.kit=__import__("pvp_duel").BUILDS.get(l.combat_role,"unarmed")
            r.add(l.snapshot(render=True))
            if not s["positions"]:break
    alive=Counter(s["teams"][k] if k not in s["multi_species"] else "wild" for k in s["positions"])
    return {"seed":seed,"ticks":len(times),"initial_bodies":max_bodies,"alive":dict(alive),"friendly_hits":s["friendly_hits"],"friendly_damage":s["friendly_damage"],"radio_messages":s["radio_count"],"step_p95_ms":round(sorted(times)[int(.95*(len(times)-1))],3),"mean_ms":round(sum(times)/len(times),3)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--limit",type=int,default=200);a=p.parse_args();a.out.mkdir(parents=True)
    rows=[]
    for seed in (42,123,2026):
        path=a.out/f"mixed-{seed}.gz";row=run(path,seed,a.limit);rows.append(row);print("MIXED_SUMMARY "+json.dumps(row),flush=True)
        if seed!=42:path.unlink()
    (a.out/"summary.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
