"""Lab arrows: finite carried objects, fixed heading, travel and first collision."""
SPECS={"bow_shot":(2,4,9,9,.95),"bow_power":(6,9,17,12,1.55),"bow_quick":(3,2,7,6,.7)}
LONG={"bow_shot":60,"bow_power":100,"bow_quick":25,"sniper_shot":140}
SPECS["sniper_shot"]=(12,18,32,16,3.8)
def flight_steps(s,verb):
    return (14 if verb=="sniper_shot" else 8) if s.get("range_v2") else (3 if verb=="sniper_shot" else 2)
def reach(s,verb):return LONG[verb] if s.get("range_v2") else SPECS[verb][3]
def equipped(w,s,cid):
    import equipment_model as gear
    o=gear.object_for(w,s,cid,"weapon")
    return bool(o and o["kind"]=="bow")
def ammo(w,cid):
    return sorted(oid for oid,o in w.objects.items() if o["owner"]==cid and o["state"]=="carried" and o["kind"]=="arrow")
def prepare(w,s,cid,p):
    """Game-space trajectory commitment. Uses only visible targets on the selected heading."""
    import battle_terrain as bt
    import spatial_combat as sc
    origin=s["positions"][cid];dx,dy=p["facing"];base=p["reach"]
    z=bt.elevation(s,origin);length=bt.range_at_height(base,z);end_z=0;targeted=False
    targets=[(k,q) for k,q in s["positions"].items() if k!=cid and w.characters[k].hp>0]
    if s.get("beast") is not None and w.settlement["hunt"]["beast_hp"]>0:targets.append(("beast",s["beast"]))
    for k,q in sorted(targets,key=lambda r:sc.distance(origin,r[1])):
        d=sc.distance(origin,q)
        if not d or (origin[0]+dx*d,origin[1]+dy*d)!=tuple(q):continue
        if not bt.actor_visible(w,s,cid,q):continue
        if k!="beast" and s.get("duel_field"):
            import duel_field
            if duel_field.hidden(w,s,k,cid):continue
        dz=z-bt.elevation(s,q)
        if d<=bt.range_at_height(base,dz):length=d;end_z=bt.elevation(s,q);targeted=True;break
    # Deliberately stylized game curve, not real arrow ballistics.
    return {"length":length,"start_z":z+1.7,"end_z":end_z+1.0,"arc":min(20,max(1,length*.12)),"targeted":targeted}
def ray(w,s,cid,p):
    import spatial_combat as sc
    import battle_terrain as bt
    x,y=s["positions"][cid];dx,dy=p["facing"];blocked=sc.terrain(w);result=[]
    profile=p.get("shot_profile") if s.get("terrain_v2") else None
    if s.get("terrain_v2") and not profile:profile=prepare(w,s,cid,p)
    for i in range(1,(profile["length"] if profile else p["reach"])+1):
        q=(x+i*dx,y+i*dy)
        if not sc.legal(q,set(),sc.dimensions(s)):break
        if profile:
            if bt.top(s,q)>=bt.arc_height(profile,i):break
        elif q in blocked:break
        result.append(q)
    return result
def release(w,s,cid,p):
    import spatial_combat as sc
    import combat_presentation as fx
    import parallel_magic as magic
    arrows=ammo(w,cid)
    if not arrows:return False
    oid=arrows[0];del w.objects[oid];s.get("packed",{}).pop(oid,None);w.sync()
    c=w.characters[cid]
    s.get("conceal_until",{}).pop(cid,None)
    s.setdefault("revealed_until",{})[cid]=s["tick"]+30
    power=max(1,round((.16*c.effective("DEX")+.035*c.effective("STR")+.04*c.skills.get("archery",0))*p["power"]*magic.on_hit(s,cid)))
    if c.combat_hp_cap is not None:power=max(1,round(__import__("combat_stats").ranged_attack(c)*p["power"]*magic.on_hit(s,cid)))
    if p.get("concealed_opening"):power=round(power*1.6)
    profile=p.get("shot_profile") if s.get("terrain_v2") else None
    row={"id":oid,"actor":cid,"tile":list(s["positions"][cid]),"facing":list(p["facing"]),"left":profile["length"] if profile else p["reach"],"profile":profile,"progress":0,"damage":power,"verb":p["verb"],"concealed_opening":bool(p.get("concealed_opening")),"commit_mode":p.get("commit_mode"),"commit_name":p.get("commit_name"),"targeted":bool(profile and profile.get("targeted"))}
    if p.get("pierce_arrow"):
        row["penetration"]=2
        if profile:
            # Continue the same flight beyond first aim point, with a shallow post-impact segment.
            row["left"]=p["reach"]
            row["profile"]=dict(profile,extended=True)
    s.setdefault("projectiles",[]).append(row)
    stats=s.setdefault("shot_stats",{}).setdefault(cid,{"shots":0,"hits":0,"miss_streak":0});stats["shots"]+=1
    fx.emit(s,"arrow_release",cid,origin=row["tile"][:],facing=row["facing"],verb=p["verb"])
    w.life_events.append({"type":"arrow_release","actor":cid,"verb":p["verb"],"minute":w.minute})
    return True
def tick(w,s):
    import spatial_combat as sc,combat_core,combat_presentation as fx,battle_terrain as bt
    from skill_model import practice_gain
    h=w.settlement["hunt"];blocked=sc.terrain(w);remaining=[]
    for row in s.get("projectiles",[]):
        cid=row["actor"];hit=False
        # The existing damage API needs the shooter's position; discard if absent.
        if cid not in s["positions"]:continue
        for _ in range(flight_steps(s,row["verb"])):
            if row["left"]<=0:break
            q=tuple(a+b for a,b in zip(row["tile"],row["facing"]))
            if not sc.legal(q,set(),sc.dimensions(s)):row["left"]=0;break
            row["progress"]+=1
            profile=row.get("profile");height=bt.arc_height(profile,row["progress"]) if profile else None
            if profile and profile.get("extended") and row["progress"]>profile["length"]:height=profile["end_z"]
            if (profile and bt.top(s,q)>=height) or (not profile and q in blocked):row["left"]=0;break
            row["tile"]=list(q);row["left"]-=1
            if height is not None:
                row["height"]=height
                if height>bt.elevation(s,q)+2.4:continue
            target=next((k for k,p in s["positions"].items() if k!=cid and tuple(p)==q and w.characters[k].hp>0),None)
            if target:
                if s["tick"]<s["dodge"].get(target,0):
                    if s.get("lab_flow"):
                        import physical_techniques as tech
                        tech.recover(w.characters[target],8)
                    continue
                damage=row["damage"]
                if s.get("twenty",{}).get("world_raid"):damage=__import__("damage_falloff").damage(damage,row["progress"],reach(s,row["verb"]))
                if damage:sc.human_hit(w,s,cid,target,"normal",1,direct_damage=damage)
                hit=True
            elif h["beast_hp"]>0 and s.get("beast") is not None and tuple(s["beast"])==q and sc.beast_present(w):
                dmg=combat_core.beast_damage(w,h,cid,row["damage"],kind="beast_strike")
                if s.get("terrain_v2"):
                    # Fictional investigation cue: only a nearby disturbance, never the exact hidden shooter.
                    dx,dy=row["facing"];size=sc.dimensions(s)
                    cue=(max(0,min(size[0]-1,q[0]-dx*12)),max(0,min(size[1]-1,q[1]-dy*12)))
                    s["beast_alert"]={"tile":list(cue),"until":s["tick"]+100}
                sc.flash(s,"beast",f"-{dmg}")
                if h["beast_hp"]<=0:
                    s["swing"]=None;s["target"]=None;s["locks"].clear()
                    for oid in h.get("beast_drops",[]):
                        if oid in w.objects:w.objects[oid]["tile"]=list(q)
                hit=True
            if hit:
                stats=s.setdefault("shot_stats",{}).setdefault(cid,{"shots":0,"hits":0,"miss_streak":0});stats["hits"]+=int(not row.get("hit_any"));stats["miss_streak"]=0;row["hit_any"]=True
                sc.technique_practice(w,s,cid,row["verb"]);c=w.characters[cid]
                c.skills["archery"]=min(100,c.skills.get("archery",0)+practice_gain(c,"archery",1))
                fx.emit(s,"hit",target or "beast",origin=list(q))
                fx.emit(s,"arrow_hit",cid,origin=list(q),target=target or "beast")
                if row.get("concealed_opening"):fx.emit(s,"concealed_hit",cid,origin=list(q))
                if row.get("commit_name"):fx.emit(s,"commit_hit",cid,origin=list(q),mode=row.get("commit_mode"),name=row["commit_name"])
                w.life_events.append({"type":"arrow_hit","actor":cid,"target":target or "beast","minute":w.minute})
                if row.get("penetration",0)>0 and row["left"]>0:
                    row["penetration"]-=1;row["damage"]=max(1,round(row["damage"]*.6));hit=False
                    continue
                break
        if not hit and row["left"]>0:remaining.append(row)
        elif not hit and not row.get("hit_any"):
            stats=s.setdefault("shot_stats",{}).setdefault(cid,{"shots":0,"hits":0,"miss_streak":0});stats["miss_streak"]+=1
    s["projectiles"]=remaining
