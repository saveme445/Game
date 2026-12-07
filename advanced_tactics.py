"""Experimental candidate using ordinary commitment/magic commands."""
from lab_observer import distance,direction,clear_ray
def plan(v,lanes,note,style):
    actor=v["actor"];hero=next((x for x in v["people"] if x["id"]==actor),None)
    if not hero:return lanes,note
    p=tuple(hero["tile"]);targets=[tuple(x["tile"]) for x in v["people"] if x.get("hostile") and x["hp"]>0]
    if v.get("beast") is not None and v.get("beast_hp",0)>0:targets.append(tuple(v["beast"]))
    attempt=v.get("special");stop=[{"action":"move_intent","direction":[0,0]}]
    if attempt:
        i=attempt["index"];due=attempt["start"]+8+10*i
        lanes={"operation":stop,"magic":[],"combat":[]}
        if targets:lanes["operation"].insert(0,{"action":"aim","direction":list(direction(p,min(targets,key=lambda q:distance(p,q))))})
        if attempt["mode"]=="sequence" or v["tick"]>=due:lanes["combat"]=[{"action":"special_press","key":attempt["pattern"][i]}]
        return lanes,"承諾戰技：按拍執行"
    if not targets:return lanes,note
    q=min(targets,key=lambda q:distance(p,q));d=distance(p,q)
    blocked=set(map(tuple,v["terrain"]));swing=v.get("swing") or {}
    danger=set(map(tuple,swing.get("cells",[])))
    for x in v.get("attack_preview",[]):
        if x["actor"]!=actor:danger.update(map(tuple,x["cells"]))
    if p in danger or not clear_ray(p,q,blocked):return lanes,note
    if v.get("special_ready") and d<=2 and v["stamina"]>=45 and not v.get("cast") and not v.get("magic_queue") and v.get("build",{}).get("kit") not in ("bow","staff","unarmed"):
        if v.get("beast_open") or v.get("riposte") or (v.get("beast") is not None and not swing):
            return {"operation":[{"action":"aim","direction":list(direction(p,q))},*stop],"magic":[],"combat":[{"action":"special","mode":"rhythm" if d==1 else "sequence"}]},"承諾戰技：利用空檔"
    if style=="mixed" and not v.get("cast") and not v.get("magic_queue"):
        for a in lanes["magic"]:
            spell=a.get("spell")
            if a["action"]=="magic" and spell in ("ward","stride","frost","ember") and 2<=d<=5:
                attrs=v.get("build",{}).get("attributes",{})
                if attrs.get("MANA_CTL",0)>=45 and v["mana"]>=25:
                    a.update(action="magic_mode",mode="silent" if spell=="ward" and d<=3 else "quick",size=1)
                    return lanes,note+"｜速攻候選"
    return lanes,note
