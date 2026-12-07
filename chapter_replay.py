"""Deterministic control-policy replay through ordinary chapter commands/ticks.
No direct clock jumps, HP mutation, equipment grant, enemy freeze or position injection.
This is engine acceptance, not a human playtest or a screenshot.
"""
from collections import deque
import json,tempfile,time
from godot_chapter import Chapter
from game import HOME,WILD
import spatial_combat as sc,hunt

def paths(start,blocked):
    q=deque([start]);first={start:None};dist={start:0}
    while q:
        p=q.popleft()
        for dx,dy in sc.DIRS:
            n=(p[0]+dx,p[1]+dy)
            if n in first or not sc.legal(n,blocked):continue
            first[n]=(dx,dy) if p==start else first[p]
            dist[n]=dist[p]+1;q.append(n)
    return first,dist

def control(ch,retreat=True):
    c=ch.hero;w=ch.w;s=ch.spatial();h=hunt.state(w)
    if c.hunger>=40 and c.inventory.get("food",0):
        ch.command({"action":"chapter_action","value":{"action":"eat"}})
    if c.location!=WILD:return
    p=ch.position()
    occupied={tuple(v) for cid,v in s["positions"].items() if cid!="a"}
    threats=[tuple(s["positions"][cid]) for cid,other in s["hostile"].items() if other=="a" and cid in s["positions"]]
    if sc.beast_present(w) and h["beast_hp"]>0 and s["beast"] is not None:
        threats.append(tuple(s["beast"]));occupied.add(tuple(s["beast"]))
    if not retreat:return
    if h["phase"]=="ended":
        if ch.command({"action":"chapter_action","value":{"action":"move","destination":HOME}}):return
    if s["tick"]<s["move_ready"].get("a",0):return
    blocked=sc.terrain(w)|occupied
    if s["swing"]:blocked|=sc.beast_cells(s)
    first,dist=paths(p,blocked)
    if h["phase"]=="ended":
        target=min(first,key=lambda q:(sc.distance(q,(3,17)),dist[q]))
    elif threats:
        nearest=min(sc.distance(p,q) for q in threats)
        if nearest>11:
            ch.command({"action":"move_intent","direction":[0,0]});return
        def score(q):
            separation=min(sc.distance(q,t) for t in threats)
            exits=sum(sc.legal((q[0]+dx,q[1]+dy),blocked) for dx,dy in sc.DIRS)
            return (separation+.6*exits-.08*dist[q],-dist[q],q)
        target=max(first,key=score)
    else:
        target=min(first,key=lambda q:(sc.distance(q,(26,16)),dist[q]))
    d=first[target]
    if d:
        close=bool(threats and min(sc.distance(p,q) for q in threats)<=3)
        ch.command({"action":"move_intent","direction":list(d),"sprint":close and c.stamina>=25})
    else:ch.command({"action":"move_intent","direction":[0,0]})

def replay(retreat):
    with tempfile.TemporaryDirectory() as folder:
        ch=Chapter(folder,seed=42);ch.command({"action":"speed","value":20})
        seen=set();saved=False
        start=time.perf_counter()
        for i in range(18000):
            h=hunt.state(ch.w)
            seen.add(h["phase"])
            if ch.w.minute%1440>=1200 and ch.hero.hp>0 and not saved:
                before=ch.w.dumps();assert ch.command({"action":"save"})
                assert ch.command({"action":"load"})
                assert ch.w.dumps()==before,"save changed world state"
                saved=True
            if i%2==0:control(ch,retreat)
            ch.step()
            h=hunt.state(ch.w)
            if ch.hero.hp<=0 or "a" in h["returned"]:break
        return {"retreat":retreat,"minute":ch.w.minute,"hp":round(ch.hero.hp,3),"stamina":round(ch.hero.stamina,3),"result":h["dawn_result"],"returned":"a" in h["returned"],"phases":sorted(seen),"saved_at_night":saved,"ticks":ch.ticks,"seconds":round(time.perf_counter()-start,2)}
if __name__=="__main__":
    for retreat in (False,True):
        result=replay(retreat);print("CHAPTER_REPLAY",json.dumps(result),flush=True)
        if retreat:assert result["result"]=="survived" and result["returned"],result
        else:assert result["result"]=="dead",result
