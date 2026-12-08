"""Fictional arena concealment and sigil snares; scoped to the expanded duel fixture."""
from collections import Counter
import arena_grid as grid

def hidden(w,s,cid,observer,ignore_pending=False):
    import spatial_combat as sc
    if cid not in s.get("sniper_actors",[]) or not s.get("range_v2") or cid not in s["positions"] or observer not in s["positions"]:return False
    p=s["positions"][cid];q=s["positions"][observer];t=s["tick"]
    import shadow_ultimate as su
    if su.marked(s,observer,cid):return False
    if sc.distance(p,q)<=__import__("combat_stats").detection_radius(w.characters[cid],w.characters[observer]) or t<s.get("revealed_until",{}).get(cid,0) or (cid in s["pending"] and not ignore_pending):return False
    # Cover is a game mechanic, not a real-world visibility simulation.
    cover=any(sc.distance(p,b)<=2 for b in sc.terrain(w))
    return su.active(s,cid) or (cover and t-s.get("moved_at",{}).get(cid,-100)>=3)

def percept(w,s,cid,v):
    memory=s.setdefault("last_seen",{}).setdefault(cid,{})
    removed=set()
    for row in v["people"]:
        other=row["id"]
        if other==cid:continue
        if hidden(w,s,other,cid):removed.add(other)
        elif not s.get("terrain_v2"):memory[other]=list(row["tile"])
    v["people"]=[row for row in v["people"] if row["id"] not in removed]
    v["attack_preview"]=[r for r in v["attack_preview"] if r["actor"] not in removed]
    v["visual_events"]=[r for r in v["visual_events"] if r["actor"] not in removed]
    v["last_seen"]={k:p for k,p in memory.items() if k in removed}
    v["hidden"]=s["tick"]<s.get("conceal_until",{}).get(cid,0) or (s["tick"]>=s.get("revealed_until",{}).get(cid,0) and s["tick"]-s.get("moved_at",{}).get(cid,-100)>=3 and any(grid.distance(s["positions"][cid],q)<=2 for q in __import__("spatial_combat").terrain(w)))
    v["conceal_ready"]=s["tick"]>=max(s.get("conceal_ready",{}).get(cid,0),s.get("revealed_until",{}).get(cid,0))
    v["shadow_active"]=bool(__import__("shadow_ultimate").active(s,cid))
    v["trap_charges"]=s.get("trap_charges",{}).get(cid,0)
    v["traps"]=[r.copy() for r in s.get("traps",[]) if r["actor"]==cid or grid.distance(r["tile"],s["positions"][cid])<=2]
    return v

def place(w,s,cid):
    import spatial_combat as sc
    c=w.characters[cid];t=s["tick"]
    if not s.get("duel_field") or cid not in s["positions"] or sc.busy(s,cid) or c.stamina<6 or s.get("trap_charges",{}).get(cid,0)<=0:return False
    p=s["positions"][cid][:]
    if any(r["tile"]==p for r in s.get("traps",[])):return False
    c.stamina-=6;s["trap_charges"][cid]-=1;s["ready"][cid]=t+5
    s.setdefault("traps",[]).append({"actor":cid,"tile":p,"arm":t+8,"until":t+300})
    w.life_events.append({"type":"snare_placed","actor":cid,"minute":w.minute})
    return True

def tick(w,s):
    t=s["tick"];keep=[]
    for r in s.get("traps",[]):
        if r["until"]<=t:continue
        target=next((k for k,p in s["positions"].items() if k!=r["actor"] and p==r["tile"] and w.characters[k].hp>0 and t>=r["arm"]),None)
        if target:
            s["move_ready"][target]=max(s["move_ready"].get(target,0),t+12)
            w.life_events.append({"type":"snare_trigger","actor":r["actor"],"target":target,"minute":w.minute})
        else:keep.append(r)
    s["traps"]=keep

def search(v):
    p=tuple(next(r["tile"] for r in v["people"] if r["id"]==v["actor"]))
    known=list(v.get("last_seen",{}).values())
    width,height=v["arena_size"]
    if known and grid.distance(p,known[0])>1:q=known[0]
    else:
        points=((width//2,height//2),(width//2-40,height//2),(width//2+40,height//2),(width//2,height//2-30),(width//2,height//2+30))
        q=points[(v["tick"]//100)%len(points)]
    n=grid.step(p,q,set(map(tuple,v["terrain"])),(width,height),limit=1024)
    op=[{"action":"move_intent","direction":[n[0]-p[0],n[1]-p[1]]}]
    if v.get("sniper"):
        face=__import__("lab_observer").direction(p,q) if known and grid.distance(p,q)>1 else grid.DIRS[(v["tick"]//15)%4]
        op.insert(0,{"action":"aim","direction":list(face)})
    return {"operation":op,"magic":[],"combat":[]},"搜尋最後可見位置"

def augment(v,lanes,note):
    hero=next((x for x in v["people"] if x["id"]==v["actor"]),None)
    if not hero:return lanes,note
    targets=[x for x in v["people"] if x["hostile"] and x["hp"]>0]
    if v.get("beast") is not None and v.get("beast_hp",0)>0:targets.append({"tile":v["beast"],"id":"beast"})
    if v.get("special"):return lanes,note
    if v.get("sniper") and v.get("range_v2") and targets and (v.get("shadow_active") or v.get("commit_status",{}).get("count",0)>=5):
        p=hero["tile"];q=min(targets,key=lambda x:grid.distance(p,x["tile"]))["tile"]
        if grid.distance(p,q)<70:
            opts=[(p[0]+dx,p[1]+dy) for dx,dy in grid.DIRS if grid.legal((p[0]+dx,p[1]+dy),set(map(tuple,v["terrain"])),tuple(v["arena_size"]))]
            if opts:
                n=max(opts,key=lambda x:grid.distance(x,q))
                return {"operation":[{"action":"aim","direction":list(__import__("lab_observer").direction(p,q))},{"action":"move_intent","direction":[n[0]-p[0],n[1]-p[1]],"sprint":True}],"magic":[],"combat":[]},"伏影高速拉距"
    if v.get("sniper") and v.get("commit_status",{}).get("count",0)>=5 and v.get("commit_status",{}).get("charge",0)<300:
        # Avoid walking blindly toward old sightings while charging. No live position lookup.
        op=[{"action":"move_intent","direction":[0,0]}]
        if targets:op.insert(0,{"action":"aim","direction":list(__import__("lab_observer").direction(hero["tile"],min(targets,key=lambda x:grid.distance(hero["tile"],x["tile"]))["tile"]))})
        else:op.insert(0,{"action":"aim","direction":list(grid.DIRS[(v["tick"]//15)%4])})
        return {"operation":op,"magic":[],"combat":[]},"斷界極光：遠距蓄勢"
    if not targets and v.get("range_v2"):return search(v)
    if not targets:return lanes,note
    p=hero["tile"];q=min(targets,key=lambda x:grid.distance(p,x["tile"]))["tile"];d=grid.distance(p,q)
    if v.get("trap_charges",0)>0 and 3<=d<=9 and v["stage"].startswith("可行動") and v["stamina"]>=6 and not any(x["tile"]==p for x in v.get("traps",[])):
        # Lure: set a temporary game snare, then resume the ranged retreat policy.
        if v.get("build",{}).get("kit")=="bow" or v["tick"]>=80:
            return {"operation":[{"action":"move_intent","direction":[0,0]}],"magic":[],"combat":[{"action":"place_snare"}]},"布置束縛陷阱"
    if v.get("sniper") and v.get("conceal_ready") and d>=11 and not v.get("hidden") and v["stage"].startswith("可行動") and v["stamina"]>=12:
        return {"operation":[{"action":"move_intent","direction":[0,0]}],"magic":[],"combat":[{"action":"conceal"}]},"伏影準備"
    if v.get("sniper") and v.get("range_v2") and not hero.get("pending") and d>15 and not v.get("hidden") and not lanes["combat"]:
        cover=set(map(tuple,v["terrain"]));width,height=v["arena_size"]
        options=[(p[0]+dx,p[1]+dy) for dx,dy in grid.DIRS if grid.legal((p[0]+dx,p[1]+dy),cover|{tuple(q)},(width,height))]
        if options:
            n=min(options,key=lambda a:(min((grid.distance(a,b) for b in cover),default=999),-grid.distance(a,q)))
            if cover and min(grid.distance(n,b) for b in cover)<min(grid.distance(p,b) for b in cover):
                return {"operation":[{"action":"move_intent","direction":[n[0]-p[0],n[1]-p[1]]}],"magic":[],"combat":[]},"尋找遮蔽"
    return lanes,note

def conceal(w,s,cid):
    import spatial_combat as sc
    if cid not in s.get("sniper_actors",[]) or cid not in s["positions"] or not s.get("range_v2") or sc.busy(s,cid):return False
    t=s["tick"];c=w.characters[cid]
    if t<s.get("conceal_ready",{}).get(cid,0) or t<s.get("revealed_until",{}).get(cid,0) or c.stamina<12:return False
    if c.effective("AGI")<40 or c.effective("DEX")<40:return False
    c.stamina-=12;s["ready"][cid]=t+6
    s.setdefault("conceal_until",{})[cid]=t+70;s.setdefault("conceal_ready",{})[cid]=t+160
    # No invisibility during movement, nearby detection, pending attack or reveal interval.
    return True
