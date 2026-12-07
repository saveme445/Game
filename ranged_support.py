"""Finite fictional sigil support. Delayed non-damaging zone with visible warning."""
import arena_grid as grid
def init(s,cid):
    s.setdefault("support_charges",{})[cid]=3
def place(w,s,cid):
    import spatial_combat as sc,ranged_combat as r,battle_terrain as bt
    if not s.get("range_v2") or cid not in s["positions"] or not r.equipped(w,s,cid) or sc.busy(s,cid):return False
    c=w.characters[cid];t=s["tick"]
    if c.stamina<8 or s.get("support_charges",{}).get(cid,0)<=0:return False
    if any(z["actor"]==cid for z in s.get("support_zones",[])):return False
    # A game-only sigil placed at a visible target's current tile, not a damaging projectile.
    p=s["positions"][cid]
    targets=[q for k,q in s["positions"].items() if k!=cid and w.characters[k].hp>0 and (s["teams"].get(k)!=s["teams"].get(cid) if s.get("teams") else s["hostile"].get(k)==cid)]
    if s.get("beast") is not None and sc.beast_present(w) and w.settlement["hunt"]["beast_hp"]>0:targets.append(s["beast"])
    targets=[q for q in targets if grid.distance(p,q)<=30 and bt.visible(s,p,q,c.effective("VIS"))]
    if s.get("duel_field"):
        import duel_field
        targets=[q for q in targets if not any(pos==q and k!=cid and duel_field.hidden(w,s,k,cid) for k,pos in s["positions"].items())]
    if not targets:return False
    q=min(targets,key=lambda q:grid.distance(p,q))
    c.stamina-=8;s["support_charges"][cid]-=1;s["ready"][cid]=t+12
    s.setdefault("support_zones",[]).append({"actor":cid,"tile":list(q),"radius":2,"arm":t+8,"until":t+48,"affected":[]})
    w.life_events.append({"type":"sigil_placed","actor":cid,"minute":w.minute})
    return True
def tick(w,s):
    t=s["tick"];keep=[]
    for zone in s.get("support_zones",[]):
        if t>=zone["until"]:continue
        keep.append(zone)
        if t<zone["arm"]:continue
        positions=dict(s["positions"])
        if s.get("beast") is not None and w.settlement["hunt"]["beast_hp"]>0:positions["beast"]=s["beast"]
        for cid,p in positions.items():
            if cid==zone["actor"] or cid in zone["affected"] or grid.distance(p,zone["tile"])>zone["radius"]:continue
            zone["affected"].append(cid);s["move_ready"][cid]=max(s["move_ready"].get(cid,0),t+10)
            w.life_events.append({"type":"sigil_control","actor":zone["actor"],"target":cid,"minute":w.minute})
    s["support_zones"]=keep
def augment(v,lanes,note):
    if not v.get("range_v2") or v.get("build",{}).get("kit")!="bow" or v.get("support_charges",0)<=0 or not v["stage"].startswith("可行動"):return lanes,note
    if v.get("support_active") or v["stamina"]<8:return lanes,note
    p=next((x["tile"] for x in v["people"] if x["id"]==v["actor"]),None)
    if p is None:return lanes,note
    targets=[x["tile"] for x in v["people"] if x["hostile"] and x["hp"]>0]
    if v.get("beast") is not None and v["beast_hp"]>0:targets.append(v["beast"])
    if not targets:return lanes,note
    d=min(grid.distance(p,q) for q in targets)
    if 10<=d<=30 and (v.get("shot_stats",{}).get("miss_streak",0)>=2 or d<=16):
        return {"operation":[{"action":"move_intent","direction":[0,0]}],"combat":[{"action":"binding_sigil"}],"magic":[]},"束域符印"
    return lanes,note
