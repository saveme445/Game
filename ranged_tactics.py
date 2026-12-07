"""Ranged-only controller: baseline fixed distance, role policy predicts approach."""
from lab_observer import distance,direction,clear_ray,DIRS
from collections import deque
def plan(v,advanced=False):
    lanes={"operation":[],"combat":[],"magic":[]}
    hero=next((x for x in v["people"] if x["id"]==v["actor"]),None)
    if not hero or v["hp"]<=0:return lanes,"戰鬥結束"
    p=tuple(hero["tile"]);targets=[tuple(x["tile"]) for x in v["people"] if x["hostile"] and x["hp"]>0]
    if v["beast_hp"]>0 and v["beast"] is not None:targets.append(tuple(v["beast"]))
    if not targets:return lanes,"戰鬥結束"
    q=min(targets,key=lambda x:distance(p,x));d=distance(p,q)
    blocked=set(map(tuple,v["terrain"]))|{tuple(x["tile"]) for x in v["people"] if x["id"]!=v["actor"]}|set(targets)
    danger=set(map(tuple,(v.get("swing") or {}).get("cells",[])))
    for r in v["attack_preview"]:
        if r["actor"]!=v["actor"]:danger.update(map(tuple,r["cells"]))
    long=v.get("range_v2",False);sniper=v.get("sniper",False)
    safety=30 if long and sniper else 10 if long else 3
    # Incoming projectiles are observable, not omniscient future decisions.
    for a in v.get("projectiles",[]):
        if a["actor"]!=v["actor"]:
            x,y=a["tile"];dx,dy=a["facing"]
            danger.update((x+i*dx,y+i*dy) for i in range(1,min(__import__("ranged_combat").flight_steps({"range_v2":long},a["verb"]),a["left"])+1))
    width,height=v.get("arena_size",(30,18))
    def legal(n):return 0<=n[0]<width and 0<=n[1]<height and n not in blocked
    opts=[((p[0]+dx,p[1]+dy),(dx,dy)) for dx,dy in DIRS if legal((p[0]+dx,p[1]+dy))]
    safe=[o for o in opts if o[0] not in danger]
    def motion(step):lanes["operation"]=[{"action":"aim","direction":list(direction(p,q))},{"action":"move_intent","direction":list(step),"sprint":bool(sniper and d<=safety+8 and v["stamina"]>=15)}]
    motion((0,0));ready=v["stage"].startswith("可行動")
    if hero.get("pending"):return lanes,"拉弓中：不可移動"
    if p in danger or d<=safety or v.get("ammo",0)<=0:
        if safe:
            _,step=max(safe,key=lambda o:(distance(o[0],q),min(o[0][0],width-1-o[0][0],o[0][1],height-1-o[0][1])))
            motion(step)
            if advanced and ready and p in danger and v["stamina"]>=4:lanes["combat"]=[{"action":"hunt_evade","direction":list(step)}]
        elif ready and v["stamina"]>=2:lanes["combat"]=[{"action":"guard"}]
        return lanes,"箭矢不足：撤離" if not v.get("ammo") else "維持安全距離"
    normal=60 if long else 9;power=100 if long else 12;quick=25 if long else 6;precision=140 if long else 16
    ray=clear_ray(p,q,blocked)
    if ready and ray:
        verb="bow_shot" if d<=normal else None
        if sniper and 4<=d<=precision and v["stamina"]>=12:
            if v.get("shot_stats",{}).get("miss_streak",0)>=2 and d<=power:verb="bow_power" if d>normal else "bow_shot"
            else:verb="sniper_shot"
        if advanced and not sniper:
            if 4<=d<=quick and v["stamina"]>=3:verb="bow_quick"
            if normal<d<=power and v["stamina"]>=6:verb="bow_power"
        if verb and v["stamina"]>=2:lanes["combat"]=[{"action":verb}];return lanes,"遠程："+verb
    if not ready:
        if d<=safety+2 and safe:motion(max(safe,key=lambda o:distance(o[0],q))[1])
        return lanes,"射擊收招"
    # Seek a clear firing lane instead of approaching melee.
    todo=deque([(p,None)]);seen={p};reach=precision if sniper else power if advanced else normal
    if long:
        # Straight local alignment candidates instead of searching the entire map.
        target=(p[0],q[1]) if abs(p[1]-q[1])<=abs(p[0]-q[0]) else (q[0],p[1])
        if d>reach:target=q
        import arena_grid
        step=arena_grid.step(p,target,blocked|danger,(width,height),limit=512)
        if step!=p:motion((step[0]-p[0],step[1]-p[1]));return lanes,"遠程尋找射線"
    while todo and len(seen)<2048:
        n,first=todo.popleft()
        if first and (10 if long else 5)<=distance(n,q)<=reach and clear_ray(n,q,blocked):motion(first);return lanes,"尋找射線"
        for dx,dy in DIRS:
            k=(n[0]+dx,n[1]+dy)
            if k not in seen and legal(k) and k not in danger:seen.add(k);todo.append((k,first or (dx,dy)))
    if safe:motion(min(safe,key=lambda o:abs(distance(o[0],q)-7))[1])
    return lanes,"調整射程"
