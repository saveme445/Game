"""Endurance raid: bounded full battle map, persistent ritual work and physical shields.
The fixed 100ms engine tick is unchanged. All AI movement and damage are resolved by the engine."""
from math import sin,cos,pi
from collections import Counter
import spatial_combat as sc, arena_grid as grid, battle_terrain as bt
import eclipse_raid as e, breakthrough_raid as br, raid_arena as raid, beast_magic as bm
import parallel_magic as magic, species_stats as species
from game import HOME
SIZE=(96,64)
CENTER=(48,32)
RADIUS=22
WORK=2000
NODE_WORK=100
GUARDS=("a","guard2","guard3","blade1","blade2","ranger2")
SUPPORT=("ranger1","medic")
SHELTERS=((12,12),(84,12),(12,52),(84,52),(48,4),(48,60),(16,32),(80,32))
# (radius, windup ticks, cooldown ticks, raw damage, mana)
ATTACKS={"claw":(3,24,95,125,0),"rupture":(4,38,125,155,15),"lance":(1,38,140,175,18),"collapse":(5,48,180,200,22),"cataclysm":(0,140,1800,230,45),"summon":(0,50,700,0,25)}
NAMES={"claw":"碎骨重爪","rupture":"地脈裂爆","lance":"蝕界光束","collapse":"斷陣坍縮","cataclysm":"全域蝕界天災","summon":"深淵孵化"}

def configure(lab):
    br.configure(lab);w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
    d.pop("prepared",None);d["wards"]={};d["ward_pool_members"]=[];d["ward_spent"]=0
    d["endurance"]=True;d["home"]=[4,32];d["shield"]={cid:{"durability":1800,"max":1800,"until":0,"facing":[1,0]} for cid in GUARDS}
    d["global_casts"]=0;d["next_global"]=0;d["next_attack"]=50;d["next_summon"]=2600;d["add_ready"]={};d["medic_cast"]=None
    d["supplies"]={cid:8 for cid in d["party"]};d["rest_until"]={};d["retreat"]=False
    d["preparation"]={"charged_crystals":36,"energy_per_crystal":250,"materials":72,"physical_shields":6,"shield_durability":10800,"medical_kits":160}
    s["arena_size"]=list(SIZE);s["arena_terrain"]=[];s["terrain_features"]=[];s["terrain_objects"]={};s["terrain_delta"]={};s["terrain_debris"]={};bt.invalidate(s)
    # Grounded shelter rocks; a shelter is terrain cover, never a magic barrier.
    for x,y in SHELTERS:
        for dx,dy in ((-3,0),(3,0),(0,-3),(0,3)):
            s["arena_terrain"].append([x+dx,y+dy])
    bt.setup(s);s["terrain_features"]=[];bt.invalidate(s)
    r.update(center=list(CENTER),nodes=[[CENTER[0]+round(RADIUS*sin(2*pi*i/12)),CENTER[1]-round(RADIUS*cos(2*pi*i/12))] for i in range(12)],radius=RADIUS,prepared=False,mode="endurance",group=None,finished=False,completed={},channels={},energy={},pulses=0,focus=None,work=0,node_work=[0]*12,paid=False,charge=0,paused=False,contributors={},crystals={cid:3 for cid in r["participants"]},materials={cid:6 for cid in r["participants"]})
    b=w.characters[e.BOSS];b.hp=b.max_hp;s["positions"][e.BOSS]=list(CENTER)
    for i,cid in enumerate(r["participants"]):
        c=w.characters[cid];c.name="術士 "+str(i+1)
        c.attributes.update(CON=85,END=90,AGI=80,SPD=85,REF=75,MANA_REC=95,MANA_OUT=95,MANA_CTL=95)
        __import__("combat_stats").enable(c);c.stamina=c.max_stamina;c.mana=c.attributes["MANA_CAP"]
        p=r["nodes"][i];s["positions"][cid]=[p[0]+(1 if p[0]>=CENTER[0] else -1),p[1]]
        magic.init(s)["known"][cid]=[k for k in magic.init(s)["known"][cid] if k not in ("ward","counter_shell")]
    for i,cid in enumerate(GUARDS):
        c=w.characters[cid];c.name="重盾騎士 "+str(i+1);__import__("lab_builds").apply(c,__import__("lab_builds").PRESETS["vanguard"])
        __import__("lab_builds").kit(w,s,cid,"short_sword");lab.duel["builds"][cid]="vanguard"
        angle=2*pi*i/len(GUARDS);s["positions"][cid]=[CENTER[0]+round(17*sin(angle)),CENTER[1]-round(17*cos(angle))]
        magic.init(s)["known"][cid]=[]
    s["positions"]["ranger1"]=[34,31];s["positions"]["medic"]=[30,33]
    w.sync();sc.ensure(w);lab.pov=False;lab.observer="duel"
    return lab

def visible(w,s,cid,q):
    return bt.actor_visible(w,s,cid,q)
def blocked(w,s,cid):
    return sc.terrain(w)|{tuple(p) for k,p in s["positions"].items() if k!=cid}
def go(w,s,cid,q,sprint=False):
    p=s["positions"][cid];b=blocked(w,s,cid);q=tuple(q)
    if tuple(p)==q:return False
    n=q if grid.distance(p,q)==1 and grid.legal(q,b,sc.dimensions(s)) else grid.step(p,q,b,sc.dimensions(s),limit=512)
    return tuple(p)!=n and sc.move(w,cid,n[0]-p[0],n[1]-p[1],sprint=sprint)
def shelter(p):
    return any(grid.distance(p,q)<=4 for q in SHELTERS)
def cells(w,s,kind,origin,target):
    if kind=="cataclysm":
        if s["twenty"].get("world_raid"):return __import__("world_raid").global_preview(w,s,origin)
        return {(x,y) for x in range(SIZE[0]) for y in range(SIZE[1]) if not shelter((x,y))}-sc.terrain(w)
    if kind=="summon":return set()
    if kind=="lance":
        return {q for p in bt.line(origin,target) for q in raid.disk(s,p,1)}-sc.terrain(w)
    return raid.disk(s,target,ATTACKS[kind][0])-sc.terrain(w)

def cast(w,s,kind,target):
    d=s["twenty"];b=w.characters[e.BOSS];t=s["tick"];p=s["positions"][e.BOSS]
    if kind not in ATTACKS or d["zones"] or b.hp<=0 or t<d["ready"].get(kind,0):return False
    radius,wind,cd,raw,mana=ATTACKS[kind]
    if b.mana<mana or b.stamina<8:return False
    if kind=="cataclysm" and (d["global_casts"]>=3 or t<d["next_global"]):return False
    if kind not in ("cataclysm","summon") and (grid.distance(p,target)>40 or not visible(w,s,e.BOSS,target)):return False
    if kind=="summon" and d["summons"]>=3:return False
    b.mana-=mana;b.stamina-=8
    if kind=="cataclysm":d["global_casts"]+=1;d["next_global"]=t+1800
    # Telegraph is frozen at start; no homing during the windup.
    d["zones"]=[{"actor":e.BOSS,"kind":kind,"label":NAMES[kind],"origin":p[:],"center":list(target),"start":t,"due":t+wind,"cells":[list(q) for q in sorted(cells(w,s,kind,p,target))],"damage":round(raw*(1+.10*(d["phase"]-1))),"hp":b.hp}]
    d["ready"][kind]=t+cd;d["next_attack"]=t+wind+65
    s["ready"][e.BOSS]=t+wind+4;d["events"][kind+"_start"]+=1
    return True

def brace(w,s,cid,origin):
    d=s["twenty"];row=d["shield"].get(cid);c=w.characters[cid];p=s["positions"].get(cid)
    if not row or not p or c.hp<=0 or row["durability"]<=0 or c.stamina<4 or s["tick"]<s["stagger"].get(cid,0):return False
    facing=sc.direction_to(p,origin)
    if tuple(facing) not in grid.DIRS:return False
    sc.aim(w,cid,facing);row.update(until=s["tick"]+12,facing=list(facing));s["guard"][cid]=s["tick"]+12
    c.stamina-=2;return True

def protector(w,s,victim,origin):
    d=s["twenty"];p=s["positions"].get(victim)
    if not p:return None
    for cid,row in d["shield"].items():
        q=s["positions"].get(cid)
        if cid==victim or not q or w.characters[cid].hp<=0 or s["tick"]<s["stagger"].get(cid,0) or row["until"]<=s["tick"] or row["durability"]<=0 or w.characters[cid].stamina<6:continue
        if grid.distance(p,q)>2 or grid.distance(q,origin)>=grid.distance(p,origin):continue
        fx,fy=row["facing"];dx,dy=origin[0]-q[0],origin[1]-q[1]
        if fx*dx+fy*dy<=0:continue
        # Protected ally must actually be behind the shield, not next to its front.
        ax,ay=p[0]-q[0],p[1]-q[1]
        if ax*fx+ay*fy>=0 or abs(ax*fy-ay*fx)>1:continue
        return cid
    return None

def intercept(w,s,attacker,victim,raw,origin):
    d=s["twenty"];guard=protector(w,s,victim,origin) if victim in s["raid_ritual"]["participants"] else None
    if guard:
        row=d["shield"][guard];c=w.characters[guard]
        # No extra HP layer: the knight receives real damage, stamina expenditure and wear.
        wear=min(row["durability"],max(1,round(raw*.35)));row["durability"]-=wear;c.stamina-=6
        sc.human_hit(w,s,attacker,guard,"normal",1,direct_damage=round(raw*.60))
        d["events"]["shield_intercept"]+=1;d["events"]["shield_wear"]+=wear
        if d.get("challenge") and guard==d.get("manual_actor"):d["challenge"]["manual_blocks"]+=1
        sc.flash(s,guard,"重盾掩護")
        return True
    return False

def hit(w,s,attacker,victim,raw,origin,allow_cover=True):
    if s["twenty"].get("apex",{}).get("finisher"):
        raw=__import__("apex_finisher").absorb(w,s,attacker,victim,raw,origin)
        if raw<=0:return False
    if allow_cover and intercept(w,s,attacker,victim,raw,origin):return False
    d=s["twenty"];row=d["shield"].get(victim)
    if row and row["until"]>s["tick"] and row["durability"]>0 and w.characters[victim].stamina>=6:
        q=s["positions"][victim];fx,fy=row["facing"]
        if fx*(origin[0]-q[0])+fy*(origin[1]-q[1])>0:
            wear=min(row["durability"],max(1,round(raw*.35)));row["durability"]-=wear;w.characters[victim].stamina-=6;raw=round(raw*.6);d["events"]["shield_self"]+=1
    before=w.characters[victim].hp;sc.human_hit(w,s,attacker,victim,"normal",1,direct_damage=raw)
    return w.characters[victim].hp<before

def escape(w,s,cid,danger,origin,goal=None):
    p=s["positions"][cid];b=blocked(w,s,cid)
    if tuple(p) not in danger:return False
    # Local search of legal exit, not nearest arbitrary safe tile in the entire world.
    from collections import deque
    queue=deque([(tuple(p),None)]);seen={tuple(p)}
    while queue and len(seen)<1200:
        q,first=queue.popleft()
        if q not in danger and first:
            return sc.move(w,cid,first[0]-p[0],first[1]-p[1],sprint=True)
        directions=grid.DIRS if goal is None else sorted(grid.DIRS,key=lambda delta:grid.distance((q[0]+delta[0],q[1]+delta[1]),goal))
        for dx,dy in directions:
            n=(q[0]+dx,q[1]+dy)
            if n not in seen and grid.legal(n,b,sc.dimensions(s)):seen.add(n);queue.append((n,first or n))
    return False

def pay(w,s,cid):
    r=s["raid_ritual"];c=w.characters[cid]
    if cid in r["contributors"]:return True
    if c.mana<60 or c.stamina<30 or r["materials"].get(cid,0)<6:return False
    c.mana-=60;c.stamina-=30;r["materials"][cid]-=6;r["contributors"][cid]=True
    return True

def ritual(w,s):
    d=s["twenty"];r=s["raid_ritual"];t=s["tick"]
    if t>=r["release_until"]:r["released_cells"]=[]
    if r["finished"]:return
    work_max=r.get("work_max",WORK)
    old=set(r["channels"]);active={}
    for i,cid in enumerate(r["participants"]):
        c=w.characters[cid]
        if c.hp<=0 or s["positions"].get(cid)!=r["nodes"][i] or t<s["stagger"].get(cid,0) or bm.active(s,cid,"silence") or cid in magic.init(s)["casting"] or c.stamina<1 or cid in d["rest_until"]:continue
        if not pay(w,s,cid):continue
        active[cid]={"actor":cid,"slot":i,"tile":r["nodes"][i],"start":t-r["node_work"][i],"due":t-r["node_work"][i]+NODE_WORK,"hp":c.hp}
        r["node_work"][i]=min(NODE_WORK,r["node_work"][i]+1)
        if r["node_work"][i]>=NODE_WORK:r["completed"][i]=t
    departed=old-set(active)
    if departed:d["events"]["ritual_interruptions"]+=len(departed)
    if set(active)-old and r["work"]>0:d["events"]["ritual_resumes"]+=len(set(active)-old)
    r["channels"]=active
    full=len(active)==12 and len(r["completed"])==12
    if not full:
        r["focus"]=None
        if r["group"] is not None:d["events"]["core_pauses"]+=1
        r["group"]=None;r["paused"]=r["work"]>0
        return
    if r["group"] is None:d["events"]["core_starts"]+=1
    r["paused"]=False;r["work"]=min(work_max,r["work"]+1);r["group"]={"start":t-r["work"],"anchors_due":t-r["work"],"due":t+(work_max-r["work"])}
    for ch in active.values():ch["phase"]="core"
    # Every 20 seconds of active casting consumes additional personal mana.
    if r["work"]%200==0 and r["focus"] is None:
        if any(w.characters[cid].mana<1 for cid in active):r["work"]-=1;r["group"]=None;r["paused"]=True;return
        for cid in active:w.characters[cid].mana-=1
    if r["work"]<work_max:return
    boss=s["positions"].get(e.BOSS)
    if not boss or grid.distance(boss,r["center"])>42 or sum(visible(w,s,cid,boss) for cid in active)<2:
        r["work"]=work_max-1;r["paused"]=True;return
    # Three stored 3000-unit pulses, 200s of actual simultaneous construction each.
    # Each has a real 2-second warning, no forced HP transition.
    if r["focus"] is None:r["focus"]=boss[:];r["focus_due"]=t+20;return
    if t<r["focus_due"]:return
    footprint=raid.disk(s,r["focus"],7)-sc.terrain(w)
    raw=round(250*14*sum((.5+.5*w.characters[cid].effective("MANA_OUT")/100)*(.5+.5*w.characters[cid].effective("MANA_CTL")/100) for cid in active))
    before=w.characters[e.BOSS].hp
    for cid,p in list(s["positions"].items()):
        if cid not in active and w.characters[cid].hp>0 and tuple(p) in footprint:
            damage=__import__("damage_falloff").radial(raw,r["focus"],p,7) if d.get("world_raid") else raw
            if damage:sc.human_hit(w,s,r["participants"][0],cid,"normal",1,direct_damage=damage)
    d["pulse_damage"].append(before-w.characters[e.BOSS].hp);d["charge_spent"]+=3000
    for cid in active:r["crystals"][cid]-=1
    r["release_start"]=t;r["release_center"]=r["focus"][:];r["pulses"]+=1;r["work"]=0;r["group"]=None;r["focus"]=None;r["released_cells"]=[list(q) for q in sorted(footprint)];r["release_until"]=t+30
    d["exposure_until"]=t+200;s["raid"]["events"]["ritual_release"]+=1
    if r["pulses"]>=r.get("pulse_max",3) or w.characters[e.BOSS].hp<=0:r["finished"]=True;r["channels"]={}

def boss_ai(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];t=s["tick"];p=s["positions"][e.BOSS];b=w.characters[e.BOSS]
    if d["zones"]:return
    enemies=[cid for cid in d["party"] if cid in s["positions"] and w.characters[cid].hp>0 and visible(w,s,e.BOSS,s["positions"][cid])]
    if not enemies:return
    if t>=d["next_attack"]:
        # Prefer visible spellcasters, but not private HP or future actions.
        target=min(enemies,key=lambda cid:grid.distance(p,s["positions"][cid])-6*(cid in s["raid_ritual"]["channels"]))
        q=s["positions"][target]
        global_due=d["global_casts"]<3 and t>=d["next_global"] and d["phase"]>=d["global_casts"]+2
        if global_due and cast(w,s,"cataclysm",p):return
        if not global_due and t>=d["next_summon"] and d["summons"]<2 and cast(w,s,"summon",p):d["next_summon"]=t+2600;return
        choices=("claw",) if global_due else ("collapse","lance","rupture","claw") if d["phase"]>=2 else ("rupture","lance","claw")
        # Rotate attacks by use count; each has a real cooldown.
        for kind in sorted(choices,key=lambda k:d["events"][k+"_start"]):
            if kind=="claw" and grid.distance(p,q)>5:continue
            if cast(w,s,kind,q):return
    if t%10==0:
        # Territorial boss paces in central combat area; can close on a visible target.
        target=min(enemies,key=lambda cid:grid.distance(p,s["positions"][cid]))
        q=s["positions"][target]
        if grid.distance(p,q)>7 and grid.distance(p,d.get("center",CENTER))<13:go(w,s,e.BOSS,q)
        elif grid.distance(p,d.get("center",CENTER))>=13:go(w,s,e.BOSS,d.get("center",CENTER))

def resolve(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];t=s["tick"]
    if not d["zones"]:return
    z=d["zones"][0]
    if w.characters[e.BOSS].hp<=0 or z["hp"]-w.characters[e.BOSS].hp>=400:
        d["zones"]=[];d["events"]["cast_interrupted"]+=1;return
    if t<z["due"]:return
    d["zones"]=[]
    if z["kind"]=="summon":
        e.spawn(lab)
        for cid in list(s["positions"]):
            if cid.startswith("abyss_"+str(d["summons"]-1)+"_"):
                kind=s["multi_species"][cid];species.apply(w.characters[cid],kind,{k:round(v*.85) for k,v in species.PROFILES[kind].items()})
    else:
        footprint=set(map(tuple,z["cells"]))
        targets=list(s["positions"].items())
        # Training: resolve protected caster exposure before shield bearer self-hit.
        if d.get("challenge"):targets.sort(key=lambda row:row[0] not in s["raid_ritual"]["participants"])
        for cid,p in targets:
            if cid==e.BOSS or w.characters[cid].hp<=0 or s["dodge"].get(cid,0)>t:continue
            if d.get("world_raid"):
                wr=__import__("world_raid")
                if not wr.full_zone(w,s,z,p):continue
                raw=wr.damage(z,p)
            else:
                if tuple(p) not in footprint:continue
                raw=z["damage"]
            if raw>0 and hit(w,s,e.BOSS,cid,raw,z["origin"]):
                d["events"][z["kind"]+"_hit"]+=1
                if z["kind"]=="collapse" and w.characters[cid].hp>0:bm.apply_status(s,cid,"silence",e.BOSS)
        sc.presentation.emit(s,"monster_magic",e.BOSS,origin=z["origin"],cells=z["cells"],name=z["label"],spell=z["kind"])
    d["events"][z["kind"]+"_release"]+=1

def attack_target(w,s,cid,target,ranged=False):
    p=s["positions"][cid];q=s["positions"][target];dist=grid.distance(p,q)
    aligned=p[0]==q[0] or p[1]==q[1]
    if ranged:
        if aligned and 3<=dist<=30 and not sc.busy(s,cid):
            f=sc.direction_to(p,q);ray=set(bt.line(p,q))-{tuple(q)}
            if not any(tuple(x) in ray and k not in (cid,target) for k,x in s["positions"].items()):
                sc.aim(w,cid,f);return sc.submit(w,cid,"sniper_shot" if cid in s.get("sniper_actors",[]) else "bow_power")
        if dist<=5:
            choices=[(p[0]+dx,p[1]+dy) for dx,dy in grid.DIRS if grid.legal((p[0]+dx,p[1]+dy),blocked(w,s,cid),sc.dimensions(s))]
            if choices:return go(w,s,cid,max(choices,key=lambda x:grid.distance(x,q)),True)
        choices=[(q[0],p[1]),(p[0],q[1])]
        choices=[x for x in choices if grid.legal(x,blocked(w,s,cid),sc.dimensions(s)) and 5<=grid.distance(x,q)<=30]
        if choices:return go(w,s,cid,min(choices,key=lambda x:grid.distance(x,p)))
        return False
    if aligned and dist<=2 and not sc.busy(s,cid):
        sc.aim(w,cid,sc.direction_to(p,q));return sc.submit(w,cid,"hunt_strike")
    if dist>1:return go(w,s,cid,q,True)
    return False

def medic_ai(lab,cid):
    w=lab.w;s=sc.state(w);d=s["twenty"];c=w.characters[cid];p=s["positions"][cid];t=s["tick"]
    casts=d.get("medic_casts")
    active=casts.get(cid) if casts is not None else d["medic_cast"]
    if active:
        target=active["target"]
        if p!=active["origin"] or c.hp<active["hp"] or target not in s["positions"] or w.characters[target].hp<=0:
            (casts.pop(cid,None) if casts is not None else d.update(medic_cast=None));return
        if t>=active["due"]:
            q=w.characters[target]
            if grid.distance(p,s["positions"][target])<=8:
                amount=min(q.max_hp-q.hp,round(45+50*c.effective("MANA_OUT")/100));q.hp+=amount;d["events"]["healed"]+=amount
            (casts.pop(cid,None) if casts is not None else d.update(medic_cast=None))
        return
    injured=[x for x in d["party"] if x!=cid and x in s["positions"] and 0<w.characters[x].hp<.7*w.characters[x].max_hp and visible(w,s,cid,s["positions"][x])]
    if injured:
        target=min(injured,key=lambda x:w.characters[x].hp/w.characters[x].max_hp+grid.distance(p,s["positions"][x])*.015)
        if grid.distance(p,s["positions"][target])<=8 and c.mana>=12 and not sc.busy(s,cid):
            c.mana-=12;c.stamina=max(0,c.stamina-5);row={"target":target,"origin":p[:],"hp":c.hp,"due":t+25};(casts.update({cid:row}) if casts is not None else d.update(medic_cast=row));return
        if grid.distance(p,s["positions"][target])>8:go(w,s,cid,s["positions"][target],True);return
    if grid.distance(p,s["positions"][e.BOSS])<12:go(w,s,cid,[d.get("center",CENTER)[0]-26,d.get("center",CENTER)[1]],True)

def hero_ai(lab,cid,danger,z):
    w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"];t=s["tick"];c=w.characters[cid];p=s["positions"][cid];b=s["positions"][e.BOSS]
    if d["retreat"] or c.hp<.14*c.max_hp:
        go(w,s,cid,d["home"],True);return
    if r["focus"] and grid.distance(p,r["focus"])<=8 and cid not in r["participants"]:
        escape(w,s,cid,raid.disk(s,r["focus"],8),r["focus"]);return
    guards=d.get("guards",GUARDS);role=d.get("roles",{}).get(cid)
    if z and (tuple(p) in danger or (d.get("world_raid") and z["kind"]=="cataclysm" and __import__("world_raid").full_zone(w,s,z,p))):
        d["rest_until"].pop(cid,None)
        # Shield knights try to physically interpose during localized attacks.
        if cid in guards and z["kind"]!="cataclysm":
            threatened=[x for x in r["participants"] if x in s["positions"] and tuple(s["positions"][x]) in danger and grid.distance(p,s["positions"][x])<=6]
            if threatened:
                victim=min(threatened,key=lambda x:grid.distance(p,s["positions"][x]));q=s["positions"][victim];f=sc.direction_to(q,z["origin"]);target=(q[0]+f[0],q[1]+f[1])
                if tuple(p)==target:brace(w,s,cid,z["origin"]);return
                if z["due"]-t>=8 and grid.legal(target,blocked(w,s,cid),sc.dimensions(s)):go(w,s,cid,target,True);return
        if cid in r["participants"] and protector(w,s,cid,z["origin"]):return
        if z["kind"]=="cataclysm":
            if d.get("world_raid") and tuple(p) not in danger:go(w,s,cid,min(d["shelters"],key=lambda q:grid.distance(p,q)),True)
            else:escape(w,s,cid,danger,z["origin"])
        else:escape(w,s,cid,danger,z["origin"])
        return
    threats=[x for x in s["multi_species"] if x!=e.BOSS and x in s["positions"] and w.characters[x].hp>0 and visible(w,s,cid,s["positions"][x])]
    for source in threats:
        pending=s["pending"].get(source)
        if pending and pending["due"]-t<=12 and tuple(p) in sc.pending_cells(w,s,source,pending):
            if cid in guards:brace(w,s,cid,s["positions"][source]);return
            if not protector(w,s,cid,s["positions"][source]):escape(w,s,cid,sc.pending_cells(w,s,source,pending),s["positions"][source]);return
    if cid in r["participants"] and any(grid.distance(p,s["positions"][x])<=2 for x in threats):
        source=min(threats,key=lambda x:grid.distance(p,s["positions"][x]))
        if not protector(w,s,cid,s["positions"][source]):
            danger_near=raid.disk(s,s["positions"][source],3)
            if d.get("world_raid"):
                # Flee toward visible allies or the known rally point, not a fixed axis.
                allies=[x for x in d["party"] if x not in r["participants"] and x in s["positions"] and w.characters[x].hp>0 and d["roles"].get(x) not in ("priest","bishop","archer","sniper") and visible(w,s,cid,s["positions"][x])]
                rally=s["positions"][min(allies,key=lambda x:grid.distance(p,s["positions"][x]))] if allies else r["center"]
                calls=d.setdefault("rescue_calls",{})
                if cid not in calls or calls[cid]["until"]<=t:d["events"]["rescue_calls"]+=1
                calls[cid]={"tile":p[:],"until":t+100}
                # Run along an actual legal path toward help, even if the pursuer is close.
                if grid.distance(p,rally)>3 and go(w,s,cid,rally,True):return
                escape(w,s,cid,danger_near,s["positions"][source],rally);return
            escape(w,s,cid,danger_near,s["positions"][source]);return
    if c.hp<.8*c.max_hp and d["supplies"].get(cid,0)>0:
        attempt=d["rest_until"].get(cid)
        if attempt is None:
            d["rest_until"][cid]={"due":t+30,"hp":c.hp,"p":p[:]};return
        if p!=attempt["p"] or c.hp<attempt["hp"]:d["rest_until"].pop(cid,None);return
        if t>=attempt["due"]:
            d["supplies"][cid]-=1;c.hp=min(c.max_hp,c.hp+round(c.max_hp*.35));d["rest_until"].pop(cid,None);d["events"]["medical_kits"]+=1
        return
    d["rest_until"].pop(cid,None)
    if cid in r["participants"] and not r["finished"]:
        q=r["nodes"][r["participants"].index(cid)]
        if p!=q:go(w,s,cid,q)
        return
    if role in ("priest","bishop") or (role is None and cid=="medic"):medic_ai(lab,cid);return
    if role in ("archer","sniper") or (role is None and cid=="ranger1"):
        target=min(threats,key=lambda x:grid.distance(p,s["positions"][x])) if threats else e.BOSS
        attack_target(w,s,cid,target,True);return
    if d.get("world_raid") and role in ("vanguard","lancer","scout","skirmisher","spellblade"):
        calls=[row for other,row in d.get("rescue_calls",{}).items() if row["until"]>t and grid.distance(p,row["tile"])<=50]
        if calls and not threats:
            call=min(calls,key=lambda row:grid.distance(p,row["tile"]))
            if grid.distance(p,call["tile"])>3:go(w,s,cid,call["tile"],True);return
    if cid in guards:
        if threats:
            target=min(threats,key=lambda x:grid.distance(p,s["positions"][x]))
            if grid.distance(p,s["positions"][target])<=16:attack_target(w,s,cid,target);return
        # Patrol between a nearby mage and boss, with a tangible front-facing shield.
        assigned=[x for i,x in enumerate(r["participants"]) if guards[i%len(guards)]==cid and x in s["positions"]]
        if assigned and not r["finished"]:
            target=min(assigned,key=lambda x:grid.distance(s["positions"][x],b));q=s["positions"][target];f=sc.direction_to(q,b);dest=(q[0]+f[0],q[1]+f[1])
            if grid.distance(p,dest)>0:go(w,s,cid,dest)
            elif z and z["due"]-t<=12:brace(w,s,cid,b)
            return
    if role=="spellblade" and c.mana>=12 and not sc.busy(s,cid) and not magic.init(s)["casting"].get(cid) and not magic.active_effect(s,cid,"enchant"):
        if magic.submit(w,s,cid,"enchant"):return
    if role in ("lancer","scout","skirmisher","spellblade") and threats:
        attack_target(w,s,cid,min(threats,key=lambda x:grid.distance(p,s["positions"][x])));return
    # Actual modest physical attack using the ordinary spatial engine.
    if grid.distance(p,b)<=2 and (p[0]==b[0] or p[1]==b[1]):
        if not sc.busy(s,cid):sc.aim(w,cid,sc.direction_to(p,b));sc.submit(w,cid,"hunt_strike")
    elif grid.distance(p,b)>2:go(w,s,cid,b)

def add_ai(lab,cid):
    if cid=="abyss_0_0" and sc.state(lab.w)["twenty"].get("apex",{}).get("finisher"):
        return __import__("apex_finisher").mob(lab,cid)
    w=lab.w;s=sc.state(w);d=s["twenty"];p=s["positions"][cid]
    enemies=[x for x in d["party"] if x in s["positions"] and w.characters[x].hp>0 and visible(w,s,cid,s["positions"][x])]
    if not enemies:return
    target=min(enemies,key=lambda x:grid.distance(p,s["positions"][x]));q=s["positions"][target]
    if grid.distance(p,q)<=2 and (p[0]==q[0] or p[1]==q[1]) and not sc.busy(s,cid) and s["tick"]>=d["add_ready"].get(cid,0) and w.characters[cid].stamina>=8:
        if __import__("mixed_arena").species_attack(w,s,cid,{"direction":list(sc.direction_to(p,q)),"distance":grid.distance(p,q)}):
            w.characters[cid].stamina-=8;d["add_ready"][cid]=s["tick"]+45
    elif grid.distance(p,q)>1:go(w,s,cid,q)

def step(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"];t=s["tick"]
    if d["outcome"]!="ongoing":return
    if w.characters[e.BOSS].hp<=0:d["outcome"]="win";return
    e.phase(w,s)
    living=[cid for cid in d["party"] if cid in s["positions"] and w.characters[cid].hp>0]
    if not living:d["outcome"]="retreat" if d["escaped"] else "loss";return
    if len(living)<=10:d["retreat"]=True
    if d.get("challenge"):__import__("ritual_challenge").boss(lab)
    else:boss_ai(lab)
    z=d["zones"][0] if d["zones"] else None;danger=set(map(tuple,z["cells"])) if z else set()
    if t%2==0:
        for cid in sorted(living,key=lambda x:x not in d.get("guards",GUARDS)):
            if cid!=d.get("manual_actor"):hero_ai(lab,cid,danger,z)
        for cid in list(s["positions"]):
            if cid not in d["party"] and cid!=e.BOSS and w.characters[cid].hp>0:add_ai(lab,cid)
    manual=d.get("manual_actor")
    if manual in living and lab.move_intent!=(0,0) and t<lab.move_deadline:
        sc.move(w,manual,*lab.move_intent,sprint=lab.move_sprint)
    sc.tick(w,None);resolve(lab);ritual(w,s)
    for cid in living:
        if cid in s["positions"] and w.characters[cid].hp>0 and grid.distance(s["positions"][cid],d["home"])<=2 and (d["retreat"] or w.characters[cid].hp<.14*w.characters[cid].max_hp):
            d["escaped"].append(cid);w.characters[cid].location=HOME;s["positions"].pop(cid,None)
    if w.characters[e.BOSS].hp<=0:e.phase(w,s);d["outcome"]="win"
    lab.observer_note="耐久討伐｜"+str(s["tick"]//10)+"秒｜核心 "+str(round(r["work"]*100/r.get("work_max",WORK)))+"%｜脈衝 "+str(r["pulses"])+"/3"

def view(w,s):
    d=s["twenty"];r=s["raid_ritual"]
    return {"size":list(sc.dimensions(s)),"field":d.get("field",[0,0,96,64]),"world_raid":bool(d.get("world_raid")),"roster":d.get("roster","legacy"),"roles":d.get("roles",{}),"manual_actor":d.get("manual_actor"),"shelters":d.get("shelters",[list(q) for q in SHELTERS]),"work":r["work"],"work_max":r.get("work_max",WORK),"node_work":r["node_work"],"node_max":NODE_WORK,"paused":r["paused"],"shields":d["shield"],"global_casts":d["global_casts"],"global_max":3,"events":dict(d["events"]),"pulses":r["pulses"],"seconds":s["tick"]/10,"supplies":sum(d["supplies"].values()),"party":d["party"]}
