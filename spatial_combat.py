"""Local real-time wilderness combat. 100ms fixed ticks; no model or UI dependency.
Saved positions, telegraphs and cooldowns. The chapter clock is independent.
"""
from collections import deque
from game import WILD
import beast_species
import combat_core
import world_drops
import night_world

TICK_SECONDS=.1
WIDTH,HEIGHT=30,18
DIRS=((1,0),(-1,0),(0,1),(0,-1))
ATTACKS={"hunt_strike":(8,4,10,1.5,"normal"),"hunt_heavy":(14,8,18,1.5,"heavy")}
def state(w):
    return (w.settlement or {}).get("hunt",{}).get("spatial")
def enable(w):
    h=(w.settlement or {}).get("hunt")
    if h is None:return
    if "spatial" not in h:
        h["spatial"]={"tick":0,"positions":{},"beast":None,"target":None,"swing":None,
                      "pending":{},"ready":{},"move_ready":{},"guard":{},"flash":{},"corpses":{}}
        h["windup"]=None; h["strikes"].clear(); h["strike_styles"].clear()
def active(w):
    h=(w.settlement or {}).get("hunt",{})
    return state(w) is not None and h.get("phase")=="active" and night_world.form(w) is not None and h.get("beast_hp",0)>0
def distance(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def terrain(w):
    blocked=set(night_world.tiles(w)) if night_world.form(w) in ("lava","swamp") else set()
    blocked.update(tuple(o["tile"]) for o in w.objects.values() if o["location"]==WILD and "tile" in o and o["state"] not in ("dropped","natural"))
    blocked.add((3,17))
    return blocked
def legal(p,blocked):return 0<=p[0]<WIDTH and 0<=p[1]<HEIGHT and tuple(p) not in blocked
def near_open(p,blocked):
    candidates=[(x,y) for y in range(HEIGHT) for x in range(WIDTH) if legal((x,y),blocked)]
    return min(candidates,key=lambda q:(distance(p,q),q)) if candidates else tuple(p)
def ensure(w,positions=None):
    s=state(w)
    if s is None:return
    positions=positions or {}
    blocked=terrain(w)
    if active(w) and s["beast"] is None:
        s["beast"]=list(near_open((15,10),blocked))
    occupied={tuple(s["beast"])} if s["beast"] is not None and active(w) else set()
    for cid,c in w.characters.items():
        if c.location!=WILD or c.hp<=0:
            if c.hp<=0 and cid in s["positions"]:s["corpses"].setdefault(cid,s["positions"][cid])
            s["positions"].pop(cid,None);s["pending"].pop(cid,None)
    for i,(cid,c) in enumerate(w.characters.items()):
        if c.location!=WILD or c.hp<=0:continue
        p=s["positions"].get(cid,positions.get(cid,(3+4*i,15)))
        if not legal(p,blocked) or tuple(p) in occupied:p=near_open(p,blocked|occupied)
        s["positions"][cid]=list(p);occupied.add(tuple(p))
def step_toward(start,target,blocked):
    start=tuple(start);target=tuple(target)
    if distance(start,target)<=1:return start
    q=deque([(start,None)]);seen={start}
    while q:
        p,first=q.popleft()
        for dx,dy in DIRS:
            n=(p[0]+dx,p[1]+dy)
            if n in seen or not legal(n,blocked):continue
            move=first or n
            if distance(n,target)<=1:return move
            seen.add(n);q.append((n,move))
    return start
def move(w,cid,dx,dy):
    s=state(w)
    if not active(w) or cid not in s["positions"] or (dx,dy) not in DIRS:return False
    if s["tick"]<s["move_ready"].get(cid,0):return False
    p=s["positions"][cid];n=(p[0]+dx,p[1]+dy)
    blocked=terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}|{tuple(s["beast"])}
    if not legal(n,blocked):return False
    s["positions"][cid]=list(n);s["move_ready"][cid]=s["tick"]+2
    return True
def available(w,cid,verb):
    s=state(w)
    if not active(w) or not s or s["beast"] is None or cid not in s["positions"]:return False
    c=w.characters[cid];t=s["tick"]
    if c.hp<=0 or w.current_activity(cid)!="awake":return False
    if verb in ATTACKS:return cid not in s["pending"] and t>=s["ready"].get(cid,0) and c.stamina>=ATTACKS[verb][0]
    if verb=="guard":return c.stamina>=2 and t>=s["guard"].get(cid,0)
    if verb=="hunt_evade":return c.stamina>=4 and t>=s["move_ready"].get(cid,0)
    return False
def flash(s,cid,text):s["flash"][cid]={"text":text,"until":s["tick"]+9}
def action(w,cid,verb,direction=None):
    s=state(w)
    if not available(w,cid,verb):return False
    c=w.characters[cid];t=s["tick"]
    if verb in ATTACKS:
        cost,windup,recovery,reach,style=ATTACKS[verb]
        c.stamina-=cost
        s["pending"][cid]={"due":t+windup,"style":style,"origin":list(s["positions"][cid])}
        s["ready"][cid]=t+recovery
        return True
    if verb=="guard":
        c.stamina-=2;s["guard"][cid]=t+8;return True
    p=s["positions"][cid];b=s["beast"]
    blocked=terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}|{tuple(b)}
    options=[]
    for dx,dy in DIRS:
        n=(p[0]+dx,p[1]+dy);m=(n[0]+dx,n[1]+dy)
        if legal(n,blocked):options.append((dx,dy,m if legal(m,blocked) else n))
    if not options:return False
    choice=next((o for o in options if direction and o[:2]==tuple(direction)),None)
    if direction and choice is None:return False
    if choice is None:choice=max(options,key=lambda o:distance(o[2],b))
    c.stamina-=4;s["positions"][cid]=list(choice[2]);s["move_ready"][cid]=t+8
    s["pending"].pop(cid,None);flash(s,cid,"閃避");return True
def tick(w,player_id):
    if not active(w):return
    ensure(w)
    s=state(w);h=w.settlement["hunt"];s["tick"]+=1;t=s["tick"]
    for cid,v in list(s["flash"].items()):
        if v["until"]<=t:del s["flash"][cid]
    # Resolve human strikes at current positions; moving cancels an unfinished swing.
    for cid,p in list(s["pending"].items()):
        if p["due"]>t:continue
        del s["pending"][cid]
        c=w.characters[cid]
        if c.hp<=0 or cid not in s["positions"] or w.current_activity(cid)!="awake":continue
        if s["positions"][cid]!=p["origin"] or distance(s["positions"][cid],s["beast"])>1:
            flash(s,cid,"揮空");continue
        damage=combat_core.strike(w,h,cid,p["style"])
        flash(s,"beast",f"-{damage}")
        if h["beast_hp"]<=0:
            s["swing"]=None;s["pending"].clear();s["target"]=None
            for oid in h.get("beast_drops",[]):
                if oid in w.objects:w.objects[oid]["tile"]=list(s["beast"])
            w.sync();return
    swing=s["swing"]
    if swing and swing["due"]<=t:
        s["swing"]=None;cid=swing["target"]
        if cid in s["positions"] and distance(s["positions"][cid],s["beast"])<=1 and s["positions"][cid]==swing["tile"]:
            c=w.characters[cid]
            # Temporary bridge to the shared health and injury bookkeeping.
            old_guard=w.settlement["guard_until"].get(cid)
            old_evade=h["evade_until"].pop(cid,None)
            w.settlement["guard_until"][cid]=w.minute+1 if s["guard"].get(cid,0)>t else w.minute
            dmg=combat_core.hit(w,h,cid)
            if old_guard is None:w.settlement["guard_until"].pop(cid,None)
            else:w.settlement["guard_until"][cid]=old_guard
            if old_evade is not None:h["evade_until"][cid]=old_evade
            if dmg and cid in s["pending"]:
                s["pending"].pop(cid,None);flash(s,cid,"攻擊中斷")
            else:flash(s,cid,f"-{dmg}")
            if c.hp<=0:
                s["corpses"][cid]=list(s["positions"][cid])
                for o in w.objects.values():
                    if o["state"]=="carried" and o["owner"]==cid:
                        o.update(state="dropped",owner=None,location=WILD,tile=list(s["positions"][cid]))
                world_drops.release_dead(w);w.sync()
        else:flash(s,"beast","落空")
    ensure(w)
    if not s["positions"]:return
    # Species sensing is direct and only considers residents within perception radius.
    candidates=[cid for cid,p in s["positions"].items() if distance(p,s["beast"])<=12]
    if not s["swing"] and t>=s["ready"].get("beast",0) and candidates:
        target=beast_species.choose_target(w,h["beast_species"],candidates)
        s["target"]=target;h["beast_target"]=target
        p=s["positions"][target];b=s["beast"]
        if distance(p,b)<=1:
            s["swing"]={"target":target,"tile":list(p),"due":t+7}
            s["ready"]["beast"]=t+20
        elif t>=s["move_ready"].get("beast",0):
            blocked=terrain(w)|{tuple(v) for v in s["positions"].values()}
            s["beast"]=list(step_toward(b,p,blocked))
            s["move_ready"]["beast"]=t+4
    # Autonomous local tactics. No LLM call in the frame loop.
    for cid,p in list(s["positions"].items()):
        if cid==player_id:continue
        c=w.characters[cid]
        if w.current_activity(cid)!="awake":continue
        if distance(p,s["beast"])>8:continue
        trained=c.skills.get("blade",0)>=40
        if trained and c.hp>25 and c.stamina>=8:
            if distance(p,s["beast"])<=1:action(w,cid,"hunt_strike")
            elif t>=s["move_ready"].get(cid,0):
                blocked=terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}|{tuple(s["beast"])}
                s["positions"][cid]=list(step_toward(p,s["beast"],blocked));s["move_ready"][cid]=t+3
        elif t>=s["move_ready"].get(cid,0):
            # Ordinary residents flee the threat, not a scripted death.
            opts=[]
            for dx,dy in DIRS:
                n=(p[0]+dx,p[1]+dy)
                if legal(n,terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}|{tuple(s["beast"])}):
                    opts.append((distance(n,s["beast"]),dx,dy))
            if opts:
                _,dx,dy=max(opts);move(w,cid,dx,dy)
                s["move_ready"][cid]=t+4
def validate(w,s):
    if not isinstance(s,dict) or type(s.get("tick")) is not int or s["tick"]<0:raise ValueError("Invalid spatial tick")
    for key in ("positions","pending","ready","move_ready","guard","flash","corpses"):
        if not isinstance(s.get(key),dict):raise ValueError("Invalid spatial "+key)
    for p in list(s["positions"].values())+list(s["corpses"].values())+([s["beast"]] if s.get("beast") is not None else []):
        if not isinstance(p,list) or len(p)!=2 or any(type(x) is not int for x in p) or not legal(p,set()):raise ValueError("Invalid spatial position")
    if not set(s["positions"])<=set(w.characters):raise ValueError("Invalid spatial character")
