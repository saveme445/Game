"""Deterministic tactical player. Emits ordinary client actions from public snapshots.
No hidden stats, no direct writes to HP, resource pools, positions or cooldowns."""
DIRS=((1,0),(-1,0),(0,1),(0,-1))
def distance(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def direction(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    return (1 if dx>0 else -1,0) if abs(dx)>=abs(dy) else (0,1 if dy>0 else -1)
def decide(v,style="mixed"):
    actor=v["actor"];hero=next((x for x in v["people"] if x["id"]==actor),None)
    if not hero or v["hp"]<=0:return [],"戰鬥結束：角色死亡"
    p=tuple(hero["tile"]);targets=[]
    if v["beast_hp"]>0 and v["beast"] is not None:targets.append(tuple(v["beast"]))
    targets.extend(tuple(x["tile"]) for x in v["people"] if x["hostile"] and x["hp"]>0)
    if not targets:return [{"action":"move_intent","direction":[0,0]}],"戰鬥結束：沒有敵對目標"
    target=min(targets,key=lambda q:distance(p,q));d=distance(p,target);face=direction(p,target)
    blocked={tuple(q) for q in v["terrain"]}|{tuple(x["tile"]) for x in v["people"] if x["id"]!=actor}|set(targets)
    danger=set(tuple(x) for x in (v.get("swing") or {}).get("cells",[]))
    for other in v["people"]:
        a=other.get("pending")
        if not other["hostile"] or not a:continue
        o=other["tile"];dx,dy=a["facing"]
        for i in range(1,a["reach"]+1):
            q=(o[0]+i*dx,o[1]+i*dy);danger.add(q)
            if a["wide"]:danger.update(((q[0]+dy,q[1]-dx),(q[0]-dy,q[1]+dx)))
    opts=[((p[0]+dx,p[1]+dy),(dx,dy)) for dx,dy in DIRS if 0<=p[0]+dx<30 and 0<=p[1]+dy<18 and (p[0]+dx,p[1]+dy) not in blocked]
    def move(q):return {"action":"move_intent","direction":list(q)}
    stop=move((0,0));aim={"action":"aim","direction":list(face)}
    if p in danger:
        safe=[x for x in opts if x[0] not in danger]
        if safe:return [move(max(safe,key=lambda x:distance(x[0],target))[1])],"離開敵方預告攻擊範圍"
        return [stop,aim,{"action":"guard"}],"無退路，面向敵人防禦"
    if v["cast"] is not None:return [stop],"維持詠唱"
    ready=v["stage"].startswith("可行動")
    if not ready:return [stop],"等待攻擊恢復"
    mana=v["mana"];stamina=v["stamina"];aligned=p[0]==target[0] or p[1]==target[1]
    if style=="mixed" and not v["magic_queue"]:
        if v["hp"]<65 and mana>=12:return [stop,{"action":"magic","spell":"mend"}],"生命偏低，使用治癒"
        if mana>=14 and aligned and 2<=d<=4 and v["tick"]%3!=0:return [stop,aim,{"action":"magic_fusion","spell":"frost_lance"}],"敵人在直線內，霜燼貫槍"
        if mana>=9 and aligned and 2<=d<=5:return [stop,aim,{"action":"magic","spell":"ember"}],"敵人在射程內，火矢"
        if d<=1 and mana>=6 and not v["effects"].get("ward"):return [stop,aim,{"action":"magic","spell":"ward"}],"近身前建立屏障"
    if stamina<10:return [stop],"保留體力，等待恢復"
    if d<=1:return [stop,aim,{"action":"hunt_strike"}],"近身普通攻擊"
    if opts:
        safe=[x for x in opts if x[0] not in danger] or opts
        q=min(safe,key=lambda x:distance(x[0],target))
        return [move(q[1])],"接近敵人"
    return [stop],"尋找可行路線"
