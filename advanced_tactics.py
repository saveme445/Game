"""Experimental candidate using ordinary commitment/magic commands."""
from lab_observer import distance,direction,clear_ray
def plan(v,lanes,note,style):
    actor=v["actor"];hero=next((x for x in v["people"] if x["id"]==actor),None)
    if not hero:return lanes,note
    p=tuple(hero["tile"]);targets=[tuple(x["tile"]) for x in v["people"] if x.get("hostile") and x["hp"]>0]
    if v.get("beast") is not None and v.get("beast_hp",0)>0:targets.append(tuple(v["beast"]))
    disciplined=v.get("tuning")=="disciplined"
    attempt=v.get("special");stop=[{"action":"move_intent","direction":[0,0]}]
    if attempt:
        i=attempt["index"];due=attempt["start"]+attempt.get("first",8)+attempt.get("step",10)*i
        lanes={"operation":stop,"magic":[],"combat":[]}
        if targets:lanes["operation"].insert(0,{"action":"aim","direction":list(direction(p,min(targets,key=lambda q:distance(p,q))))})
        if v["tick"]>=due:lanes["combat"]=[{"action":"special_press","key":attempt["pattern"][i]}]
        return lanes,"承諾戰技：按拍執行"
    if not targets:return lanes,note
    q=min(targets,key=lambda q:distance(p,q));d=distance(p,q)
    blocked=set(map(tuple,v["terrain"]));swing=v.get("swing") or {}
    danger=set(map(tuple,swing.get("cells",[])))
    for x in v.get("attack_preview",[]):
        if x["actor"]!=actor:danger.update(map(tuple,x["cells"]))
    if v.get("sniper") and v.get("special_ready") and 60<=d<=220 and p not in danger and (abs(p[0]-q[0])<=1 or abs(p[1]-q[1])<=1):
        return {"operation":[{"action":"aim","direction":list(direction(p,q))},*stop],"magic":[],"combat":[{"action":"special","mode":"sequence"}]},"斷界極光：完成遠距準備"
    if p in danger or not clear_ray(p,q,blocked):return lanes,note
    if v.get("special_ready") and v["stamina"]>=45 and not v.get("cast") and not v.get("magic_queue") and (d<=3 or v.get("build",{}).get("kit")=="bow" and 15<=d<=80):
        recent_fail=any(e["kind"] in ("commit_fail","commit_release") and e["actor"]==actor for e in v.get("visual_events",[]))
        opportunity=(v.get("beast_open") or v.get("riposte") or v.get("commit_status",{}).get("desperate") or (not swing and not danger and (d>=2 or not disciplined)))
        if opportunity and (not disciplined or not recent_fail):
            return {"operation":[{"action":"aim","direction":list(direction(p,q))},*stop],"magic":[],"combat":[{"action":"special","mode":"rhythm" if d==1 and not disciplined else "sequence"}]},"承諾戰技：利用空檔"
    if style=="mixed" and not v.get("cast") and not v.get("magic_queue"):
        for a in lanes["magic"]:
            spell=a.get("spell")
            if disciplined and a["action"]=="magic_fusion" and spell in ("ice_floor","fire_fan") and 2<=d<=4 and v.get("build",{}).get("attributes",{}).get("MANA_CTL",0)>=70 and v["mana"]>=35 and v["stage"].startswith("可行動"):
                if not swing and not danger and v.get("combat_role")=="arcanist":
                    a.update(action="magic_mode",mode="normal",size=9 if d>=3 else 5)
                    return {"operation":stop,"combat":[],"magic":[a]},note+"｜區域陣候選"
            if a["action"]=="magic" and spell in ("ward","stride","frost","ember") and 2<=d<=5:
                attrs=v.get("build",{}).get("attributes",{})
                if attrs.get("MANA_CTL",0)>=45 and v["mana"]>=25 and (not disciplined or spell=="ward" and d<=3 or spell in ("ember","frost") and d<=4):
                    a.update(action="magic_mode",mode="silent" if spell=="ward" and d<=3 else "quick",size=1)
                    return lanes,note+"｜速攻候選"
    return lanes,note
