"""Controlled full-gate replay and extended autonomous combat; separate evidence."""
import argparse,json
from pathlib import Path
from collections import Counter
from contextlib import ExitStack
from godot_bridge import Lab
import pvp_duel,spatial_combat as sc,duel_field as df,special_commitment as sp,shadow_ultimate as su
from combat_replay import Recorder
def controlled(out):
    l=Lab(lobby=True);l.enter("rival");pvp_duel.configure(l,"sniper","vanguard","utility","utility","long")
    w=l.w;s=sc.state(w);s["terrain_features"]=[];s["arena_terrain"]=[];s["terrain_objects"]={}
    s["positions"]={"a":[100,100],"b":[111,100]};s["facing"]={"a":[1,0],"b":[-1,0]}
    # Explicitly injected low damage at fixed positions; real gate and authoritative ticks, not natural AI play.
    for i in range(5):
        while s["tick"]<i*170:sc.tick(w,None);sp.tick(w,s)
        assert df.conceal(w,s,"a")
        sc.human_hit(w,s,"b","a","normal",1,direct_damage=1)
    s["positions"]["b"]=[180,100]
    for _ in range(300):sc.tick(w,None);sp.tick(w,s)
    assert su.charge(s,"a")==300
    s["terrain_objects"]={"110,100":{"tile":[110,100],"kind":"tree","hp":60,"height":6},"170,100":{"tile":[170,100],"kind":"rock","hp":120,"height":4}}
    s["arena_terrain"]=[[110,100],[170,100]]
    s["terrain_rev"]+=1
    assert sp.begin(w,s,"a","sequence")
    pattern=s["special_attempt"]["a"]["pattern"][:];start=s["tick"]
    version=Path("VERSION").read_text().strip()
    with ExitStack() as stack:
        tapes={cid:stack.enter_context(Recorder(out/(cid+".gz"),version,{"mode":"controlled-shadow-ultimate","actor":cid,"not_ai_match":True})) for cid in ("a","b")}
        for _ in range(70):
            for cid in ("a","b"):
                l.actor=cid;l.combat_role=l.duel["builds"][cid];l.kit=pvp_duel.BUILDS[l.combat_role];l.pov=True
                tapes[cid].add(l.snapshot(render=True))
            sc.tick(w,None);sp.tick(w,s)
            elapsed=s["tick"]-start
            if elapsed%6==0 and 6<=elapsed<=len(pattern)*6:assert sp.press(w,s,"a",pattern[elapsed//6-1])
    result={"mode":"controlled","breaks":5,"charge_ticks":300,"hp_before":w.characters["b"].max_hp,"hp_after":w.characters["b"].hp,"destroyed":2-len(s["terrain_objects"]),"scorched_cells":sum(k=="scorched" for k in s["terrain_debris"].values()),"victim_tracking":su.marked(s,"b","a")}
    assert result["hp_after"]==result["hp_before"]-round(result["hp_before"]*.60) and result["destroyed"]==2 and result["victim_tracking"]
    print("SHADOW_CONTROL "+json.dumps(result),flush=True)
    return result
def autonomous(out):
    from showcase_trials import fight
    rows=[]
    for mode,opponents in (("pve",("pursuer","spell_hunter")),("pvp",("lancer","archer"))):
        for i,other in enumerate(opponents):
            for policy in ("utility","tuned:advanced"):
                r,_=fight(mode,"sniper",other,policy,42+i,"long",limit=1800)
                row={k:r[k] for k in ("role","opponent","policy","result","hp","enemy_hp","events")};row["mode"]=mode;rows.append(row)
                print("SHADOW_LONG "+json.dumps(row),flush=True)
    (out/"long.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--mode",choices=["controlled","long"],required=True);a=p.parse_args();a.out.mkdir(parents=True)
    if a.mode=="controlled":controlled(a.out)
    else:autonomous(a.out)
