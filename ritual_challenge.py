"""A short, explicitly staged playable raid exercise, not a scripted victory.
Same spatial shield, damage and ritual rules; abbreviated training charge.
"""
import spatial_combat as sc, endurance_raid as en, eclipse_raid as e
import arena_grid as grid
LIMIT=900
WORK=200
def configure(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
    # Ready formation. No fake completed anchors or damage: all construction runs.
    for cid,p in zip(r["participants"],r["nodes"]):s["positions"][cid]=p[:]
    p=r["nodes"][0];boss=s["positions"][e.BOSS]
    face=sc.direction_to(p,boss);s["positions"]["a"]=[p[0]+face[0],p[1]+face[1]]
    sc.aim(w,"a",face)
    d["challenge"]={"limit":LIMIT,"work_max":WORK,"target":r["participants"][0],"status":"ready","manual_blocks":0,"damage":0}
    d["manual_actor"]="a";d["next_attack"]=0;d["next_summon"]=LIMIT+1
    r["work_max"]=WORK;r["pulse_max"]=1
    lab.actor="a";lab.observer="off";lab.pov=False;lab.started=False;lab.observer_paused=False
    lab.move_intent=(0,0);lab._tactical_catalog_key=None;lab.scenario="ritual_challenge"
    return lab
def boss(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];ch=d["challenge"];t=s["tick"]
    if d["zones"] or t<d["next_attack"]:return
    target=s["positions"].get(ch["target"])
    if target is not None and w.characters[ch["target"]].hp>0:
        en.cast(w,s,"rupture",target)
    else:en.boss_ai(lab)
def finish(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];ch=d["challenge"];r=s["raid_ritual"]
    if r["pulses"]:
        ch["damage"]=d["pulse_damage"][-1]
        ch["status"]="gold" if ch["manual_blocks"]>0 and ch["damage"]>0 and w.characters["a"].hp>0 else "clear" if ch["damage"]>0 else "retry"
    elif s["tick"]>=ch["limit"] or w.characters["a"].hp<=0 or d["outcome"]!="ongoing":
        ch["status"]="retry"
    else:ch["status"]="active"
def step(lab):
    s=sc.state(lab.w);d=s["twenty"]
    if d["challenge"]["status"] not in ("ready","active"):return
    en.step(lab)
    finish(lab)
def view(w,s):
    d=s["twenty"];ch=d["challenge"];r=s["raid_ritual"];p=s["positions"].get("a");q=s["positions"].get(ch["target"])
    z=d["zones"][0] if d["zones"] else None
    return dict(ch,remaining=max(0,ch["limit"]-s["tick"]),active_nodes=len(r["channels"]),guard_position_ok=bool(p and q and grid.distance(p,q)<=2),target_tile=q,player_hp=w.characters["a"].hp,attack_due=z["due"]-s["tick"] if z else None)
