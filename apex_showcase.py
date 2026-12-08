"""Apex training slice. Human-cap attributes; no invulnerability, forced hits or story grants."""
import math
import spatial_combat as sc, arena_grid as grid, battle_terrain as bt
import endurance_raid as en, eclipse_raid as e, parallel_magic as magic
import lab_builds, damage_falloff as falloff, beast_magic as bm
SPECS={
 "flame":dict(name="炎刃・烈焰",mana=8,stamina=5,wind=9,reach=18,radius=1,power=260,cool=32),
 "frost":dict(name="霜晶・凝結",mana=10,stamina=5,wind=12,reach=18,radius=3,power=190,cool=40),
 "thunder":dict(name="雷鳴・落雷",mana=12,stamina=6,wind=15,reach=22,radius=2,power=330,cool=50),
 "starcore":dict(name="破界星核",mana=46,stamina=20,wind=46,reach=30,radius=2,power=3600,cool=180),
}
def configure(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
    c=w.characters["a"];lab_builds.apply(c,{k:100 for k in lab_builds.EDITABLE})
    c.name="破界者";c.skills.update(blade=100,archery=100,stealth=100)
    lab_builds.kit(w,s,"a","short_sword");lab.kit="short_sword";lab.combat_role="spellblade"
    d["roles"]["a"]="apex";lab.duel["builds"]["a"]="spellblade"
    magic.init(s)["known"]["a"]=list(magic.SPELLS)
    s["scout_actors"]=list(set(s.get("scout_actors",[])+["a"]));s["sniper_actors"]=list(set(s.get("sniper_actors",[])+["a"]))
    # Staged late-game trial: all twelve anchors need genuine work; shortened core only in this scenario.
    for cid,p in zip(r["participants"],r["nodes"]):s["positions"][cid]=p[:]
    p=d["center"];s["positions"]["a"]=[p[0]-12,p[1]]
    sc.aim(w,"a",[1,0]);d["manual_actor"]="a"
    r["work_max"]=320;r["pulse_max"]=1
    d["next_attack"]=30;d["next_summon"]=180
    d["apex"]={"cast":None,"ready":{},"effects":[],"events":[],"scorch":{},"hits":{},"status":"ongoing","limit":1200}
    lab.actor="a";lab.observer="off";lab.pov=False;lab.started=False;lab.observer_paused=False;lab.move_intent=(0,0)
    lab._tactical_catalog_key=None;lab.scenario="apex_showcase"
    return lab
def targets(w,s):
    p=s["positions"].get("a")
    if p is None:return []
    return sorted((cid for cid,q in s["positions"].items() if cid in s.get("multi_species",{}) and w.characters[cid].hp>0 and bt.actor_visible(w,s,"a",q)),key=lambda cid:grid.distance(p,s["positions"][cid]))
def geometry(w,s,origin,target,k):
    spec=SPECS[k]
    if falloff.distance(origin,target)>spec["reach"]:return []
    blocked=sc.terrain(w);centerline=[]
    if k=="starcore" and s["twenty"]["apex"].get("finisher"):
        if not bt.actor_visible(w,s,"a",target):return []
        return [list(p) for p in sorted(en.raid.disk(s,target,7)-blocked-{tuple(origin)})]
    for q in bt.line(origin,target):
        if tuple(q)==tuple(origin):continue
        if tuple(q) in blocked:break
        centerline.append(tuple(q))
    if not centerline:return []
    if k in ("frost","thunder"):
        if centerline[-1]!=tuple(target):return []
        cells=en.raid.disk(s,target,spec["radius"])-blocked
    else:
        cells={p for q in centerline for p in en.raid.disk(s,q,spec["radius"])}-blocked
    cells.discard(tuple(origin))
    return [list(p) for p in sorted(cells)]
def submit(lab,k,target=None):
    w=lab.w;s=sc.state(w);d=s["twenty"];a=d["apex"];t=s["tick"];c=w.characters["a"]
    if k not in SPECS or a["status"]!="ongoing" or a["cast"] or "a" not in s["positions"] or c.hp<=0 or sc.busy(s,"a") or bm.active(s,"a","silence") or magic.init(s)["casting"].get("a") or magic.init(s)["queue"].get("a"):return False
    sp=SPECS[k];valid=targets(w,s)
    if target is None:target=valid[0] if valid else None
    if target not in valid or t<a["ready"].get(k,0) or c.mana<sp["mana"] or c.stamina<sp["stamina"]:return False
    p=s["positions"]["a"][:];q=s["positions"][target][:]
    cells=geometry(w,s,p,q,k)
    if not cells:return False
    c.mana-=sp["mana"];c.stamina-=sp["stamina"];sc.aim(w,"a",sc.direction_to(p,q))
    a["cast"]={"kind":k,"name":sp["name"],"start":t,"due":t+sp["wind"],"origin":p,"target":q,"target_id":target,"cells":cells,"hp":c.hp}
    a["ready"][k]=t+sp["cool"];s["ready"]["a"]=t+sp["wind"]+2
    a["events"].append({"type":"start","tick":t,"kind":k,"origin":p,"target":q})
    return True
def resolve(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];a=d["apex"];t=s["tick"];c=w.characters["a"]
    z=a["cast"]
    if z:
        if c.hp<=0 or s["positions"].get("a")!=z["origin"] or c.hp<z["hp"] or bm.active(s,"a","silence"):
            a["cast"]=None;a["events"].append({"type":"interrupt","tick":t,"kind":z["kind"]})
        elif t>=z["due"]:
            a["cast"]=None;k=z["kind"];sp=SPECS[k];cells=set(map(tuple,z["cells"]));hit=[]
            raw=round(sp["power"]*(.5+.5*c.effective("MANA_OUT")/100))
            fin=a.get("finisher")
            if fin and k=="starcore":
                raw=round(raw*2+fin["charge"]*12);fin["charge"]=0
            for cid,p in list(s["positions"].items()):
                if cid=="a" or tuple(p) not in cells or w.characters[cid].hp<=0 or s["dodge"].get(cid,0)>t:continue
                center=z["target"] if k in ("frost","thunder") or fin and k=="starcore" else z["origin"]
                reach=8 if fin and k=="starcore" else sp["radius"]+1 if k in ("frost","thunder") else sp["reach"]+1
                power=falloff.radial(raw,center,p,reach)
                if power<=0:continue
                old=w.characters[cid].hp;sc.human_hit(w,s,"a",cid,"normal",1,direct_damage=power,pierce=k=="starcore")
                damage=old-w.characters[cid].hp
                if damage>0:
                    hit.append({"id":cid,"tile":p[:],"damage":damage});a["hits"][k]=a["hits"].get(k,0)+damage
                    if k=="frost" and w.characters[cid].hp>0:s["move_ready"][cid]=max(s["move_ready"].get(cid,0),t+18)
            row=dict(z,tick=t,hit=hit,until=t+30)
            a["effects"].append(row);a["events"].append({"type":"release","tick":t,"kind":k,"origin":z["origin"],"target":z["target"],"hit":hit})
            if k in ("flame","starcore"):
                for p in cells:a["scorch"][p]={"tile":list(p),"until":t+(85 if k=="starcore" else 55),"kind":k}
            sc.presentation.emit(s,"apex_"+k,"a",origin=z["origin"],cells=z["cells"],target=z["target"])
    a["effects"]=[x for x in a["effects"] if x["until"]>t]
    a["scorch"]={p:r for p,r in a["scorch"].items() if r["until"]>t}
    if t%10==0 and "a" in s["positions"]:
        for cid,p in list(s["positions"].items()):
            if cid!="a" and tuple(p) in a["scorch"] and w.characters[cid].hp>0 and s["dodge"].get(cid,0)<=t:
                old=w.characters[cid].hp;sc.human_hit(w,s,"a",cid,"normal",1,direct_damage=22 if a["scorch"][tuple(p)]["kind"]=="starcore" else 12)
                a["hits"]["burn"]=a["hits"].get("burn",0)+old-w.characters[cid].hp
    if c.hp<=0 or t>=a["limit"] or d["outcome"]!="ongoing":a["status"]="ended"
def view(w,s):
    a=s["twenty"]["apex"];c=w.characters["a"]
    return dict(finisher=a.get("finisher"),cast=a["cast"],effects=a["effects"],scorch=list(a["scorch"].values()),ready=a["ready"],hits=a["hits"],status=a["status"],limit=a["limit"],hp=c.hp,max_hp=c.max_hp,mana=c.mana,stamina=c.stamina,max_stamina=c.max_stamina,skills={k:dict(name=x["name"],mana=x["mana"]) for k,x in SPECS.items()})
def step(lab):
    s=sc.state(lab.w)
    if s["twenty"]["apex"]["status"]!="ongoing":return
    en.step(lab);resolve(lab)
    if s["twenty"]["apex"].get("finisher"):__import__("apex_finisher").tick(lab)
