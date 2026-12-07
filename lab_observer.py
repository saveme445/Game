"""Rule tactics from visible arena snapshots, no direct state mutation."""
from collections import deque
DIRS=((1,0),(-1,0),(0,1),(0,-1))
def distance(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def direction(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    return (1 if dx>0 else -1,0) if abs(dx)>=abs(dy) else (0,1 if dy>0 else -1)
def aligned(a,b):return a[0]==b[0] or a[1]==b[1]
def clear_ray(p,q,blocked):
    if not aligned(p,q):return False
    dx,dy=direction(p,q)
    return all((p[0]+i*dx,p[1]+i*dy) not in blocked for i in range(1,distance(p,q)))
def decide(v,style="mixed"):
    actor=v["actor"];hero=next((x for x in v["people"] if x["id"]==actor),None)
    if not hero or v["hp"]<=0:return [],"戰鬥結束：角色死亡"
    p=tuple(hero["tile"]);targets=[]
    if v["beast_hp"]>0 and v["beast"] is not None:targets.append(tuple(v["beast"]))
    targets.extend(tuple(x["tile"]) for x in v["people"] if x["hostile"] and x["hp"]>0)
    def move(d):return {"action":"move_intent","direction":list(d)}
    stop=move((0,0))
    if not targets:return [stop],"戰鬥結束：沒有敵對目標"
    target=min(targets,key=lambda q:distance(p,q));d=distance(p,target);face=direction(p,target)
    aim={"action":"aim","direction":list(face)}
    terrain={tuple(q) for q in v["terrain"]}
    blocked=terrain|{tuple(x["tile"]) for x in v["people"] if x["id"]!=actor}|set(targets)
    danger={tuple(x) for x in (v.get("swing") or {}).get("cells",[])}
    for row in v.get("attack_preview",[]):
        if row["actor"]!=actor:danger.update(tuple(x) for x in row["cells"])
    width,height=v.get("arena_size",(30,18))
    def legal(q):return 0<=q[0]<width and 0<=q[1]<height and q not in blocked
    opts=[((p[0]+dx,p[1]+dy),(dx,dy)) for dx,dy in DIRS if legal((p[0]+dx,p[1]+dy))]
    safe=[x for x in opts if x[0] not in danger]
    def retreat(note):
        if not safe:return [stop,aim,{"action":"guard"}],note+"；無退路，防禦"
        q,step=max(safe,key=lambda x:(distance(x[0],target),aligned(x[0],target),min(x[0][0],width-1-x[0][0],x[0][1],height-1-x[0][1])))
        return [aim,move(step)],note
    def path(goal):
        todo=deque([(p,None)]);seen={p}
        while todo and len(seen)<=4096:
            q,first=todo.popleft()
            if first is not None and goal(q):return first
            for dx,dy in DIRS:
                n=(q[0]+dx,q[1]+dy)
                if n not in seen and legal(n) and n not in danger:
                    seen.add(n);todo.append((n,first or (dx,dy)))
        return None
    mana=v["mana"];stamina=v["stamina"];cast=v["cast"]
    stats=v.get("build",{}).get("attributes",{})
    mixed=style=="mixed" and stats.get("MANA_CAP",70)>=45
    ray=clear_ray(p,target,blocked)
    if p in danger:return retreat("避開敵方預告格")
    if cast is not None:
        if d<=2:return retreat("詠唱中拉開距離")
        # Maintain aiming, but walk to a safer firing line when required.
        if not ray and cast["spell"] in ("ember","frost","frost_lance"):
            step=path(lambda q:2<=distance(q,target)<=4 and clear_ray(q,target,blocked))
            if step:return [aim,move(step)],"詠唱中調整射線"
        return [stop,aim],"維持有效射線／詠唱"
    ready=v["stage"].startswith("可行動")
    weapon=v.get("build",{}).get("kit","unarmed")
    reach=4 if weapon=="spear" else 2 if weapon in ("short_sword","greatsword","staff") else 1
    if not ready:
        if d<=reach+1 and not hero.get("pending"):return retreat("收招期間拉開距離")
        return [stop,aim],"等待出招結算"
    if not v.get("flow") and stamina<8 and d<=2:return retreat("體力偏低，拉開距離")
    if mixed and not v["magic_queue"]:
        if d<=2 and mana>=9:return retreat("避免貼身詠唱，拉開距離")
        if d>=3 and v["hp"]<65 and mana>=12:return [stop,{"action":"magic","spell":"mend"}],"安全距離治癒"
        if d>=3 and mana>=14 and ray and d<=4 and v.get("focus_capacity",85)>=48:return [stop,aim,{"action":"magic_fusion","spell":"frost_lance"}],"定向破防冰縛"
        if d>=3 and mana>=9 and ray and d<=5 and v.get("focus_capacity",85)>=32:return [stop,aim,{"action":"magic","spell":"ember"}],"射程內施展火矢"
        if mana>=9:
            step=path(lambda q:3<=distance(q,target)<=5 and clear_ray(q,target,blocked))
            if step:return [aim,move(step)],"尋找安全射線"
    if not v.get("flow") and stamina<8:return [stop],"回復體力"
    if ray and d<=reach:
        verb="long_thrust" if weapon=="spear" else "close_slash" if weapon=="dagger" else "great_cleave" if weapon=="greatsword" and stamina>=24 else "staff_circle" if weapon=="staff" and d==1 else "quick_cut" if stats.get("DEX",50)>=75 else "hunt_strike"
        return [stop,aim,{"action":verb}],"武器射程內反擊"
    if d==1:return [stop,aim,{"action":"hunt_strike"}],"近身反擊"
    step=path(lambda q:distance(q,target)<=reach and clear_ray(q,target,blocked))
    if step:return [move(step)],"繞行尋找武器攻擊位置"
    if safe:return [move(min(safe,key=lambda x:distance(x[0],target))[1])],"調整戰鬥位置"
    return [stop],"尋找可行路線"

def plan(v,style="mixed"):
    if v.get("build",{}).get("kit")=="bow":
        import ranged_tactics
        return ranged_tactics.plan(v)
    """Three independently refreshed intent lanes; engine still owns action legality.
    The existing navigation policy supplies a baseline; melee hybrid and emergency
    plans replace stale intentions, never append unbounded commands."""
    actions,note=decide(v,style)
    lanes={"operation":[],"combat":[],"magic":[]}
    for a in actions:
        lane="operation" if a["action"] in ("aim","move_intent") else "magic" if a["action"] in ("magic","magic_fusion") else "combat"
        lanes[lane].append(a)
    hero=next((x for x in v["people"] if x["id"]==v["actor"]),None)
    if not hero or v["hp"]<=0:return lanes,note
    p=tuple(hero["tile"])
    targets=[tuple(v["beast"])] if v["beast"] is not None and v["beast_hp"]>0 else []
    targets += [tuple(x["tile"]) for x in v["people"] if x["hostile"] and x["hp"]>0]
    if not targets:return lanes,note
    q=min(targets,key=lambda a:distance(p,a));d=distance(p,q);face=direction(p,q)
    danger={tuple(x) for x in (v.get("swing") or {}).get("cells",[])}
    for row in v.get("attack_preview",[]):
        if row["actor"]!=v["actor"]:danger.update(map(tuple,row["cells"]))
    if p in danger:
        lanes["magic"]=[]
        weapon=v.get("build",{}).get("kit")
        if weapon=="dagger" and v["mana"]>=8 and v.get("shadow_available",False) and v["stage"].startswith("可行動"):
            lanes["operation"]=[{"action":"move_intent","direction":[0,0]}]
            lanes["combat"]=[]
            lanes["magic"]=[{"action":"shadow_step"}]
            return lanes,"從預告格瞬身至背位"
        # A legal walk is preferred; a direction-specific dodge is chosen for imminent attacks.
        due=(v.get("swing") or {}).get("due",v["tick"]+5)
        move=next((a for a in lanes["operation"] if a["action"]=="move_intent" and a["direction"]!=[0,0]),None)
        if move and due-v["tick"]<=2 and v["stamina"]>=4 and v["stage"].startswith("可行動"):
            lanes["combat"]=[{"action":"hunt_evade","direction":move["direction"]}]
        return lanes,note
    stats=v.get("build",{}).get("attributes",{});weapon=v.get("build",{}).get("kit")
    hybrid=style=="mixed" and weapon in ("short_sword","spear","greatsword","dagger") and stats.get("MANA_CAP",70)>=45
    if not hybrid:return lanes,note
    # A hands-free enchantment/ward can overlap a real attack. Never try to
    # attack during a hand-bound cast; allow_physical checks focus as well.
    cast=v.get("cast");ready=v["stage"].startswith("可行動")
    if cast and cast["spell"] not in ("enchant","ward","vigor","focus","stride"):return lanes,note
    reach=4 if weapon=="spear" else 2 if weapon in ("short_sword","greatsword") else 1
    blocked=set(map(tuple,v["terrain"]))|set(targets)|{tuple(x["tile"]) for x in v["people"] if x["id"]!=v["actor"]}
    lanes["magic"]=[];lanes["combat"]=[]
    if not cast and not v["magic_queue"] and v["mana"]>=8 and v.get("focus_capacity",0)>=55 and not v["effects"].get("enchant") and d<=5:
        lanes["magic"]=[{"action":"magic","spell":"enchant"}]
    lanes["operation"]=[{"action":"aim","direction":list(face)},{"action":"move_intent","direction":[0,0]}]
    if d<=reach and clear_ray(p,q,blocked) and ready and (v.get("flow") or v["stamina"]>=16):
        verb={"short_sword":"hunt_strike","spear":"long_thrust","greatsword":"great_cleave","dagger":"close_slash"}[weapon]
        lanes["combat"]=[{"action":verb}]
    elif d>reach:
        width,height=v.get("arena_size",(30,18))
        opts=[((p[0]+dx,p[1]+dy),(dx,dy)) for dx,dy in DIRS if 0<=p[0]+dx<width and 0<=p[1]+dy<height and (p[0]+dx,p[1]+dy) not in blocked|danger]
        if opts:lanes["operation"][-1]["direction"]=list(min(opts,key=lambda a:distance(a[0],q))[1])
    return lanes,"魔武協調：移動／攻擊／詠唱"
