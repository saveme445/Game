"""Bounded, explainable utility policy over observed state; no LLM or hidden attributes."""
def context(v):
    hero=next((x for x in v["people"] if x["id"]==v["actor"]),None)
    if hero is None:return None
    p=hero["tile"]
    targets=[v["beast"]] if v["beast_hp"]>0 and v["beast"] is not None else []
    targets += [x["tile"] for x in v["people"] if x["hostile"] and x["hp"]>0]
    if not targets:return None
    d=min(abs(p[0]-q[0])+abs(p[1]-q[1]) for q in targets)
    return [v.get("monster_choice","unknown"),v.get("build",{}).get("kit","unarmed"),min(d,5),int(v["hp"]<60),int(v["mana"]<20),int(v["stamina"]<20)]

def candidates(v, style):
    hero=next((x for x in v["people"] if x["id"]==v["actor"]),None)
    if not hero or v["hp"]<=0:return []
    p=tuple(hero["tile"])
    targets=[tuple(v["beast"])] if v["beast_hp"]>0 and v["beast"] is not None else []
    targets += [tuple(x["tile"]) for x in v["people"] if x["hostile"] and x["hp"]>0]
    if not targets:return []
    from lab_observer import distance,clear_ray
    q=min(targets,key=lambda x:distance(p,x));d=distance(p,q)
    blocked=set(map(tuple,v["terrain"]))|{tuple(x["tile"]) for x in v["people"] if x["id"]!=v["actor"]}|{tuple(x["tile"]) for x in v.get("fusion_fields",[]) if x["kind"]=="mist"}
    ray=clear_ray(p,q,blocked) and q not in {tuple(x["tile"]) for x in v.get("fusion_fields",[]) if x["kind"]=="mist"}
    swing=v.get("swing") or {};danger=set(map(tuple,swing.get("cells",[])))
    for x in v.get("attack_preview",[]):
        if x["actor"]!=v["actor"]:danger.update(map(tuple,x["cells"]))
    due=swing.get("due",0)-v["tick"]
    effects=v["effects"];kit=v.get("build",{}).get("kit","unarmed")
    hybrid=kit in ("short_sword","spear","greatsword","dagger")
    reach={"spear":4,"short_sword":2,"greatsword":2,"dagger":1}.get(kit,1)
    cap=v.get("focus_capacity",0)
    stamina=v["stamina"]; hp=v["hp"]
    missing= max(0,v["max_stamina"]-stamina)
    existing_cast=v.get("cast") or v.get("magic_queue")
    import tactical_profiles as tuning
    weights=tuning.weights(v)
    rows=[]
    for spec in v.get("tactical_spells",[]):
        k=spec["id"]; mana=spec["mana"]; ticks=spec["ticks"]
        raw=0;reason="no modeled tactical benefit"
        if k=="ember" and ray and d<=spec.get("range",5):raw,reason=43,"clear damage ray"
        elif k=="frost" and ray and d<=spec.get("range",4):raw,reason=43+(14 if d<=3 or v.get("beast_speed",4)<=2 else 3),"damage and movement control"
        elif k=="frost_lance" and ray and d<=4:raw,reason=47+min(18,v.get("beast_armor",0)*.5)+(8 if d<=3 else 0),"pierce and freeze"
        elif k=="mend" and hp<83:raw,reason=(100-hp)*1.3,"missing health"
        elif k=="vigor" and missing>=15:raw,reason=missing*1.1,"missing stamina"
        elif k=="ward" and not effects.get("ward"):raw,reason=(47 if d<=3 else 25),"incoming melee protection"
        elif k=="counter_shell" and not effects.get("ward") and any(x["hostile"] for x in v["people"]):raw,reason=(58 if d<=3 else 28),"human melee counter"
        elif k=="enchant" and hybrid and not effects.get("enchant") and d<=reach+3:raw,reason=59,"weapon follow-up"
        elif k=="stride" and not effects.get("stride") and d>=3:raw,reason=30+(13 if v.get("beast_speed",4)<=2 else 0),"mobility"
        elif k=="focus" and not effects.get("focus") and cap<70:raw,reason=38,"focus headroom"
        elif k=="disrupt" and ray and swing and due>ticks and d<=spec.get("range",4):raw,reason=62,"interruptible telegraph"
        elif k=="fire_fan" and d<=2 and ray:raw,reason=51,"short-range area hit"
        elif k=="ice_floor" and ray and 2<=d<=4 and not any(x["kind"]=="ice" for x in v.get("fusion_fields",[])):raw,reason=39+(12 if v.get("beast_speed",4)<=2 else 0),"approach control"
        elif k=="mist" and any(x.get("hostile") and x.get("cast") for x in v["people"]) and not any(x["kind"]=="mist" for x in v.get("fusion_fields",[])):raw,reason=55,"break enemy spell ray"
        # No artificial rotation: reject useless primitives and unsupported effects explicitly.
        gate=None
        if style!="mixed" or v.get("build",{}).get("attributes",{}).get("MANA_CAP",70)<45:gate="physical policy"
        elif existing_cast:gate="magic lane occupied"
        elif p in danger:gate="immediate hazard"
        elif v["mana"]<mana:gate="mana"
        elif stamina<spec.get("stamina",0):gate="stamina"
        elif spec["focus"]>cap:gate="focus"
        elif spec["hands"] and not v["stage"].startswith("可行動"):gate="hands or recovery"
        elif not spec["hands"] and spec["focus"]+v.get("physical_focus",0)>cap:gate="shared focus"
        elif spec.get("mode") in ("field","stored_field","breeze"):gate="partial effect not equivalent"
        elif raw<=0:gate=reason
        # Keep a reserve and prefer lower-latency cast when the threat is close.
        score=raw*weights[tuning.category(k)]-weights["mana"]*mana-weights["time"]*(.8 if d<=3 else .35)*ticks
        if hybrid and spec["hands"] and d<=reach+1:score-=16
        if d<=2 and spec["hands"]:score-=22
        rows.append(dict(id=k,action=spec["action"],score=round(score,2),reason=gate or reason,eligible=gate is None))
    return sorted(rows,key=lambda x:(not x["eligible"],-x["score"],x["id"]))

def select(v,style,lanes,note):
    rows=candidates(v,style)
    # Preserve true emergency escape, including shadow step.
    if any(a["action"]=="shadow_step" for a in lanes["magic"]):return lanes,note,rows
    lanes["magic"]=[]
    from tactical_profiles import weights
    best=next((x for x in rows if x["eligible"] and x["score"]>=weights(v)["minimum"]),None)
    if best:
        lanes["magic"]=[{"action":best["action"],"spell":best["id"]}]
        note += "｜效用術式："+best["id"]
    return lanes,note,rows
