"""Reference behavior-tree style policy, independently authored, no learned scores.
Same actions and percepts as utility, with explicit reactive priority branches.
"""
import lab_observer as old
from physical_techniques import TECHNIQUES
def plan(v,style):
    lanes,note=old.plan(v,style)
    hero=next((r for r in v["people"] if r["id"]==v["actor"]),None)
    if not hero or v["hp"]<=0:return lanes,note
    targets=[tuple(r["tile"]) for r in v["people"] if r["hostile"] and r["hp"]>0]
    if v["beast_hp"]>0 and v["beast"] is not None:targets.append(tuple(v["beast"]))
    if not targets:return lanes,note
    p=tuple(hero["tile"]);q=min(targets,key=lambda x:old.distance(p,x));d=old.distance(p,q)
    kit=v["build"]["kit"]
    if kit=="bow":
        import ranged_tactics
        return ranged_tactics.plan(v,advanced=True)
    ready=v["stage"].startswith("可行動")
    previews=[x for x in v.get("attack_preview",[]) if x["actor"]!=v["actor"]]
    swing=v.get("swing")
    if swing:previews.append(swing)
    threatened=any(p in set(map(tuple,r["cells"])) and r["due"]-v["tick"]<=3 for r in previews)
    face=list(old.direction(p,q))
    if threatened and ready and v["stamina"]>=2:
        if kit in ("greatsword","spear"):
            return {"operation":[{"action":"aim","direction":face},{"action":"move_intent","direction":[0,0]}],"combat":[{"action":"guard"}],"magic":[]},"經典：格擋"
        return lanes,note
    if not ready or hero.get("pending"):return lanes,note
    if v.get("cast") or v.get("magic_queue"):return lanes,note
    blocked=set(map(tuple,v["terrain"]))|{tuple(r["tile"]) for r in v["people"] if r["id"]!=v["actor"]}
    if not old.clear_ray(p,q,blocked):return lanes,note
    known={x["id"]:x for x in v.get("tactical_spells",[])}
    def cast(k):
        x=known.get(k)
        if not x or v["mana"]<x["mana"] or v["stamina"]<x.get("stamina",0) or v["focus_capacity"]<x["focus"]:return None
        return {"operation":[{"action":"aim","direction":face},{"action":"move_intent","direction":[0,0]}],"combat":[],"magic":[{"action":x["action"],"spell":k}]}
    if style=="mixed":
        order=["mend"] if v["hp"]<45 and d>=3 else []
        if d>=3 and d<=4:order+=["frost_lance","frost","ember"]
        elif d<=5 and d>=3:order+=["ember"]
        if d<=3 and not v["effects"].get("ward"):order+=["ward"]
        for k in order:
            candidate=cast(k)
            if candidate:return candidate,"經典："+k
    opts={"short_sword":["sword_riposte","sword_double"],"greatsword":["great_break","great_pommel"],"dagger":["dagger_flurry","dagger_backcut"],"staff":["staff_jab","staff_push"],"spear":["long_thrust","spear_stop","spear_sweep"]}.get(kit,[])
    for k in opts:
        if k=="sword_riposte" and not v.get("riposte"):continue
        if k=="great_break" and not v.get("beast_armor"):continue
        reach=4 if k=="long_thrust" else TECHNIQUES[k][5]
        if d<=reach and v["stamina"]>=10:
            return {"operation":[{"action":"aim","direction":face},{"action":"move_intent","direction":[0,0]}],"combat":[{"action":k}],"magic":[]},"經典："+k
    return lanes,note
