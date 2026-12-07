"""Lab arrows: finite carried objects, fixed heading, travel and first collision."""
SPECS={"bow_shot":(2,4,9,9,.95),"bow_power":(6,9,17,12,1.55),"bow_quick":(3,2,7,6,.7)}
LONG={"bow_shot":60,"bow_power":100,"bow_quick":25,"sniper_shot":140}
SPECS["sniper_shot"]=(12,18,32,16,3.8)
def reach(s,verb):return LONG[verb] if s.get("range_v2") else SPECS[verb][3]
def equipped(w,s,cid):
    import equipment_model as gear
    o=gear.object_for(w,s,cid,"weapon")
    return bool(o and o["kind"]=="bow")
def ammo(w,cid):
    return sorted(oid for oid,o in w.objects.items() if o["owner"]==cid and o["state"]=="carried" and o["kind"]=="arrow")
def reach_at(s,cid,p):
    base=p["reach"]
    if not s.get("terrain_v2"):return base
    import battle_terrain as bt
    return bt.range_at_height(base,bt.elevation(s,s["positions"][cid]))

def ray(w,s,cid,p):
    import spatial_combat as sc
    x,y=s["positions"][cid];dx,dy=p["facing"];blocked=sc.terrain(w);result=[]
    for i in range(1,reach_at(s,cid,p)+1):
        q=(x+i*dx,y+i*dy)
        if not sc.legal(q,blocked,sc.dimensions(s)):break
        if s.get("terrain_v2"):
            import battle_terrain as bt
            if bt.elevation(s,q)>bt.elevation(s,(x,y))+2:break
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
    s.setdefault("revealed_until",{})[cid]=s["tick"]+30
    power=max(1,round((.16*c.effective("DEX")+.035*c.effective("STR")+.04*c.skills.get("archery",0))*p["power"]*magic.on_hit(s,cid)))
    if p.get("concealed_opening"):power=round(power*1.6)
    row={"id":oid,"actor":cid,"tile":list(s["positions"][cid]),"facing":list(p["facing"]),"left":reach_at(s,cid,p),"start_height":__import__("battle_terrain").elevation(s,s["positions"][cid]),"damage":power,"verb":p["verb"]}
    s.setdefault("projectiles",[]).append(row)
    fx.emit(s,"arrow_release",cid,origin=row["tile"][:],facing=row["facing"],verb=p["verb"])
    w.life_events.append({"type":"arrow_release","actor":cid,"verb":p["verb"],"minute":w.minute})
    return True
def tick(w,s):
    import spatial_combat as sc,combat_core,combat_presentation as fx
    from skill_model import practice_gain
    h=w.settlement["hunt"];blocked=sc.terrain(w);remaining=[]
    for row in s.get("projectiles",[]):
        cid=row["actor"];hit=False
        # The existing damage API needs the shooter's position; discard if absent.
        if cid not in s["positions"]:continue
        for _ in range(8 if s.get("range_v2") else 2):
            if row["left"]<=0:break
            q=tuple(a+b for a,b in zip(row["tile"],row["facing"]))
            if not sc.legal(q,blocked,sc.dimensions(s)):row["left"]=0;break
            if s.get("terrain_v2") and __import__("battle_terrain").elevation(s,q)>row.get("start_height",0)+2:row["left"]=0;break
            row["tile"]=list(q);row["left"]-=1
            target=next((k for k,p in s["positions"].items() if k!=cid and tuple(p)==q and w.characters[k].hp>0),None)
            if target:
                if s["tick"]<s["dodge"].get(target,0):
                    if s.get("lab_flow"):
                        import physical_techniques as tech
                        tech.recover(w.characters[target],8)
                    continue
                sc.human_hit(w,s,cid,target,"normal",1,direct_damage=row["damage"])
                hit=True
            elif h["beast_hp"]>0 and s.get("beast") is not None and tuple(s["beast"])==q and sc.beast_present(w):
                dmg=combat_core.beast_damage(w,h,cid,row["damage"],kind="beast_strike")
                sc.flash(s,"beast",f"-{dmg}")
                if h["beast_hp"]<=0:
                    s["swing"]=None;s["target"]=None;s["locks"].clear()
                    for oid in h.get("beast_drops",[]):
                        if oid in w.objects:w.objects[oid]["tile"]=list(q)
                hit=True
            if hit:
                sc.technique_practice(w,s,cid,row["verb"]);c=w.characters[cid]
                c.skills["archery"]=min(100,c.skills.get("archery",0)+practice_gain(c,"archery",1))
                fx.emit(s,"hit",target or "beast",origin=list(q))
                w.life_events.append({"type":"arrow_hit","actor":cid,"target":target or "beast","minute":w.minute})
                break
        if not hit and row["left"]>0:remaining.append(row)
    s["projectiles"]=remaining
