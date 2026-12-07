"""Same duel, two independently filtered render tapes; a separate controlled spell showcase."""
import argparse,json
from pathlib import Path
from collections import Counter
from contextlib import ExitStack
from godot_bridge import Lab
from combat_replay import Recorder
import pvp_duel as duel,spatial_combat as sc,battle_terrain as bt,cast_modes
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True)
    version=Path("VERSION").read_text().strip()
    l=Lab(lobby=True,seed=42);l.enter("rival");duel.configure(l,"spellblade","sniper","utility","utility","long")
    s=sc.state(l.w);w=l.w;seen=Counter();shots=Counter();cursor=len(w.life_events)
    with ExitStack() as stack:
        writers={cid:stack.enter_context(Recorder(a.out/(cid+".gz"),version,{"mode":"same-duel-personal","actor":cid})) for cid in ("a","b")}
        for _ in range(350):
            l.step()
            for cid in ("a","b"):
                if cid not in s["positions"]:continue
                l.actor=cid;l.combat_role=l.duel["builds"][cid];l.kit=duel.BUILDS[l.combat_role];l.pov=True
                v=l.snapshot(render=True);targets=[r for r in v["people"] if r["id"]!=cid]
                seen[cid]+=bool(targets);seen[cid+"_frames"]+=1
                writers[cid].add(v)
            for e in w.life_events[cursor:]:
                if e["type"] in ("arrow_release","arrow_hit"):shots[e["actor"]+":"+e["type"]]+=1
            cursor=len(w.life_events)
            if any(w.characters[cid].hp<=0 for cid in ("a","b")):break
    print("POV_SUMMARY "+json.dumps({"visible":dict(seen),"shots":dict(shots),"hp":{cid:w.characters[cid].hp for cid in ("a","b")}}),flush=True)
    # Controlled spell display, not a claim of autonomous AI performance.
    l=Lab(lobby=True);l.command({"action":"lab_preset","id":"arcanist"});l.command({"action":"lab_kit","id":"staff"});l.enter("large")
    s=sc.state(l.w);w=l.w;s["positions"]["a"]=[245,125];s["beast"]=[249,125];s["ready"]["beast"]=1000;s["move_ready"]["beast"]=1000
    assert cast_modes.submit(w,s,"a","fire_fan","normal",9)
    hp=w.settlement["hunt"]["beast_hp"]
    with Recorder(a.out/"area.gz",version,{"mode":"controlled-9x9-magic","not_ai_match":True}) as r:
        for _ in range(60):l.step();r.add(l.snapshot(render=True))
    print("AREA_DEMO "+json.dumps({"hp_before":hp,"hp_after":w.settlement["hunt"]["beast_hp"],"cells":81}),flush=True)
if __name__=="__main__":main()
