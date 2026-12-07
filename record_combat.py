"""Generate real AI battle state tapes without Godot, PNG or video."""
import argparse
from pathlib import Path
from godot_bridge import Lab
from combat_replay import Recorder
import spatial_combat as sc
def record(out,mode,limit=600):
    l=Lab(lobby=True,seed=42)
    if mode=="pvp":
        for k,v in (("duel_self","spellblade"),("duel_opponent","lancer"),("duel_policy_a","utility"),("duel_policy_b","bt")):assert l.command({"action":k,"id":v})
        assert l.enter("pvp")
    else:
        for k,v in (("lab_preset","lancer"),("lab_policy","utility"),("lab_monster","sentinel")):assert l.command({"action":k,"id":v})
        assert l.enter("observe_large")
    engine=Path(__file__).with_name("VERSION").read_text().strip()
    with Recorder(out,engine,{"mode":mode,"seed":42}) as r:
        for _ in range(limit):
            l.step();v=l.snapshot(render=True);r.add(v)
            if v["hp"]<=0 or (mode=="pve" and sc.state(l.w).get("beast") is not None and l.w.settlement["hunt"]["beast_hp"]<=0) or (mode=="pvp" and l.w.characters["b"].hp<=0):break
    print("REPLAY_RECORDED",mode,r.n,out.stat().st_size,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--mode",choices=["pvp","pve"],required=True);p.add_argument("--limit",type=int,default=600);a=p.parse_args();record(a.out,a.mode,a.limit)
