"""Traditional role-first reaction policy. Utility magic is an extension, not a class lock."""
from lab_observer import distance,direction,clear_ray
from physical_techniques import TECHNIQUES

def apply(v,lanes,note,style):
    if v.get("build",{}).get("kit")=="bow":
        import ranged_tactics
        return ranged_tactics.plan(v,advanced=True)
    hero=next((x for x in v["people"] if x["id"]==v["actor"]),None)
    if not hero or v["hp"]<=0:return lanes,note
    p=tuple(hero["tile"]);targets=[tuple(v["beast"])] if v["beast"] is not None and v["beast_hp"]>0 else []
    targets += [tuple(x["tile"]) for x in v["people"] if x["hostile"] and x["hp"]>0]
    if not targets:return lanes,note
    q=min(targets,key=lambda x:distance(p,x));d=distance(p,q);face=direction(p,q)
    swing=v.get("swing") or {};danger=set(map(tuple,swing.get("cells",[])))
    for preview in v.get("attack_preview",[]):
        if preview["actor"]!=v["actor"]:danger.update(map(tuple,preview["cells"]))
    role=v.get("combat_role","auto");kit=v.get("build",{}).get("kit","unarmed")
    ready=v["stage"].startswith("可行動")
    if p in danger:
        if role=="vanguard" and ready and v["stamina"]>=2 and 0<swing.get("due",-1)-v["tick"]<=2:
            lanes["operation"]=[{"action":"aim","direction":list(face)},{"action":"move_intent","direction":[0,0]}]
            lanes["combat"]=[{"action":"guard"}];lanes["magic"]=[]
            return lanes,"重裝：精準防禦"
        return lanes,note
    if not ready or v.get("cast") and v["cast"].get("spell") not in ("ward","enchant","vigor","stride","focus"):return lanes,note
    blocked=set(map(tuple,v["terrain"]))|{tuple(x["tile"]) for x in v["people"] if x["id"]!=v["actor"]}
    if not clear_ray(p,q,blocked):return lanes,note
    if role=="arcanist" and style=="mixed" and v["mana"]>=12 and d>2:return lanes,note
    if role=="arcanist" and style=="mixed" and lanes["magic"] and d>1:return lanes,note
    options={"short_sword":["sword_riposte","sword_double"],"spear":["spear_stop","spear_sweep"],"greatsword":["great_break","great_pommel"],"dagger":["dagger_backcut","dagger_flurry"],"staff":["staff_push","staff_jab"]}.get(kit,[])
    if kit=="short_sword" and not v.get("riposte"):options=options[::-1]
    if kit=="greatsword" and v.get("beast_armor",0)==0:options=options[::-1]
    if kit=="dagger" and not v.get("beast_open"):options=options[::-1]
    if kit=="spear" and not swing:options=options[::-1]
    if kit=="spear" and v.get("tuning") in ("advanced","disciplined") and d>=3:options.insert(0,"spear_lunge")
    if kit=="staff" and swing:options=options[::-1]
    from tactical_profiles import weights
    preference=weights(v)["physical"]
    if preference=="fast":
        fast={"greatsword":"great_pommel","dagger":"dagger_flurry","staff":"staff_jab","short_sword":"sword_double","spear":"spear_stop"}
        options.sort(key=lambda k:k!=fast.get(kit))
    elif preference=="control":
        control={"greatsword":"great_break","dagger":"dagger_backcut","staff":"staff_push","spear":"spear_sweep"}
        options.sort(key=lambda k:k!=control.get(kit))
    verb=next((k for k in options if d<=TECHNIQUES[k][5] and v["stamina"]>=10),None)
    if verb is None and d<={"spear":3,"short_sword":2,"greatsword":2,"staff":2}.get(kit,1):verb="hunt_strike"
    if verb:
        lanes["operation"]=[{"action":"aim","direction":list(face)},{"action":"move_intent","direction":[0,0]}]
        lanes["combat"]=[{"action":verb}]
        lanes["magic"]=[a for a in lanes["magic"] if a.get("spell") in ("enchant","ward","vigor","focus","stride")]
        return lanes,"職業戰術："+TECHNIQUES[verb][1] if verb in TECHNIQUES else "零體力普攻：維持攻勢"
    return lanes,note
