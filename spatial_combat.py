"""Local real-time wilderness combat. 100ms fixed ticks; no model or UI dependency.
Saved positions, telegraphs and cooldowns. The chapter clock is independent.
"""
from collections import deque
from game import WILD
import beast_species
import combat_core
import world_drops
import night_world
import parallel_magic as magic
import magic_fusion as fusion
import combat_presentation as presentation
import carry_combat as carry
import equipment_model as gear
import arena_monsters
import physical_techniques as tech
import ranged_combat as ranged
import arena_grid as grid
dimensions=grid.dimensions

TICK_SECONDS=.1
WIDTH,HEIGHT=30,18
DIRS=((1,0),(-1,0),(0,1),(0,-1))
# Cost, preparation ticks, total commitment ticks, range, power multiplier.
CHAIN=((8,4,10,1,1.0),(7,3,8,1,1.15),(10,5,13,2,1.4))
HEAVY=(14,8,18,2,1.0)
ATTACKS={"hunt_strike":CHAIN[0],"hunt_heavy":HEAVY,"quick_cut":(5,2,7,1,.65),"thrust":(10,5,12,2,1.1),"sweep":(13,6,15,1,.9)}
WEAPON_TECHNIQUES={"great_cleave":"greatsword","long_thrust":"spear","close_slash":"dagger","staff_circle":"staff"}
ATTACKS.update({"great_cleave":(16,9,19,2,1.15),"long_thrust":(12,6,13,4,1.05),"close_slash":(5,2,7,1,.9),"staff_circle":(10,5,12,1,.85)})
ATTACKS.update({k:r[2:7] for k,r in tech.TECHNIQUES.items()})
WEAPON_TECHNIQUES.update({k:r[0] for k,r in tech.TECHNIQUES.items()})
ATTACKS.update(ranged.SPECS)
WEAPON_TECHNIQUES.update({k:"bow" for k in ranged.SPECS})
COMMANDS=(*ATTACKS,"guard","hunt_evade")
QUEUE_MAX=4  # legacy Tk client only
BUFFER_TICKS=3  # responsive Godot: final 300ms, one pending command
COMMAND_LABEL={"hunt_strike":"J 普攻","hunt_heavy":"K 重擊","guard":"L 防禦","hunt_evade":"空白 閃避"}
EXTRA=("facing","locks","chain","buffer","dodge","stagger","last_action","sprint","trail")
def state(w):
    return (w.settlement or {}).get("hunt",{}).get("spatial")
def enable(w):
    h=(w.settlement or {}).get("hunt")
    if h is None:return
    if "spatial" not in h:
        h["spatial"]={"tick":0,"positions":{},"beast":None,"target":None,"swing":None,
                      "pending":{},"ready":{},"move_ready":{},"guard":{},"flash":{},"corpses":{}}
        h["windup"]=None; h["strikes"].clear(); h["strike_styles"].clear()
    for key in EXTRA:h["spatial"].setdefault(key,{})
    h["spatial"].setdefault("beast_moves",0)
    migrate_buffer(h["spatial"])
def migrate_buffer(s):
    for cid,v in list(s["buffer"].items()):
        if isinstance(v,str):s["buffer"][cid]=[{"verb":v,"direction":None}]
def queued(w,cid):
    return state(w)["buffer"].get(cid,[])
def active(w):
    h=(w.settlement or {}).get("hunt",{})
    if state(w) is not None and state(w).get("chapter_scene"):return True
    return state(w) is not None and h.get("phase")=="active" and night_world.form(w) is not None and (h.get("beast_hp",0)>0 or state(w).get("responsive",False))
def beast_present(w):
    s=state(w);h=w.settlement["hunt"]
    return bool(s and (not s.get("chapter_scene") or (s.get("scene_location")==WILD and h["phase"]=="active" and night_world.form(w) is not None)))
def distance(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def direction_to(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    return (1 if dx>0 else -1,0) if abs(dx)>=abs(dy) and dx else (0,1 if dy>0 else -1) if dy else (1,0)
def forward(a,b,facing):
    dx,dy=b[0]-a[0],b[1]-a[1]
    return dx*facing[0]+dy*facing[1]>0
def toggle_lock(w,cid):
    s=state(w)
    if not active(w) or cid not in s["positions"] or not beast_present(w) or s["beast"] is None:return False
    if s["locks"].pop(cid,None):return False
    if w.settlement["hunt"]["beast_hp"]<=0 or distance(s["positions"][cid],s["beast"])>12:return False
    s["locks"][cid]=True;set_facing(w,cid,direction_to(s["positions"][cid],s["beast"]));return True
def set_facing(w,cid,direction):
    s=state(w)
    if s and cid in s["positions"] and tuple(direction) in DIRS and (s.get("responsive") or cid not in s["pending"]):
        old=tuple(s["facing"].get(cid,direction))
        s["facing"][cid]=list(direction)
        pending=s["pending"].get(cid)
        if s.get("responsive") and pending and not pending.get("laser") and pending.get("verb") not in ranged.SPECS:
            pending["facing"]=list(direction)
def turn(w,cid,amount):
    s=state(w)
    if not active(w) or cid not in s["positions"] or amount not in (-1,1) or w.characters[cid].hp<=0 or s["tick"]<s["stagger"].get(cid,0):return False
    ring=((0,-1),(1,0),(0,1),(-1,0))
    old=tuple(s["facing"].get(cid,(1,0)))
    c=w.characters[cid]
    if c.stamina<2:return False
    # Rotation has a real speed, not a key-repeat multiplier.
    if s["tick"]<s.setdefault("turn_ready",{}).get(cid,0):return False
    s["turn_ready"][cid]=s["tick"]+2
    c.stamina-=2;s["last_action"][cid]=s["tick"]
    pending=s["pending"].get(cid)
    # Rotation is a property of this attack, never a charge stored on the character.
    if pending and pending["style"]=="heavy" and not pending.get("special"):
        pending["spin"]=pending.get("spin",0)+amount
        # Continue winding up while actually turning; after release strike within 0.3s
        # (or the remaining original windup, if longer). Preserve recovery length.
        due=max(pending["due"],s["tick"]+3)
        s["ready"][cid]+=due-pending["due"]
        pending["due"]=due
    s["locks"].pop(cid,None)
    s.setdefault("manual_face",{})[cid]=True
    set_facing(w,cid,ring[(ring.index(old)+amount)%4])
    return True
def attack_rotation(s,cid):
    pending=s["pending"].get(cid,{})
    return pending.get("spin",0) if pending.get("style")=="heavy" and not pending.get("special") else 0
def rotation_risk(s,cid):
    return 1+.06*abs(attack_rotation(s,cid))
def clear_rotation(s,cid):
    # Compatibility with old saves and cancellation paths; no persistent momentum.
    s.get("rotation",{}).pop(cid,None)
    if cid in s["pending"]:s["pending"][cid]["spin"]=0
def aim(w,cid,direction):
    s=state(w)
    if not active(w) or cid not in s["positions"] or tuple(direction) not in DIRS or w.characters[cid].hp<=0 or s["tick"]<s["stagger"].get(cid,0):return False
    s["locks"].pop(cid,None);s.setdefault("manual_face",{})[cid]=True
    set_facing(w,cid,direction)
    pending=s["pending"].get(cid)
    if s.get("terrain_v2") and pending and pending.get("verb") in ranged.SPECS and pending["due"]-s["tick"]>2:
        candidate=dict(pending,facing=list(direction));profile=ranged.prepare(w,s,cid,candidate)
        if profile["targeted"]:pending["facing"]=list(direction);pending["shot_profile"]=profile
    return True
def stage(w,cid):
    s=state(w);t=s["tick"]
    if t<s["stagger"].get(cid,0):return "受擊硬直"
    if t<s["dodge"].get(cid,0):return "翻滾"
    if cid in s["pending"]:return "出招準備"
    if t<s["guard"].get(cid,0):return "防禦"
    if t<s["ready"].get(cid,0):return "收招"
    return "可行動"
def profile(s,cid,verb):
    chain=s["chain"].get(cid,{})
    n=chain.get("next",0) if s["tick"]<=chain.get("until",-1) else 0
    return (CHAIN[n],n) if verb=="hunt_strike" else (ATTACKS[verb],0)
def attack_cells(origin,facing,reach,wide=False,size=(WIDTH,HEIGHT)):
    x,y=origin;dx,dy=facing
    cells={(x+dx*i,y+dy*i) for i in range(1,reach+1)}
    if wide:
        cells.update((x+dx-dy*j,y+dy+dx*j) for j in (-1,1))
    return {p for p in cells if legal(p,set(),size)}
def pending_cells(w,s,cid,p):
    origin=s["positions"][cid] if s.get("responsive") else p["origin"]
    if p.get("laser"):return __import__("shadow_ultimate").cells(s,p["origin"],p["facing"])
    if p.get("verb") in ranged.SPECS:return set(ranged.ray(w,s,cid,p))
    cells=attack_cells(origin,p.get("facing",[1,0]),p.get("reach",1),p.get("wide",False),dimensions(s))
    if p.get("commit_shape")=="cleave":
        x,y=origin;dx,dy=p["facing"];cells={(x+dx*i-dy*j,y+dy*i+dx*j) for i in range(1,p["reach"]+1) for j in (-1,0,1) if legal((x+dx*i-dy*j,y+dy*i+dx*j),set(),dimensions(s))}
    if p.get("special") and not p.get("commit_shape"):
        cells={(origin[0]+dx,origin[1]+dy) for dx in range(-2,3) for dy in range(-2,3) if 0<abs(dx)+abs(dy)<=2 and legal((origin[0]+dx,origin[1]+dy),set(),dimensions(s))}
    if p.get("verb") in tech.TECHNIQUES:
        r=tech.TECHNIQUES[p["verb"]];cells=attack_cells(origin,p["facing"],p["reach"],r[7]=="wide",dimensions(s))
    if p.get("verb")=="great_cleave":
        x,y=origin;dx,dy=p["facing"]
        cells={(x+dx*i-dy*j,y+dy*i+dx*j) for i in (1,2) for j in (-1,0,1)}
    elif p.get("verb")=="staff_circle":
        cells={(origin[0]+dx,origin[1]+dy) for dx,dy in DIRS}
    if s.get("terrain_v2"):
        import battle_terrain
        return battle_terrain.contact(s,origin,cells)[0]
    return {q for q in cells if legal(q,terrain(w),dimensions(s))}
def beast_cells(s):
    swing=s["swing"]
    if not swing:return set()
    return {tuple(p) for p in swing.get("cells",[swing["tile"]])}
def status(w,cid):
    s=state(w)
    if not s or cid not in s["positions"]:return ""
    q=queued(w,cid)
    return stage(w,cid)+("｜已鎖定" if s["locks"].get(cid) else "｜自由面向")+f"｜待執行 {len(q)}/{1 if s.get('responsive') else QUEUE_MAX}"
def terrain(w):
    s=state(w)
    if s and "arena_terrain" in s:return {tuple(p) for p in s["arena_terrain"]}
    if s and s.get("chapter_scene") and s.get("scene_location")!=WILD:
        import walk_scene as ws
        scene=ws.layout(w,s["scene_location"])
        return {p for oid,p in scene["objects"].items() if w.objects[oid]["kind"]!="farm_plot"}|set(scene["doors"].values())|({scene["field_gate"]} if scene["field_gate"] else set())
    blocked=set(night_world.tiles(w)) if night_world.form(w) in ("lava","swamp") else set()
    blocked.update(tuple(o["tile"]) for o in w.objects.values() if o["location"]==WILD and "tile" in o and o["state"] not in ("dropped","natural"))
    blocked.add((3,17))
    return blocked
def legal(p,blocked,size=(WIDTH,HEIGHT)):return grid.legal(p,blocked,size)
def near_open(p,blocked,size=(WIDTH,HEIGHT)):return grid.near(p,blocked,size)
def ensure(w,positions=None):
    s=state(w)
    if s is None:return
    positions=positions or {}
    blocked=terrain(w)
    if active(w) and beast_present(w) and s["beast"] is None:
        s["beast"]=list(near_open((15,10),blocked,dimensions(s)))
    loc=s.get("scene_location",WILD)
    occupied={tuple(s["beast"])} if beast_present(w) and s["beast"] is not None and w.settlement["hunt"]["beast_hp"]>0 else set()
    for cid,c in w.characters.items():
        if c.location!=loc or c.hp<=0:
            if c.hp<=0 and c.location==loc and cid in s["positions"]:s["corpses"].setdefault(cid,s["positions"][cid])
            s["positions"].pop(cid,None);s["pending"].pop(cid,None)
            for key in EXTRA:s[key].pop(cid,None)
    for i,(cid,c) in enumerate(w.characters.items()):
        if c.location!=loc or c.hp<=0:continue
        p=s["positions"].get(cid,positions.get(cid,(3+4*i,15)))
        if not legal(p,blocked,dimensions(s)) or tuple(p) in occupied:p=near_open(p,blocked|occupied,dimensions(s))
        s["positions"][cid]=list(p);occupied.add(tuple(p))
        if beast_present(w) and s["beast"] is not None:
            s["facing"].setdefault(cid,list(direction_to(p,s["beast"])))
            if s["locks"].get(cid):
                if distance(p,s["beast"])>14:s["locks"].pop(cid,None)
                elif s.get("responsive") or cid not in s["pending"]:set_facing(w,cid,direction_to(p,s["beast"]))
        else:s["facing"].setdefault(cid,[1,0])
def step_toward(start,target,blocked,size=(WIDTH,HEIGHT)):
    if size!=grid.SMALL:return grid.step(start,target,blocked,size)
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
def move(w,cid,dx,dy,sprint=False):
    s=state(w)
    if not s or not s.get("range_v2") or cid not in s["positions"]:return _move_one(w,cid,dx,dy,sprint)
    import shadow_ultimate as su
    p=s["positions"][cid];n=(p[0]+dx,p[1]+dy)
    mark=s.get("laser_pursuit",{}).get(cid,{})
    target=s["positions"].get(mark.get("source"))
    pursue=target is not None and mark.get("until",0)>s["tick"] and distance(n,target)<distance(p,target)
    steps=__import__("combat_stats").shadow_steps(w.characters[cid]) if su.active(s,cid) else 2 if pursue else 1
    moved=False;t=s["tick"]
    for i in range(steps):
        old_ready=s["move_ready"].get(cid,0)
        if i:
            if old_ready>t+1:break
            s["move_ready"][cid]=t
        if not _move_one(w,cid,dx,dy,sprint or steps>1,burst=steps>1):
            if i:s["move_ready"][cid]=old_ready
            break
        moved=True
        if s.get("duel_field") and s.get("traps"):
            __import__("duel_field").tick(w,s)
    return moved

def _move_one(w,cid,dx,dy,sprint=False,burst=False):
    s=state(w)
    if not active(w) or cid not in s["positions"] or (dx,dy) not in DIRS:return False
    if cid in s.get("special_attempt",{}):return False
    if s["pending"].get(cid,{}).get("laser") or s["pending"].get(cid,{}).get("verb") in ranged.SPECS:return False
    t=s["tick"];c=w.characters[cid]
    if fusion.frozen(s,cid):return False
    if s.get("responsive"):
        if c.hp<=0 or w.current_activity(cid)!="awake" or t<max(s["move_ready"].get(cid,0),s["stagger"].get(cid,0),s["dodge"].get(cid,0)):return False
    else:
        if c.hp<=0 or cid in s["pending"] or queued(w,cid) or t<max(s["move_ready"].get(cid,0),s["ready"].get(cid,0),s["stagger"].get(cid,0),s["guard"].get(cid,0)):return False
        if not magic.allow_move(w,s,cid,sprint):return False
    if not s["locks"].get(cid) and not s.get("manual_face",{}).get(cid):set_facing(w,cid,(dx,dy))
    p=s["positions"][cid];n=(p[0]+dx,p[1]+dy)
    blocked=terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}
    if beast_present(w) and w.settlement["hunt"]["beast_hp"]>0 and s["beast"] is not None:blocked.add(tuple(s["beast"]))
    if not legal(n,blocked,dimensions(s)):
        # Peaceful residents may yield; enemies and mid-action bodies remain solid.
        other=next((k for k,v in s["positions"].items() if k!=cid and tuple(v)==n),None)
        if not (s.get("chapter_scene") and not beast_present(w) and other and n not in terrain(w) and not busy(s,cid) and not busy(s,other) and s.get("hostile",{}).get(other)!=cid and s.get("hostile",{}).get(cid)!=other):return False
        s["positions"][other]=list(p)
    terrain_extra=0
    if s.get("terrain_v2"):
        import battle_terrain
        terrain_extra=battle_terrain.move_extra(s,p,n)
        if terrain_extra is None:return False
    sprint=bool(sprint and c.stamina>=1)
    if s.get("responsive") and not magic.allow_move(w,s,cid,sprint):
        # Movement wins a real resource conflict, not an attempted walk into a wall.
        magic.interrupted(s,cid)
    load=carry.burden(w,s,cid) if s.get("chapter_scene") or s.get("duel") or cid in s.get("equipment",{}) else 0
    burden_ticks=round(load*2)
    if cid=="a" and s.get("lab_training") and s.get("lab_talent")=="footwork":burden_ticks=max(0,burden_ticks-1)
    speed_ticks=0
    if (cid=="a" or s.get("duel")) and s.get("lab_custom_stats"):
        speed_ticks=0 if burst else __import__("combat_stats").movement_ticks(c,sprint)-(1 if sprint else 2)
        if c.effective("BAL")>=75:burden_ticks=max(0,burden_ticks-1)
    extra=terrain_extra+burden_ticks+speed_ticks+(2 if fusion.active(s,n,"ice") else 0)
    s.setdefault("moved_at",{})[cid]=t
    s["positions"][cid]=list(n);s["move_ready"][cid]=t+max(1,(1 if sprint else 2)+extra-(1 if magic.active_effect(s,cid,"stride") else 0))
    cost=(1+load if sprint else load*.5)
    if cost:c.stamina=max(0,c.stamina-cost);s["last_action"][cid]=t
    return True
def available(w,cid,verb):
    s=state(w)
    if verb in ATTACKS and ranged.equipped(w,s,cid) and verb not in ranged.SPECS:return False
    if verb in WEAPON_TECHNIQUES and not weapon_technique_allowed(w,s,cid,verb):return False
    return bool(active(w) and s and (s.get("chapter_scene") or s["beast"] is not None) and cid in s["positions"] and
                verb in COMMANDS and w.characters[cid].hp>0 and
                w.current_activity(cid)=="awake" and len(queued(w,cid))<QUEUE_MAX)
def busy(s,cid):
    t=s["tick"]
    return cid in s["pending"] or t<max(s["ready"].get(cid,0),s["guard"].get(cid,0),s["stagger"].get(cid,0),s["dodge"].get(cid,0))
def submit(w,cid,verb,direction=None):
    """Accept intentional key edges in FIFO order. Never overwrite or skip earlier commands."""
    if not available(w,cid,verb):return False
    if direction is not None and tuple(direction) not in DIRS:return False
    s=state(w);q=queued(w,cid)
    if busy(s,cid) or q or not magic.allow_physical(w,s,cid,verb):
        if s.get("responsive"):
            t=s["tick"]
            end=max(s["ready"].get(cid,0),s["guard"].get(cid,0),s["stagger"].get(cid,0),s["dodge"].get(cid,0))
            cast=magic.init(s)["casting"].get(cid)
            if cast and not magic.allow_physical(w,s,cid,verb):end=max(end,cast["due"])
            if q or not 0<=end-t<=BUFFER_TICKS:return False
        s["buffer"].setdefault(cid,[]).append({"verb":verb,"direction":list(direction) if direction is not None else None})
        return True
    return execute(w,cid,verb,direction)
def action(w,cid,verb,direction=None):
    # NPC direct action: same execution rules, no automatic queue spam.
    return execute(w,cid,verb,direction)
def flash(s,cid,text):s["flash"][cid]={"text":text,"until":s["tick"]+9}
def technique_practice(w,s,cid,verb):
    # Only a confirmed hit, successful block or avoidance counts, never raw input.
    if not (s.get("chapter_scene") or s.get("lab_training")) or verb not in COMMANDS:return
    from skill_model import practice_gain
    char=w.characters[cid];key="technique_"+verb
    counts=s.setdefault("practice_counts",{}).setdefault(cid,{})
    counts[verb]=counts.get(verb,0)+1
    char.skills[key]=min(100,char.skills.get(key,0)+practice_gain(char,key,1))
    w.life_events.append({"type":"technique_practice","minute":w.minute,"actor":cid,"skill":verb})
def weapon_technique_allowed(w,s,cid,verb):
    if not s or not s.get("lab_training") or cid not in w.characters:return False
    o=gear.object_for(w,s,cid,"weapon")
    return o is not None and o["kind"]==WEAPON_TECHNIQUES.get(verb)
def execute(w,cid,verb,direction=None):
    s=state(w)
    if not active(w) or cid not in s["positions"] or verb not in COMMANDS or busy(s,cid):return False
    c=w.characters[cid];t=s["tick"]
    if c.hp<=0 or w.current_activity(cid)!="awake" or not magic.allow_physical(w,s,cid,verb):return False
    if verb in WEAPON_TECHNIQUES and not weapon_technique_allowed(w,s,cid,verb):return False
    if verb=="sniper_shot" and (cid not in s.get("sniper_actors",[]) or (s.get("terrain_v2") and c.skills.get("elevation_sense",0)<40)):return False
    if verb in ATTACKS:
        if ranged.equipped(w,s,cid) and verb not in ranged.SPECS:return False
        if verb in ranged.SPECS and not ranged.ammo(w,cid):flash(s,cid,"箭矢不足");return False
        base,n=profile(s,cid,verb)
        cost,windup,recovery,reach,power,weapon,wide=gear.attack(w,s,cid,base)
        if (cid=="a" or s.get("duel")) and s.get("lab_custom_stats"):
            factor=1+(50-c.effective("AGI"))/250
            windup=max(1,round(windup*factor));recovery=max(windup+1,round(recovery*factor))
        if cid=="a" and s.get("lab_training") and s.get("lab_talent")=="economy":cost=max(1,round(cost*.85))
        if s.get("lab_flow"):
            cost=tech.price(verb,cost)
            if verb in tech.TECHNIQUES:reach=tech.TECHNIQUES[verb][5];wide=tech.TECHNIQUES[verb][7]=="wide"
            if verb in ranged.SPECS:cost=ranged.SPECS[verb][0];reach=ranged.reach(s,verb);wide=False
        if c.stamina<cost:flash(s,cid,"體力不足");return False
        if direction is not None:set_facing(w,cid,direction)
        if s["locks"].get(cid):s["facing"][cid]=list(direction_to(s["positions"][cid],s["beast"]))
        facing=s["facing"].get(cid,[1,0])
        c.stamina-=cost
        s["pending"][cid]={"due":t+windup,"style":"heavy" if verb=="hunt_heavy" else "normal","origin":list(s["positions"][cid]),"facing":list(facing),"reach":reach,"power":power,"wide":wide or verb in ("hunt_heavy","sweep") or n==2,"chain":n+1 if verb=="hunt_strike" else 0,"spin":0,"weapon":weapon,"verb":verb,"paid_stamina":cost}
        if verb in ranged.SPECS and s.get("terrain_v2"):
            s["pending"][cid]["shot_profile"]=ranged.prepare(w,s,cid,s["pending"][cid])
        if verb=="sniper_shot" and s.get("duel_field"):
            import duel_field
            # Concealment is evaluated before the pending attack becomes visible.
            other=next((k for k in s["positions"] if k!=cid),cid)
            s["pending"][cid]["concealed_opening"]=duel_field.hidden(w,s,cid,other,ignore_pending=True)
        s["ready"][cid]=t+recovery
        s["chain"][cid]={"next":(n+1)%3,"until":t+recovery+5} if verb=="hunt_strike" else {}
        s["last_action"][cid]=t
        return True
    if verb=="guard":
        if c.stamina<2:flash(s,cid,"體力不足");return False
        guard_ticks=8+(2 if (cid=="a" or s.get("duel")) and s.get("lab_custom_stats") and c.effective("REF")>=75 else 0)
        c.stamina-=2;s["guard"][cid]=t+guard_ticks;s["last_action"][cid]=t
        if s.get("lab_training"):s.setdefault("guard_started",{})[cid]=t
        presentation.emit(s,"guard",cid,origin=list(s["positions"][cid]))
        if direction is not None:set_facing(w,cid,direction)
        return True
    if fusion.frozen(s,cid):return False
    if c.stamina<4:flash(s,cid,"體力不足");return False
    p=s["positions"][cid];b=s["beast"]
    blocked=terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}
    if beast_present(w) and w.settlement["hunt"]["beast_hp"]>0 and b is not None:blocked.add(tuple(b))
    options=[]
    for dx,dy in DIRS:
        n=(p[0]+dx,p[1]+dy);m=(n[0]+dx,n[1]+dy)
        if legal(n,blocked,dimensions(s)):options.append((dx,dy,m if legal(m,blocked,dimensions(s)) and (c.combat_hp_cap is None or c.effective("AGI")>=45) else n))
    if not options:return False
    choice=next((o for o in options if direction and o[:2]==tuple(direction)),None)
    if direction and choice is None:return False
    if choice is None:choice=max(options,key=lambda o:distance(o[2],b)) if b is not None and beast_present(w) else options[0]
    c.stamina-=4;clear_rotation(s,cid);s["positions"][cid]=list(choice[2]);s["move_ready"][cid]=t+6
    s["dodge"][cid]=t+(max(1,min(4,round(c.effective("REF")/25))) if c.combat_hp_cap is not None else 3);s["ready"][cid]=t+6;s["last_action"][cid]=t
    s["trail"][cid]={"from":list(p),"until":t+4}
    s["pending"].pop(cid,None);s["chain"].pop(cid,None)
    presentation.emit(s,"dodge",cid,origin=list(p),destination=list(choice[2]))
    flash(s,cid,"閃避");return True
def shadow_destination(w,s,cid):
    if not s.get("lab_training") or cid not in s["positions"] or busy(s,cid):return None
    c=w.characters[cid];t=s["tick"];h=w.settlement["hunt"]
    if c.hp<=0 or c.mana<8 or h["beast_hp"]<=0 or s.get("beast") is None or t<s.get("shadow_ready",0) or magic.init(s)["casting"].get(cid):return None
    if not weapon_technique_allowed(w,s,cid,"close_slash") or distance(s["positions"][cid],s["beast"])>3:return None
    b=s["beast"];dx,dy=s.get("beast_facing",[-1,0]);dest=(b[0]-dx,b[1]-dy)
    blocked=terrain(w)|{tuple(q) for k,q in s["positions"].items() if k!=cid}
    if not legal(dest,blocked,dimensions(s)) or dest==tuple(s["positions"][cid]) or dest in beast_cells(s):return None
    return dest
def shadow_step(w,s,cid):
    # Experimental short-range movement technique, not yet a canonical spell.
    dest=shadow_destination(w,s,cid)
    if dest is None:return False
    c=w.characters[cid];t=s["tick"];dx,dy=s.get("beast_facing",[-1,0])
    origin=list(s["positions"][cid]);c.mana-=8;s["positions"][cid]=list(dest);s["facing"][cid]=[dx,dy]
    s["shadow_ready"]=t+35;s["move_ready"][cid]=t+3
    if s.get("swing") and tuple(origin) in beast_cells(s):
        s["beast_open"]=t+9
    presentation.emit(s,"dodge",cid,origin=origin,destination=list(dest))
    flash(s,cid,"瞬身");return True
def rear(target,origin,face):
    return (origin[0]-target[0])*face[0]+(origin[1]-target[1])*face[1]<0
def knockback(w,s,cid,target):
    origin=s["positions"][cid];p=s["beast"] if target=="beast" else s["positions"][target]
    dx,dy=direction_to(origin,p);dest=(p[0]+dx,p[1]+dy)
    blocked=terrain(w)|{tuple(q) for k,q in s["positions"].items() if k!=target}
    if target!="beast" and s.get("beast") is not None and w.settlement["hunt"]["beast_hp"]>0:blocked.add(tuple(s["beast"]))
    if not legal(dest,blocked,dimensions(s)):return False
    if target=="beast":s["beast"]=list(dest);s["swing"]=None;s["ready"]["beast"]=max(s["ready"].get("beast",0),s["tick"]+5)
    else:s["positions"][target]=list(dest)
    return True
def human_hit(w,s,attacker,victim,style,power,direct_damage=None,pierce=False,true_damage=False):
    c=w.characters[victim];t=s["tick"]
    if s.get("twenty",{}).get("endurance") and attacker!="beast1" and attacker in s.get("multi_species",{}) and not true_damage:
        raw=combat_core.attack_damage(w.characters[attacker],style,power) if direct_damage is None else direct_damage
        if __import__("endurance_raid").intercept(w,s,attacker,victim,raw,s["positions"][attacker]):return
    guarded=s["guard"].get(victim,0)>t and forward(s["positions"][victim],s["positions"][attacker],s["facing"].get(victim,(1,0)))
    reactive=direct_damage is None and magic.active_effect(s,victim,"counter_shell") and magic.active_effect(s,victim,"ward")
    armor=gear.protection(w,s,victim)
    if pierce:armor=(1+armor)/2
    damage=max(1,round((combat_core.attack_damage(w.characters[attacker],style,power) if direct_damage is None else direct_damage)*(1-.004*c.effective("CON"))*(.8 if guarded and pierce else .5 if guarded else 1)*magic.ward(s,victim)*rotation_risk(s,victim)*armor))
    if c.combat_hp_cap is not None:
        import combat_stats as stats
        raw=combat_core.attack_damage(w.characters[attacker],style,power) if direct_damage is None else direct_damage
        damage=max(1,round(raw*stats.mitigate(c)*(max(.8,stats.guard(c)) if guarded and pierce else stats.guard(c) if guarded else 1)*magic.ward(s,victim)*rotation_risk(s,victim)*armor))
    if s.get("twenty"):damage=max(1,round(damage*__import__("eclipse_raid").damage_factor(s,victim)))
    if __import__("beast_magic").active(s,victim,"shell"):damage=max(1,round(damage*.45))
    if true_damage:damage=max(0,direct_damage)
    if reactive:s["ready"][attacker]=max(s["ready"].get(attacker,0),t+8)
    if s.get("twenty",{}).get("prepared") and not true_damage:
        damage=__import__("breakthrough_raid").absorb(s,victim,damage)
        if damage<=0:
            flash(s,victim,"結界吸收");return
    damage=min(c.hp,damage);c.hp=max(0,c.hp-damage);c.stress=min(100,c.stress+3)
    if s.get("range_v2"):__import__("shadow_ultimate").break_on_hit(w,s,victim,attacker,damage)
    if s.get("mixed") and s["teams"].get(attacker)==s["teams"].get(victim):
        s["friendly_hits"]+=1;s["friendly_damage"]+=damage
    s.setdefault("hostile",{})[victim]=attacker
    s["stagger"][victim]=t+(1 if guarded else 2) if s.get("raid") and victim=="beast1" else t+(2 if guarded else 5)
    s["pending"].pop(victim,None);s["buffer"].pop(victim,None);s["chain"].pop(victim,None)
    magic.interrupted(s,victim);clear_rotation(s,victim);flash(s,victim,f"-{damage:g}")
    if guarded and damage:
        presentation.emit(s,"perfect_guard" if 0<=t-s.get("guard_started",{}).get(victim,-99)<=(__import__("combat_stats").perfect_window(c) if c.combat_hp_cap is not None else 2) else "block",victim,origin=list(s["positions"][victim]))
        technique_practice(w,s,victim,"guard")
        if s.get("lab_flow") and 0<=t-s.get("guard_started",{}).get(victim,-99)<=(__import__("combat_stats").perfect_window(c) if c.combat_hp_cap is not None else 2):
            tech.recover(c,8);s.setdefault("riposte_until",{})[victim]=t+14
    if carry.impact(w,s,victim,s["positions"][attacker],damage):flash(s,victim,f"-{damage:g} 道具掉落")
    from daily_life import interrupt
    interrupt(w.daily[victim],w.minute)
    w.life_events.append({"type":"human_spatial_hit","minute":w.minute,"actor":attacker,"target":victim,"damage":damage})
    if c.hp<=0:
        presentation.emit(s,"defeat",victim,origin=list(s["positions"][victim]))
        tile=list(s["positions"][victim]);s["corpses"][victim]=tile
        for o in w.objects.values():
            if o["state"]=="carried" and o["owner"]==victim:o.update(state="dropped",owner=None,location=c.location,tile=tile)
        world_drops.release_dead(w);w.sync()

def tick(w,player_id):
    if not active(w):return
    ensure(w)
    s=state(w);h=w.settlement["hunt"];s["tick"]+=1;t=s["tick"]
    if s.get("range_v2"):__import__("shadow_ultimate").tick(w,s)
    if "magic" in s:magic.tick(w,s)
    if s.get("beast_magic_enabled"):__import__("beast_magic").tick(w,s)
    # Old persistent rotation entries are ignored, including on loaded saves.
    s.pop("rotation",None)
    for cid,v in list(s["flash"].items()):
        if v["until"]<=t:del s["flash"][cid]
    # Responsive strikes follow the current tile, while preserving startup facing.
    pending_order=list(s["pending"].items())
    if s.get("duel"):pending_order.sort(key=lambda item:item[0],reverse=bool(t%2))
    for cid,p in pending_order:
        if p["due"]>t or cid not in s["pending"]:continue
        del s["pending"][cid]
        c=w.characters[cid]
        if c.hp<=0 or cid not in s["positions"] or w.current_activity(cid)!="awake":continue
        if p.get("laser"):
            __import__("shadow_ultimate").resolve(w,s,cid,p);continue
        if not gear.valid_attack(w,s,cid,p):flash(s,cid,"武器已不在手中");continue
        if p.get("verb") in ranged.SPECS:
            ranged.release(w,s,cid,p);continue
        facing=p.get("facing",[1,0])
        origin=s["positions"][cid] if s.get("responsive") else p["origin"]
        cells=pending_cells(w,s,cid,p)
        if s.get("terrain_v2"):
            import battle_terrain
            raw=attack_cells(origin,facing,p.get("reach",1),p.get("wide",False),dimensions(s))
            if p.get("commit_shape")=="cleave":
                x,y=origin;dx,dy=facing;raw={(x+dx*i-dy*j,y+dy*i+dx*j) for i in range(1,p["reach"]+1) for j in (-1,0,1) if legal((x+dx*i-dy*j,y+dy*i+dx*j),set(),dimensions(s))}
            _,obstacles=battle_terrain.contact(s,origin,raw)
            if obstacles:
                strength=c.effective("STR");amount=round(strength*p.get("power",1)*.5)
                for obstacle in sorted(obstacles):
                    result=battle_terrain.damage(w,s,cid,obstacle,amount)
                    if result=="武器撞擊" and p.get("verb") in ("great_cleave","great_break","hunt_heavy"):
                        s["ready"][cid]=max(s["ready"].get(cid,0),t+8)
                flash(s,cid,"武器碰撞地形")
        presentation.emit(s,"strike",cid,origin=list(origin),facing=list(facing),reach=p.get("reach",1),heavy=p["style"]=="heavy",verb=p.get("verb","hunt_strike"),cells=[list(q) for q in sorted(cells)])
        if not s.get("responsive") and s["positions"][cid]!=p["origin"]:
            flash(s,cid,"揮空");continue
        beast_hit=beast_present(w) and h["beast_hp"]>0 and s["beast"] is not None and tuple(s["beast"]) in cells
        people_hit=[other for other,pos in s["positions"].items() if other!=cid and w.characters[other].hp>0 and tuple(pos) in cells and t>=s["dodge"].get(other,0)] if s.get("responsive") else []
        if s.get("lab_flow"):
            for other,pos in s["positions"].items():
                if other!=cid and tuple(pos) in cells and t<s["dodge"].get(other,0):
                    tech.recover(w.characters[other],8);presentation.emit(s,"perfect_dodge",other,origin=list(pos))
        # No faction immunity. Intent selects aim, never filters physical hits.
        if not beast_hit and not people_hit:
            clear_rotation(s,cid);flash(s,cid,"揮空");continue
        rotation=1+.10*abs(p.get("spin",0)) if p["style"]=="heavy" else 1.0
        # Only actual learned technique proficiency contributes; no hit-count exploit.
        proficiency=max(0,min(100,c.skills.get("technique_"+p.get("verb",""),0)))
        enchanted=magic.active_effect(s,cid,"enchant")
        power=p.get("power",1.0)*rotation*magic.on_hit(s,cid)*(1+.1*proficiency/100)
        clear_rotation(s,cid)
        effect=tech.effect(p.get("verb",""))
        if s.get("lab_flow"):
            tech.recover(c,min(p.get("paid_stamina",0),3))
            if effect=="tempo":s["ready"][cid]=max(t+1,s["ready"].get(cid,t)-2)
            if effect=="counter" and t<=s.get("riposte_until",{}).get(cid,-1):
                power*=1.35;s["riposte_until"].pop(cid,None)
        technique_practice(w,s,cid,p.get("verb",""))
        for other in people_hit:
            presentation.emit(s,"hit",other,origin=list(s["positions"][other]),heavy=p["style"]=="heavy")
            if p.get("special"):presentation.emit(s,"commit_hit",cid,origin=list(s["positions"][other]),mode=p.get("commit_mode"),name=p.get("commit_name"))
            if enchanted:presentation.emit(s,"enchanted_hit",cid,origin=list(s["positions"][other]))
            if effect=="interrupt" and other in s["pending"]:presentation.emit(s,"interrupt_hit",cid,origin=list(s["positions"][other]))
            local_power=power
            if s.get("lab_training") and p.get("verb")=="close_slash" and rear(s["positions"][other],origin,s["facing"].get(other,[1,0])):local_power*=1.6
            if effect=="rear" and rear(s["positions"][other],origin,s["facing"].get(other,[1,0])):
                local_power*=1.6;presentation.emit(s,"backstab",cid,origin=list(s["positions"][other]))
            if p.get("commit_shape")=="rear" and rear(s["positions"][other],origin,s["facing"].get(other,[1,0])):local_power*=1.5
            if p.get("commit_name")=="魔刃共鳴":
                effects=magic.init(s)["effects"].get(other,{})
                if effects.pop("ward",0)>t:effects.pop("counter_shell",None);presentation.emit(s,"armor_break",other,origin=list(s["positions"][other]))
            human_hit(w,s,cid,other,p["style"],local_power,pierce=p.get("commit_shape")=="cleave")
            if p.get("commit_shape")=="lance" and w.characters[other].hp>0:knockback(w,s,cid,other)
            if effect=="push" and w.characters[other].hp>0:knockback(w,s,cid,other)
            if s.get("lab_training") and p.get("verb")=="staff_circle" and w.characters[other].hp>0:knockback(w,s,cid,other)
        if beast_hit:
            if s.get("lab_training"):
                if (p.get("verb") in ("great_cleave","hunt_heavy") or effect=="armor") and s.get("beast_armor",0)>0:
                    s["beast_armor"]=max(0,s["beast_armor"]-12)
                    if not s["beast_armor"]:
                        s["beast_open"]=t+12;presentation.emit(s,"armor_break",cid,origin=list(s["beast"]))
                if (p.get("verb")=="close_slash" or effect=="rear") and rear(s["beast"],origin,s.get("beast_facing",[-1,0])):
                    power*=1.6;presentation.emit(s,"backstab",cid,origin=list(s["beast"]))
                    if s.get("beast_open",0)>t:
                        power*=1.4;s["beast_open"]=t
            if effect=="interrupt" and not s.get("beast_armor",0) and s["swing"] and t>=s.get("interrupt_ready",0):
                s["swing"]=None;s["interrupt_ready"]=t+25
                presentation.emit(s,"interrupt_hit",cid,origin=list(s["beast"]))
            if p.get("commit_shape")=="rear" and rear(s["beast"],origin,s.get("beast_facing",[-1,0])):power*=1.5
            if p.get("commit_shape")=="cleave":s["beast_armor"]=max(0,s.get("beast_armor",0)-24)
            if p.get("commit_shape")=="lance" and not s.get("beast_armor",0) and s["swing"]:s["swing"]=None
            damage=combat_core.strike(w,h,cid,p["style"],power)
            if s.get("lab_training") and (p.get("verb")=="staff_circle" or effect=="push") and h["beast_hp"]>0 and not s.get("beast_armor",0):knockback(w,s,cid,"beast")
            flash(s,"beast",f"-{damage}")
            presentation.emit(s,"hit","beast",origin=list(s["beast"]),heavy=p["style"]=="heavy",damage=damage)
            if p.get("special"):presentation.emit(s,"commit_hit",cid,origin=list(s["beast"]),mode=p.get("commit_mode"),name=p.get("commit_name"))
            if enchanted:presentation.emit(s,"enchanted_hit",cid,origin=list(s["beast"]))
            if h["beast_hp"]<=0:
                presentation.emit(s,"defeat","beast",origin=list(s["beast"]))
                s["swing"]=None;s["target"]=None;s["locks"].clear()
                for oid in h.get("beast_drops",[]):
                    if oid in w.objects:w.objects[oid]["tile"]=list(s["beast"])
                w.sync()
                if not s.get("responsive"):
                    s["pending"].clear();s["buffer"].clear();return
    if s.get("projectiles"):ranged.tick(w,s)
    if s.get("support_zones"):
        import ranged_support
        ranged_support.tick(w,s)
    swing=s["swing"]
    if swing and swing["due"]<=t:
        cells=beast_cells(s)
        s["swing"]=None
        for cid,p in s["positions"].items():
            if tuple(p) in cells and t<s["dodge"].get(cid,0):
                technique_practice(w,s,cid,"hunt_evade")
                if s.get("lab_flow"):tech.recover(w.characters[cid],8)
                presentation.emit(s,"perfect_dodge",cid,origin=list(p))
        victims=[cid for cid,p in s["positions"].items() if tuple(p) in cells and t>=s["dodge"].get(cid,0)]
        for cid in victims:
            c=w.characters[cid]
            # Temporary bridge to the shared health and injury bookkeeping.
            old_guard=w.settlement["guard_until"].get(cid)
            old_evade=h["evade_until"].pop(cid,None)
            guarded=s["guard"].get(cid,0)>t and forward(s["positions"][cid],s["beast"],s["facing"].get(cid,(1,0)))
            w.settlement["guard_until"][cid]=w.minute+1 if guarded else w.minute
            dmg=combat_core.hit(w,h,cid,magic.ward(s,cid)*rotation_risk(s,cid)*gear.protection(w,s,cid)*swing.get("damage",1.0))
            if dmg and s.get("range_v2"):__import__("shadow_ultimate").break_on_hit(w,s,cid,"beast",dmg)
            if guarded and dmg:
                presentation.emit(s,"perfect_guard" if 0<=t-s.get("guard_started",{}).get(cid,-99)<=(__import__("combat_stats").perfect_window(c) if c.combat_hp_cap is not None else 2) else "block",cid,origin=list(p))
            if s.get("lab_training") and guarded and 0<=t-s.get("guard_started",{}).get(cid,-99)<=(__import__("combat_stats").perfect_window(c) if c.combat_hp_cap is not None else 2):
                s["beast_open"]=t+12;s["ready"]["beast"]=max(s["ready"].get("beast",0),t+12)
                if s.get("lab_flow"):
                    tech.recover(c,8);s.setdefault("riposte_until",{})[cid]=t+14
            dropped=carry.impact(w,s,cid,s["beast"],dmg)
            if dmg:magic.interrupted(s,cid);clear_rotation(s,cid)
            if guarded and dmg:technique_practice(w,s,cid,"guard")
            if old_guard is None:w.settlement["guard_until"].pop(cid,None)
            else:w.settlement["guard_until"][cid]=old_guard
            if old_evade is not None:h["evade_until"][cid]=old_evade
            if dmg:
                presentation.emit(s,"hit",cid,origin=list(p))
                s["stagger"][cid]=t+(2 if guarded else 5);s["last_action"][cid]=t
                s["buffer"].pop(cid,None);s["chain"].pop(cid,None)
            if dmg and cid in s["pending"]:
                s["pending"].pop(cid,None);flash(s,cid,"攻擊中斷")
            else:flash(s,cid,f"-{dmg}"+(" 道具掉落" if dropped else ""))
            if c.hp<=0:
                s["corpses"][cid]=list(s["positions"][cid])
                for o in w.objects.values():
                    if o["state"]=="carried" and o["owner"]==cid:
                        o.update(state="dropped",owner=None,location=WILD,tile=list(s["positions"][cid]))
                world_drops.release_dead(w);w.sync()
        if not victims:flash(s,"beast","落空")
    ensure(w)
    for cid in list(s["positions"]):
        q=queued(w,cid)
        if q and not busy(s,cid) and magic.allow_physical(w,s,cid,q[0]["verb"]):
            cmd=q.pop(0)
            if not q:s["buffer"].pop(cid,None)
            if not execute(w,cid,cmd["verb"],cmd["direction"]):
                # Failed resource/terrain requirement interrupts the chain visibly.
                s["buffer"].pop(cid,None);s["chain"].pop(cid,None)
                flash(s,cid,"連段中斷")
        c=w.characters[cid]
        if s.get("lab_flow") and t>=s["stagger"].get(cid,0) and not attack_rotation(s,cid):
            tech.recover(c,(.12 if busy(s,cid) or cid in magic.init(s)["casting"] else .35) if s.get("survival") else (.65 if busy(s,cid) or cid in magic.init(s)["casting"] else 1.25))
        if stage(w,cid)=="可行動" and t-s["last_action"].get(cid,-100)>=10:
            if not s.get("lab_flow"):c.stamina=min(c.max_stamina,c.stamina+.3)
            if (s.get("chapter_scene") or ((cid=="a" or s.get("duel")) and s.get("lab_custom_stats"))) and cid not in magic.init(s)["casting"] and cid not in s.get("raid_ritual",{}).get("channels",{}) and cid not in s.get("beast_magic",{}).get("casts",{}) and t%10==0:
                c.mana=min(c.attributes["MANA_CAP"],c.mana+.01*c.effective("MANA_REC"))
    if not s["positions"]:return
    if s.get("responsive") and not s.get("duel"):
        for cid,other in list(s.get("hostile",{}).items()):
            if cid==player_id or cid not in s["positions"] or other not in s["positions"]:continue
            if distance(s["positions"][cid],s["positions"][other])==1:
                action(w,cid,"hunt_strike",direction_to(s["positions"][cid],s["positions"][other]))
            elif not busy(s,cid):
                pos=s["positions"][cid]
                blocked=terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}
                if beast_present(w) and h["beast_hp"]>0 and s["beast"] is not None:blocked.add(tuple(s["beast"]))
                n=step_toward(pos,s["positions"][other],blocked,dimensions(s))
                if tuple(pos)!=n:move(w,cid,n[0]-pos[0],n[1]-pos[1])
    if not beast_present(w) or h["beast_hp"]<=0:return
    # Species sensing is direct and only considers residents within perception radius.
    sense=arena_monsters.profile(s).get("sense",12) if s.get("lab_training") else 12
    pursuit=s.get("beast_laser_pursuit",{})
    tracked=pursuit.get("source") if pursuit.get("until",0)>t else None
    candidates=[cid for cid,p in s["positions"].items() if cid==tracked or (distance(p,s["beast"])<=sense and not __import__("scout_combat").beast_hidden(w,s,cid,sense))]
    if not candidates and s.get("arena_terrain") is not None and not s["swing"] and t>=s["move_ready"].get("beast",0):
        cx,cy=dimensions(s)[0]//2,dimensions(s)[1]//2
        route=tuple((cx+dx,cy+dy) for dx,dy in ((0,0),(20,0),(20,-20),(-20,-20),(-20,20),(20,20))) if dimensions(s)!=grid.SMALL else ((13,9),(23,9),(23,4),(6,4),(6,14),(23,14))
        alert=s.get("beast_alert",{})
        if alert.get("until",0)>t:
            blocked=terrain(w)|{tuple(v) for v in s["positions"].values()}
            s["beast"]=list(step_toward(s["beast"],alert["tile"],blocked,dimensions(s)))
            s["move_ready"]["beast"]=t+arena_monsters.profile(s)["speed"]
            if distance(s["beast"],alert["tile"])<=1:s.pop("beast_alert",None)
            return
        idx=s.get("patrol_index",0)
        if distance(s["beast"],route[idx])<=1:idx=(idx+1)%len(route)
        s["patrol_index"]=idx;s["target"]=None
        blocked=terrain(w)|{tuple(v) for v in s["positions"].values()}
        s["beast"]=list(step_toward(s["beast"],route[idx],blocked,dimensions(s)));s["move_ready"]["beast"]=t+4
    if not s["swing"] and t>=s["ready"].get("beast",0) and candidates:
        target=min(candidates,key=lambda cid:(distance(s["positions"][cid],s["beast"]),cid)) if s.get("arena_monster") in ("stalker","pursuer") else beast_species.choose_target(w,h["beast_species"],candidates)
        if tracked in candidates:target=tracked
        if s.get("arena_monster")=="spell_hunter" and tracked not in candidates and s.get("lab_training"):
            # A nearby active emission, not hidden mana capacity or learned skill.
            casting=magic.init(s)["casting"]
            emitters=[cid for cid in candidates if cid in casting and distance(s["positions"][cid],s["beast"])<=8]
            target=min(emitters or candidates,key=lambda cid:(distance(s["positions"][cid],s["beast"]),cid))
        s["target"]=target;h["beast_target"]=target
        p=s["positions"][target];b=s["beast"]
        dist=distance(p,b);traits=arena_monsters.profile(s)
        if dist<=traits["range"] and (dist==1 or p[0]==b[0] or p[1]==b[1]):
            s["beast_moves"]+=1
            reach,wide,windup,recovery,kind,mult=arena_monsters.attack(s,dist)
            facing=direction_to(b,p);s["beast_facing"]=list(facing)
            cells=attack_cells(b,facing,reach,wide,dimensions(s))-terrain(w)
            s["swing"]={"target":target,"tile":list(p),"due":t+windup,"cells":[list(q) for q in sorted(cells)],"kind":kind}
            if s.get("lab_training"):s["swing"]["damage"]=mult
            presentation.emit(s,"monster_windup","beast",origin=list(b),facing=list(facing),reach=reach,move=kind)
            s["ready"]["beast"]=t+recovery
        elif t>=s["move_ready"].get("beast",0):
            blocked=terrain(w)|{tuple(v) for v in s["positions"].values()}
            next_tile=step_toward(b,p,blocked,dimensions(s))
            if tuple(b)!=next_tile:s["beast_facing"]=list(direction_to(b,next_tile))
            s["beast"]=list(next_tile)
            s["move_ready"]["beast"]=t+max(1,traits["speed"]//2 if target==tracked else traits["speed"])+(2 if fusion.active(s,next_tile,"ice") else 0)
    # Autonomous local tactics. No LLM call in the frame loop.
    for cid,p in list(s["positions"].items()):
        if cid==player_id or (s.get("responsive") and s.get("hostile",{}).get(cid) in s["positions"]):continue
        c=w.characters[cid]
        if w.current_activity(cid)!="awake":continue
        if distance(p,s["beast"])>8:continue
        trained=c.skills.get("blade",0)>=40
        if trained and c.hp>25 and c.stamina>=8:
            if distance(p,s["beast"])<=1:
                if s["swing"] and tuple(p) in beast_cells(s) and c.stamina>=4:action(w,cid,"hunt_evade")
                else:action(w,cid,"hunt_strike",direction_to(p,s["beast"]))
            elif t>=max(s["move_ready"].get(cid,0),s["ready"].get(cid,0),s["stagger"].get(cid,0)) and cid not in s["pending"]:
                blocked=terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}|{tuple(s["beast"])}
                s["positions"][cid]=list(step_toward(p,s["beast"],blocked,dimensions(s)));s["move_ready"][cid]=t+3
        elif t>=s["move_ready"].get(cid,0):
            # In the laboratory group, flee toward a real shelter destination.
            if "arena_terrain" in s:
                shelter=(2,16)
                if distance(p,shelter)<=1:continue
                blocked=terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}|{tuple(s["beast"])}
                n=step_toward(p,shelter,blocked,dimensions(s))
                if n!=tuple(p):move(w,cid,n[0]-p[0],n[1]-p[1])
                s["move_ready"][cid]=t+4
                continue
            # Ordinary residents flee the threat, not a scripted death.
            opts=[]
            for dx,dy in DIRS:
                n=(p[0]+dx,p[1]+dy)
                if legal(n,terrain(w)|{tuple(v) for k,v in s["positions"].items() if k!=cid}|{tuple(s["beast"])},dimensions(s)):
                    opts.append((distance(n,s["beast"]),dx,dy))
            if opts:
                _,dx,dy=max(opts);move(w,cid,dx,dy)
                s["move_ready"][cid]=t+4
def validate(w,s):
    if isinstance(s,dict):
        for key in EXTRA:s.setdefault(key,{})
        s.setdefault("beast_moves",0)
    if isinstance(s,dict):
        gear.validate(w,s)
        import magic_physics
        magic_physics.validate(s)
        import magic_composition
        magic_composition.validate(s)
        fusion.validate(s)
        if "study_magic" in s:
            import magic_knowledge
            magic_knowledge.validate(w,s)
    if not isinstance(s,dict) or type(s.get("tick")) is not int or s["tick"]<0:raise ValueError("Invalid spatial tick")
    for key in ("positions","pending","ready","move_ready","guard","flash","corpses"):
        if not isinstance(s.get(key),dict):raise ValueError("Invalid spatial "+key)
    for p in list(s["positions"].values())+list(s["corpses"].values())+([s["beast"]] if s.get("beast") is not None else []):
        if not isinstance(p,list) or len(p)!=2 or any(type(x) is not int for x in p) or not legal(p,set(),dimensions(s)):raise ValueError("Invalid spatial position")
    if not set(s["positions"])<=set(w.characters):raise ValueError("Invalid spatial character")
    for key in EXTRA:
        if not isinstance(s[key],dict) or not set(s[key])<=set(w.characters):raise ValueError("Invalid spatial "+key)
    if any(not isinstance(v,list) or tuple(v) not in DIRS for v in s["facing"].values()):raise ValueError("Invalid facing")
    migrate_buffer(s)
    for q in s["buffer"].values():
        if not isinstance(q,list) or not 1<=len(q)<=QUEUE_MAX:raise ValueError("Invalid combat queue")
        for cmd in q:
            if not isinstance(cmd,dict) or set(cmd)!={"verb","direction"} or cmd["verb"] not in COMMANDS or (cmd["direction"] is not None and (not isinstance(cmd["direction"],list) or tuple(cmd["direction"]) not in DIRS)):raise ValueError("Invalid queued command")
    if any(type(v) is not int or v<0 for key in ("dodge","stagger","last_action") for v in s[key].values()):raise ValueError("Invalid combat timer")
