"""Fantasy displacement skill, uses currently observable target and legal endpoint."""
import arena_grid as grid,battle_terrain as bt
def reach(c):return min(36,max(4,round(.20*c.effective("AGI")+.18*c.effective("MANA_CTL"))))
def blink(w,s,cid,target):
    import spatial_combat as sc,duel_field
    if cid not in s.get("scout_actors",[]) or cid not in s["positions"] or sc.busy(s,cid):return False
    c=w.characters[cid];t=s["tick"]
    if c.effective("AGI")<65 or c.effective("MANA_CTL")<55 or c.mana<14 or c.stamina<10 or t<s.get("scout_ready",{}).get(cid,0):return False
    if target=="beast":
        if not sc.beast_present(w) or w.settlement["hunt"]["beast_hp"]<=0:return False
        q=s["beast"];face=s.get("beast_facing",[1,0])
    else:
        if not isinstance(target,str) or target==cid or target not in s["positions"] or w.characters[target].hp<=0 or duel_field.hidden(w,s,target,cid):return False
        q=s["positions"][target];face=s["facing"].get(target,[1,0])
    p=s["positions"][cid]
    if q is None or not bt.actor_visible(w,s,cid,q) or sc.distance(p,q)>reach(c):return False
    blocked=sc.terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}|{tuple(q)}
    candidates=[(q[0]-face[0],q[1]-face[1])]+[(q[0]+dx,q[1]+dy) for dx,dy in grid.DIRS]
    dest=next((n for n in candidates if n!=tuple(p) and grid.legal(n,blocked,sc.dimensions(s)) and sc.distance(p,n)<=reach(c) and bt.actor_visible(w,s,cid,n)),None)
    if dest is None:return False
    c.mana-=14;c.stamina-=10;s["positions"][cid]=list(dest);s["facing"][cid]=list(sc.direction_to(dest,q))
    s.setdefault("scout_ready",{})[cid]=t+90;s["ready"][cid]=t+5;s["move_ready"][cid]=t+5
    sc.presentation.emit(s,"scout_blink",cid,origin=list(p),destination=list(dest));sc.flash(s,cid,"瞬影")
    if s.get("traps"):duel_field.tick(w,s)
    return True
def plan(v,lanes,note):
    if not v.get("blink_ready") or v.get("special") or v.get("mana",0)<14 or v.get("stamina",0)<10 or not v["stage"].startswith("可行動"):return lanes,note
    hero=next((r for r in v["people"] if r["id"]==v["actor"]),None)
    if not hero:return lanes,note
    targets=[(r["id"],r["tile"]) for r in v["people"] if r.get("hostile") and r["hp"]>0]
    if v.get("beast") is not None and v["beast_hp"]>0:targets.append(("beast",v["beast"]))
    if not targets:return lanes,note
    target,q=min(targets,key=lambda r:grid.distance(hero["tile"],r[1]))
    attrs=v.get("build",{}).get("attributes",{})
    limit=min(36,max(4,round(.2*attrs.get("AGI",50)+.18*attrs.get("MANA_CTL",50))))
    if 4<=grid.distance(hero["tile"],q)<=limit-1:
        return {"operation":[{"action":"move_intent","direction":[0,0]}],"magic":[],"combat":[{"action":"scout_blink","target":target}]},"斥侯：瞬影切入"
    return lanes,note

def beast_hidden(w,s,cid,sense):
    import shadow_ultimate as su,combat_stats as stats,arena_monsters
    if not su.active(s,cid):return False
    p=arena_monsters.profile(s)
    detect=stats.clamp(round(10+(p.get("perception",50)-stats.conceal(w.characters[cid]))*.65),3,70)
    return grid.distance(s["positions"][cid],s["beast"])>min(sense,detect)
