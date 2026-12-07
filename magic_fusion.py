"""Certified emergent recipes. New shared outputs, not two legacy spells.
Game-unit abstractions: no claim of actual fluid/thermal simulation."""
import magic_ring
RECIPES={
 "frost_lance":{"name":"霜燼貫槍","nodes":["fire_source","compress","reshape","energy_transfer","heat_extract","water_control","phase_change","magic_circle"],"mana":14,"ticks":14,"focus":48,"hands":True,"detail":"熱束削弱正面格擋與護甲，命中同一存活目標後凝冰固定腳部1.8秒。落空無冰縛。"},
 "mist":{"name":"白霧帷幕","nodes":["fire_source","water_control","energy_transfer","heat_extract","gas_flow","magic_circle"],"mana":9,"ticks":10,"focus":32,"hands":False,"detail":"將凝結微滴散布到前方及鄰格，5秒內阻擋直線魔法尋靶。不是煙霧傷害；棘脊獵獸的直接威脅感知不受影響。"},
 "fire_fan":{"name":"風焰扇","nodes":["fire_source","gas_flow","pressure","reshape","magic_circle"],"mana":10,"ticks":11,"focus":40,"hands":True,"detail":"將同一熱量預算分散至前方扇區；多人命中會分攤傷害。"},
 "ice_floor":{"name":"凝霜地毯","nodes":["water_control","heat_extract","phase_change","gas_flow","reshape","magic_circle"],"mana":10,"ticks":12,"focus":35,"hands":True,"detail":"前方相連格位形成冰面，5秒內踏入者移動恢復延長；不直接傷害。"},
 "counter_shell":{"name":"逆響護殼","nodes":["force_field","sense","counter_field","dissipate","trigger","magic_circle"],"mana":12,"ticks":12,"focus":42,"hands":False,"detail":"單次防護遇到人物近身攻擊時，吸收部分衝量並延長攻擊者恢復；不是反射傷害。"}}
def profile(s,cid,key):
    import parallel_magic as m
    if not isinstance(key,str) or key not in RECIPES:return None
    spec=RECIPES[key]
    if not set(spec["nodes"])<=set(m.init(s)["known"].get(cid,[])):return None
    return dict(spec,ring=magic_ring.layout(spec["nodes"]))
def options(s,cid):return [dict(profile(s,cid,k),id=k) for k in RECIPES if profile(s,cid,k)]
def fields(s):return s.setdefault("fusion_fields",{})
def loc(s):return s.get("scene_location","laboratory")
def key_for(s,p,kind):return loc(s)+":"+str(p[0])+","+str(p[1])+":"+kind
def active(s,p,kind):
    row=fields(s).get(key_for(s,p,kind))
    return bool(row and row["until"]>s["tick"])
def expire(s):
    for k,row in list(fields(s).items()):
        if row["until"]<=s["tick"]:del fields(s)[k]
def view(s):return [r for k,r in fields(s).items() if k.startswith(loc(s)+":") and r["until"]>s["tick"]]
def zone_cells(w,s,cid):
    import spatial_combat as sc
    x,y=s["positions"][cid];dx,dy=s["facing"].get(cid,[1,0]);blocked=sc.terrain(w)
    cells=set()
    for dist in (1,2):
        center=(x+dx*dist,y+dy*dist)
        if not sc.legal(center,blocked):break
        cells.add(center)
        for sign in (-1,1):
            p=(center[0]+sign*dy,center[1]-sign*dx)
            if sc.legal(p,blocked):cells.add(p)
    return cells
def zone(w,s,cid,kind,extension=0):
    cells=zone_cells(w,s,cid)
    if kind=="fire":return cells
    for p in cells:
        fields(s)[key_for(s,p,kind)]={"tile":list(p),"kind":kind,"until":s["tick"]+50+extension}
    return bool(cells)
def targets(w,s,cid,cells):
    import spatial_combat as sc
    out=[]
    if sc.beast_present(w) and w.settlement["hunt"]["beast_hp"]>0 and s["beast"] is not None and tuple(s["beast"]) in cells:out.append("beast")
    out.extend(k for k,p in s["positions"].items() if k!=cid and w.characters[k].hp>0 and tuple(p) in cells and s["tick"]>=s["dodge"].get(k,0))
    return out
def hit(w,s,cid,target,damage,pierce=False):
    import spatial_combat as sc,combat_core
    if target!="beast":
        sc.human_hit(w,s,cid,target,"normal",1,direct_damage=damage,pierce=pierce)
        return w.characters[target].hp>0
    h=w.settlement["hunt"]
    dealt=combat_core.beast_damage(w,h,cid,damage,kind="magic_strike")
    sc.flash(s,"beast",f"-{dealt}")
    if h["beast_hp"]<=0:
        s["swing"]=None;s["target"]=None;s["locks"].clear()
        for oid in h["beast_drops"]:w.objects[oid]["tile"]=list(s["beast"])
        w.sync()
        return False
    return True
def resolve(w,s,cid,k,power_nodes=0,duration_nodes=0):
    import spatial_combat as sc,parallel_magic as m
    if not profile(s,cid,k):return False
    if k in ("mist","ice_floor"):return zone(w,s,cid,"mist" if k=="mist" else "ice",10*duration_nodes)
    if k=="counter_shell":
        e=m.init(s)["effects"].setdefault(cid,{})
        e["ward"]=s["tick"]+50+10*duration_nodes;e["counter_shell"]=e["ward"]
        m.init(s).setdefault("effect_values",{}).setdefault(cid,{})["ward"]=.35
        return True
    power=(.5+w.characters[cid].effective("MANA_OUT")/100)*(1+.15*power_nodes)
    if k=="fire_fan":
        victims=targets(w,s,cid,zone(w,s,cid,"fire"))
        for target in victims:hit(w,s,cid,target,max(1,round(12*power/max(1,len(victims)))))
        return bool(victims)
    x,y=s["positions"][cid];dx,dy=s["facing"].get(cid,[1,0]);blocked=sc.terrain(w)
    for p in m.ray_cells(w,s,cid,4):
        victims=targets(w,s,cid,{p})
        if victims:
            target=victims[0]
            if hit(w,s,cid,target,max(1,round(11*power)),pierce=True):
                duration=18+3*duration_nodes
                if target=="beast" and s.get("lab_training"):
                    import arena_monsters
                    duration=max(1,round(duration*arena_monsters.profile(s).get("freeze_factor",1)))
                until=s["tick"]+duration
                s.setdefault("frozen_until",{})[target]=until
                s["move_ready"][target]=max(s["move_ready"].get(target,0),until)
                sc.flash(s,target,"霜燼・冰縛")
            return True
    return False
def frozen(s,cid):return s.get("frozen_until",{}).get(cid,0)>s["tick"]
def validate(s):
    data=s.get("fusion_fields",{})
    if not isinstance(data,dict) or len(data)>2160:raise ValueError("invalid fusion fields")
    for k,r in data.items():
        if not isinstance(k,str) or not isinstance(r,dict) or set(r)!={"tile","kind","until"} or r["kind"] not in ("ice","mist") or type(r["until"]) is not int or r["until"]<0:raise ValueError("invalid fusion field")
        p=r["tile"]
        if not isinstance(p,list) or len(p)!=2 or any(type(v) is not int for v in p) or not (0<=p[0]<30 and 0<=p[1]<18) or not k.endswith(":"+str(p[0])+","+str(p[1])+":"+r["kind"]):raise ValueError("invalid field tile")
    timers=s.get("frozen_until",{})
    if not isinstance(timers,dict) or any(not isinstance(k,str) or type(v) is not int or v<0 for k,v in timers.items()):raise ValueError("invalid freeze timer")
