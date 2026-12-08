"""Fictional arena ability; no shared vision or faction immunity."""
import math
import arena_grid as grid,battle_terrain as bt
BREAKS=5
SAFE_DISTANCE=60
CHARGE_TICKS=300
REACH=220
FRACTION=.60
REVEAL_TICKS=100
def active(s,cid):
    return s.get("range_v2") and cid in s.get("sniper_actors",[]) and s["tick"]<s.get("conceal_until",{}).get(cid,0)
def marked(s,observer,source):
    r=s.get("laser_pursuit",{}).get(observer,{})
    return r.get("source")==source and s["tick"]<r.get("until",0)
def break_on_hit(w,s,cid,attacker,damage):
    if damage<=0 or not active(s,cid):return False
    s["conceal_until"].pop(cid,None)
    s.setdefault("revealed_until",{})[cid]=s["tick"]+30
    hostile=attacker=="beast" or (attacker!=cid and (not s.get("teams") or s["teams"].get(attacker)!=s["teams"].get(cid)))
    if hostile:__import__("special_commitment").credit(s,cid,"shadow_break")
    __import__("combat_presentation").emit(s,"shadow_break",cid,origin=list(s["positions"][cid]),credited=hostile)
    return True
def distant(w,s,cid):
    if cid not in s["positions"]:return False
    p=s["positions"][cid];teams=s.get("teams",{})
    targets=[q for k,q in s["positions"].items() if k!=cid and w.characters[k].hp>0 and (not teams or teams.get(k)!=teams.get(cid))]
    if s.get("beast") is not None and w.settlement["hunt"]["beast_hp"]>0:targets.append(s["beast"])
    return bool(targets) and all(math.dist(p,q)>=SAFE_DISTANCE for q in targets)
def charge(s,cid):return s.get("shadow_charge",{}).get(cid,0)
def tick(w,s):
    for cid in s.get("sniper_actors",[]):
        n=s.get("commit_credit",{}).get(cid,{}).get("shadow_break",0)
        committed=s.get("special_attempt",{}).get(cid,{}).get("weapon")=="laser" or s["pending"].get(cid,{}).get("laser")
        value=min(CHARGE_TICKS,charge(s,cid)+1) if (n>=BREAKS or committed) and distant(w,s,cid) and w.characters[cid].hp>0 else 0
        s.setdefault("shadow_charge",{})[cid]=value
def cells(s,origin,face):
    x,y=origin;dx,dy=face
    return {(x+dx*i-dy*j,y+dy*i+dx*j) for i in range(1,REACH+1) for j in (-1,0,1) if grid.legal((x+dx*i-dy*j,y+dy*i+dx*j),set(),grid.dimensions(s))}
def cut_terrain(s,area):
    if not s.get("terrain_v2"):return 0
    heights={p:bt.elevation(s,p) for p in area};objects=s["terrain_objects"];destroyed=0
    for p in area:
        key=bt.key(p)
        if key in objects:del objects[key];destroyed+=1
        if heights[p]:s["terrain_delta"][key]=s["terrain_delta"].get(key,0)-max(1,math.ceil(heights[p]/2))
        s["terrain_debris"][key]="scorched";s["terrain_damage"].pop(key,None)
    s["arena_terrain"]=[p for p in s["arena_terrain"] if tuple(p) not in area]
    s["terrain_rev"]+=1;bt.invalidate(s)
    return destroyed
def resolve(w,s,cid,p):
    import spatial_combat as sc,combat_core
    if not distant(w,s,cid) or charge(s,cid)<CHARGE_TICKS:
        sc.presentation.emit(s,"commit_fail",cid,origin=list(s["positions"][cid]));return False
    origin=s["positions"][cid];area=cells(s,origin,p["facing"])
    s.get("conceal_until",{}).pop(cid,None);s.setdefault("revealed_until",{})[cid]=s["tick"]+REVEAL_TICKS
    destroyed=cut_terrain(s,area);victims=[]
    for other,pos in list(s["positions"].items()):
        if other==cid or tuple(pos) not in area or w.characters[other].hp<=0:continue
        before=w.characters[other].hp
        sc.human_hit(w,s,cid,other,"normal",1,direct_damage=round(w.characters[other].max_hp*FRACTION),true_damage=True)
        if w.characters[other].hp<before:
            s.setdefault("laser_pursuit",{})[other]={"source":cid,"until":s["tick"]+REVEAL_TICKS};victims.append(other)
            sc.presentation.emit(s,"commit_hit",cid,origin=list(pos),mode=p.get("commit_mode"),name=p.get("commit_name"))
    h=w.settlement["hunt"]
    if s.get("beast") is not None and h["beast_hp"]>0 and tuple(s["beast"]) in area:
        cap=__import__("arena_monsters").profile(s)["hp"]
        dealt=combat_core.beast_damage(w,h,cid,round(cap*FRACTION),kind="magic_strike")
        sc.flash(s,"beast",f"-{dealt}");s["beast_alert"]={"tile":list(origin),"until":s["tick"]+REVEAL_TICKS};s["beast_laser_pursuit"]={"source":cid,"until":s["tick"]+REVEAL_TICKS};victims.append("beast")
        if h["beast_hp"]<=0:
            s["swing"]=None;s["target"]=None;s["locks"].clear()
            for oid in h.get("beast_drops",[]):w.objects[oid]["tile"]=list(s["beast"])
            w.sync()
    sc.presentation.emit(s,"shadow_laser",cid,origin=list(origin),facing=p["facing"],reach=REACH,width=3,cells=[list(q) for q in sorted(area)],victims=len(victims),destroyed=destroyed)
    s.setdefault("shadow_charge",{})[cid]=0
    return bool(victims)
