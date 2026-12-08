"""Raid candidate in the existing authoritative spatial laboratory, not story canon."""
from collections import Counter
from math import sin,cos,pi
import spatial_combat as sc, pvp_duel as duel, mixed_arena as mixed
import arena_grid as grid, battle_terrain as bt, lab_builds, parallel_magic as magic
from game import HOME,WILD

BOSS="beast1"
HEROES=("a","b","c")
RESERVES=("beast2","beast3")
CENTER=(1250,1000)
RADIUS=15

def configure(lab,seed=42):
    mixed.configure(lab,seed)
    w=lab.w;s=sc.state(w)
    active=set(HEROES+(BOSS,))
    for cid in list(s["positions"]):
        if cid not in active:
            s["positions"].pop(cid);w.characters[cid].location=HOME
            s["teams"].pop(cid,None);s["multi_species"].pop(cid,None)
            for key in ("builds","policies","actions","rejected"):
                lab.duel[key].pop(cid,None)
    s["raid"]={"summoned":False,"cooldowns":{},"zones":[],"traps_left":4,"events":Counter()}
    s["raid_ritual"]={"center":list(CENTER),"nodes":[[CENTER[0]+round(RADIUS*sin(2*pi*i/12)),CENTER[1]-round(RADIUS*cos(2*pi*i/12))] for i in range(12)],
        "completed":{},"channels":{},"materials":{"b":8,"c":8},"finished":False,"released_cells":[],"release_until":0}
    s["duel_field"]=True;s["range_v2"]=True;s["lab_custom_stats"]=True
    s["sniper_actors"]=[];s["scout_actors"]=[];s["hostile"]={}
    for cid,role in zip(HEROES,("vanguard","arcanist","arcanist")):
        c=w.characters[cid];c.attributes.update({k:50 for k in c.attributes})
        lab_builds.apply(c,lab_builds.PRESETS[role]);lab_builds.kit(w,s,cid,duel.BUILDS[role])
        c.name=lab_builds.LABELS[role]+("・結界" if cid=="b" else "・術式" if cid=="c" else "")
        magic.init(s)["known"][cid]=list(magic.SPELLS)
        s["teams"][cid]="party";lab.duel["builds"][cid]=role
    boss=w.characters[BOSS];boss.name="裂域獸王"
    boss.attributes.update(STR=100,CON=100,END=100,AGI=90,SPD=100,DEX=85,REF=95,BAL=95,PER=100,VIS=100,HEA=95)
    boss.combat_hp_cap=500;boss.hp=boss.max_hp;boss.stamina=boss.max_stamina
    boss.skills["blade"]=80
    s["teams"][BOSS]="wild:warden";s["multi_species"][BOSS]="sentinel"
    lab.duel["builds"][BOSS]="monster"
    # A flat controlled ritual arena; obstacles elsewhere remain untouched.
    s["arena_terrain"]=[p for p in s["arena_terrain"] if grid.distance(p,CENTER)>35]
    bt.setup(s);s["terrain_features"]=[]
    bt.invalidate(s)
    openings={42:((1246,1000),(1250,985),(1250,1015),(1255,1000)),71:((1240,998),(1242,985),(1258,1015),(1256,1004)),103:((1260,1002),(1258,985),(1242,1015),(1244,996))}
    for cid,p in zip(HEROES+(BOSS,),openings.get(seed,openings[42])):
        s["positions"][cid]=list(p);s["facing"][cid]=[1,0]
    lab.actor="a";lab.combat_role="vanguard";lab.kit=duel.BUILDS["vanguard"];lab.observer="duel"
    w.sync()
    return lab

def enable_long(lab):
    w=lab.w;s=sc.state(w);s["long_magic"]=True;s["raid"]["long"]=True
    boss=w.characters[BOSS];boss.combat_hp_cap=5000;boss.hp=boss.max_hp
    # Finite materials and longer construction; retain old raid as a regression fixture.
    s["raid_ritual"]["materials"]={"b":18,"c":18}
    s["raid_ritual"]["energy"]={}
    return lab

def disk(s,center,radius):
    x,y=center;size=sc.dimensions(s)
    return {(x+i,y+j) for i in range(-radius,radius+1) for j in range(-radius,radius+1)
            if i*i+j*j<=radius*radius and sc.legal((x+i,y+j),set(),size)}

def walk(v,p,q,sprint=False):
    blocked=set(map(tuple,v["terrain"]))|{tuple(x["tile"]) for x in v["people"] if x["id"]!=v["actor"]}
    n=tuple(q) if grid.distance(p,q)==1 and grid.legal(q,blocked,tuple(v["arena_size"])) else grid.step(p,q,blocked,tuple(v["arena_size"]),limit=1024)
    return {"action":"move_intent","direction":[n[0]-p[0],n[1]-p[1]],"sprint":sprint}

def lanes(operation=(),combat=(),spells=()):
    return {"operation":list(operation),"combat":list(combat),"magic":list(spells)}

def boss_plan(v,s):
    p=tuple(next(x["tile"] for x in v["people"] if x["id"]==BOSS))
    targets=[x for x in v["people"] if x.get("hostile") and x["hp"]>0]
    if not targets:
        return lanes([walk(v,p,CENTER,True)]),"搜索"
    # Observable casting/low HP and distance, not private character statistics.
    casters={x["actor"] for x in v.get("attack_preview",[]) if x["kind"]=="magic"}
    target=min(targets,key=lambda x:grid.distance(p,x["tile"])-5*(x["id"] in casters)-3*(x["hp"]/max(1,x["max_hp"])<.35))
    q=tuple(target["tile"]);d=grid.distance(p,q);t=v["tick"];raid=s["raid"]
    free=v["stage"].startswith("可行動")
    ready=lambda name:t>=raid["cooldowns"].get(name,0)
    if free:
        if not raid["summoned"] and (v["hp"]<=80 or t>=120) and ready("summon"):
            return lanes(combat=[{"action":"raid_summon","tile":list(p)}]),"召喚兩隻獵獸"
        if v["hp"]<75 and ready("ward"):
            return lanes(combat=[{"action":"raid_ward"}]),"甲殼屏障"
        if (sum(grid.distance(p,x["tile"])<=5 for x in targets)>=2 or (d<=4 and (target["id"] in casters or v["hp"]<50))) and ready("nova"):
            return lanes(combat=[{"action":"raid_nova","tile":list(p)}]),"近身震波"
        if 9<=d<=24 and ready("pounce"):
            return lanes(combat=[{"action":"raid_pounce","tile":list(q)}]),"躍擊封鎖退路"
        if 4<=d<=12 and ready("blast"):
            return lanes(combat=[{"action":"raid_blast","tile":list(q)}]),"預判區域爆裂"
        if 3<=d<=9 and raid["traps_left"] and ready("trap"):
            return lanes(combat=[{"action":"raid_trap","tile":list(q)}]),"佈置裂域陷阱"
        if d<=3 and ready("claw"):
            return lanes(combat=[{"action":"raid_claw","tile":list(p)}]),"高速裂爪"
    if any(z["actor"]==BOSS and z["kind"]!="trap" and z["due"]>t for z in raid["zones"]):
        return lanes(),"出招承諾"
    return lanes([walk(v,p,q,True)]),"追擊／切斷距離"

def ritual_plan(lab,cid,v):
    s=sc.state(lab.w);r=s["raid_ritual"];p=tuple(s["positions"][cid])
    if r["finished"] or cid not in ("b","c"):
        return mixed.plan(lab,cid,v)
    if cid in r["channels"]:return lanes(),"維持儀式"
    if r["materials"][cid]<=0 or v["mana"]<4:return mixed.plan(lab,cid,v)
    ally=next((x for x in v["people"] if x["id"]=="a" and x["hp"]>0),None)
    if cid=="b" and ally and ally["hp"]<.65*ally["max_hp"] and grid.distance(p,ally["tile"])<=7 and v["mana"]>=8 and v["stage"].startswith("可行動") and v["tick"]>=s["raid"]["cooldowns"].get("ally_ward",0):
        return lanes(spells=[{"action":"raid_support","target":"a"}]),"協力防護"
    # Each caster owns six spatial nodes. An ally may finish abandoned nodes.
    missing=[i for i in range(12) if i not in r["completed"] and not any(ch["slot"]==i for ch in r["channels"].values())]
    preferred=[i for i in missing if (i<6)==(cid=="b")]
    if missing:
        slot=min(preferred or missing,key=lambda i:grid.distance(p,r["nodes"][i]))
        q=tuple(r["nodes"][slot])
    elif len(r["completed"])==12 and cid=="b" and r["materials"][cid]>=2:
        slot=12;q=tuple(r["center"])
    else:return mixed.plan(lab,cid,v)
    # On imminent hostile telegraph, abandon a proposed start and move to safety.
    danger={tuple(q) for row in v.get("attack_preview",[]) if row["actor"] not in HEROES for q in row["cells"]}
    if p in danger:
        opts=[(p[0]+dx,p[1]+dy) for dx,dy in grid.DIRS if (p[0]+dx,p[1]+dy) not in danger and grid.legal((p[0]+dx,p[1]+dy),set(map(tuple,v["terrain"])),tuple(v["arena_size"]))]
        if opts:return lanes([walk(v,p,min(opts,key=lambda x:grid.distance(x,q)),True)]),"迴避預告"
    if p==q:return lanes(spells=[{"action":"ritual_node","slot":slot}]),"建構第"+str(slot+1)+"節點"
    return lanes([walk(v,p,q)]),"移往儀式節點"

def support(w,s,cid,target):
    c=w.characters[cid];t=s["tick"];r=s["raid"]
    if cid not in ("b","c") or target not in HEROES or c.hp<=0 or target not in s["positions"] or w.characters[target].hp<=0:return False
    if sc.busy(s,cid) or cid in s["raid_ritual"]["channels"] or cid in magic.init(s)["casting"] or not magic.knows(s,cid,"ward"):return False
    if t<r["cooldowns"].get("ally_ward",0) or grid.distance(s["positions"][cid],s["positions"][target])>7 or not bt.actor_visible(w,s,cid,s["positions"][target]):return False
    if c.mana<8 or c.stamina<3:return False
    c.mana-=8;c.stamina-=3;s["ready"][cid]=t+8
    r["cooldowns"]["ally_ward"]=t+60
    magic.init(s)["effects"].setdefault(target,{})["ward"]=t+30
    r["events"]["ally_ward"]+=1
    return True

def channel(w,s,cid,slot):
    r=s["raid_ritual"];c=w.characters[cid];t=s["tick"]
    if cid not in ("b","c") or c.hp<=0 or r["finished"] or cid in r["channels"] or not 0<=slot<=12:return False
    if slot in r["completed"] or any(ch["slot"]==slot for ch in r["channels"].values()):return False
    final=slot==12
    if final and (cid!="b" or len(r["completed"])!=12):return False
    p=r["center"] if final else r["nodes"][slot]
    if s["positions"][cid]!=p or tuple(p) in sc.terrain(w) or sc.busy(s,cid) or cid in magic.init(s)["casting"]:return False
    if not magic.knows(s,cid,"magic_circle") or __import__("beast_magic").active(s,cid,"silence"):return False
    mana,stamina,material=(12,8,2) if final else (4,3,1)
    if s["raid"].get("long"):
        mana,stamina,material=(24,16,4) if final else (8,7,2)
    if c.mana<mana or c.stamina<stamina or r["materials"][cid]<material:return False
    c.mana-=mana;c.stamina-=stamina;r["materials"][cid]-=material
    r["channels"][cid]={"actor":cid,"start":t,"slot":slot,"tile":list(p),"due":t+((150 if final else 40) if s["raid"].get("long") else (15 if final else 6)),"hp":c.hp}
    return True

def resolve_ritual(w,s):
    r=s["raid_ritual"];t=s["tick"]
    if r.get("mode")=="chorus":
        __import__("ritual_chorus").tick(w,s);return
    for cid,ch in list(r["channels"].items()):
        c=w.characters[cid];slot=ch["slot"]
        if c.hp<=0 or c.hp<ch["hp"] or s["positions"].get(cid)!=ch["tile"] or tuple(ch["tile"]) in sc.terrain(w) or __import__("beast_magic").active(s,cid,"silence"):
            del r["channels"][cid];s["raid"]["events"]["ritual_interrupted"]+=1;continue
        if t<ch["due"]:continue
        del r["channels"][cid]
        if slot<12:
            r["completed"][slot]=t
            if s["raid"].get("long"):r["energy"][slot]=(.5+.5*c.effective("MANA_OUT")/100)*(.5+.5*c.effective("MANA_CTL")/100)
            continue
        if len(r["completed"])!=12:continue
        cells=disk(s,r["center"],RADIUS)-sc.terrain(w)
        r["finished"]=True;r["released_cells"]=[list(p) for p in sorted(cells)];r["release_until"]=t+20
        # All occupied affected tiles, including allies; the caster is the only exemption.
        for target,p in list(s["positions"].items()):
            if target!=cid and w.characters[target].hp>0 and tuple(p) in cells:
                sc.human_hit(w,s,cid,target,"normal",1,direct_damage=round(960*sum(r["energy"].values())/12) if s["raid"].get("long") else 145)
        s["raid"]["events"]["ritual_release"]+=1
        w.life_events.append({"type":"raid_ritual_release","actor":cid,"minute":w.minute,"cells":len(cells)})
    if t>=r["release_until"]:r["released_cells"]=[]

def ritual_view(s):
    r=s["raid_ritual"]
    return {"center":r["center"],"nodes":r["nodes"],"completed":sorted(r["completed"]),"finished":r["finished"],"released_cells":r["released_cells"],"channels":list(r["channels"].values()),"mode":r.get("mode","sequential"),"group":r.get("group"),"participants":r.get("participants",["b","c"]),"failed_at":r.get("failed_at",-1000),"radius":r.get("radius",15),"pulses":r.get("pulses",0),"focus":r.get("focus"),"work":r.get("work",0),"node_work":r.get("node_work",[]),"paused":r.get("paused",False),"release_until":r.get("release_until",0),"release_start":r.get("release_start",-1),"work_max":r.get("work_max",2000),"release_center":r.get("release_center")}

def spawn(w,s,lab):
    p=s["positions"][BOSS];blocked=sc.terrain(w)|{tuple(q) for q in s["positions"].values()}
    for i,cid in enumerate(RESERVES):
        c=w.characters[cid];c.location=WILD
        if s["raid"].get("long"):c.combat_hp_cap=1000
        c.hp=c.max_hp;c.stamina=c.max_stamina
        c.name="裂域獵獸 "+str(i+1)
        if s.get("beast_magic_enabled"):__import__("beast_magic").equip(w,s,cid)
        q=grid.near((p[0]+2,p[1]+(-2 if i==0 else 2)),blocked,sc.dimensions(s));blocked.add(tuple(q))
        s["positions"][cid]=list(q);s["facing"][cid]=[1,0];s["teams"][cid]=s["teams"][BOSS];s["multi_species"][cid]="stalker"
        lab.duel["builds"][cid]="monster";lab.duel["policies"][cid]="species_adapter"
        lab.duel["actions"][cid]=Counter();lab.duel["rejected"][cid]=Counter()
    w.sync()

def boss_action(lab,a):
    w=lab.w;s=sc.state(w);r=s["raid"];t=s["tick"];kind=a["action"][5:];c=w.characters[BOSS]
    if c.hp<=0 or sc.busy(s,BOSS) or t<r["cooldowns"].get(kind,0):return False
    if kind=="summon":
        if r["summoned"] or c.stamina<15:return False
        c.stamina-=15;r["summoned"]=True;spawn(w,s,lab);s["ready"][BOSS]=t+10
    elif kind=="ward":
        if c.stamina<10:return False
        c.stamina-=10;magic.init(s)["effects"].setdefault(BOSS,{})["ward"]=t+35
        r["cooldowns"][kind]=t+100;s["ready"][BOSS]=t+6
    else:
        spec={"claw":(3,3,10,24,5),"nova":(5,6,24,42,12),"blast":(3,8,35,34,10),"trap":(2,10,55,22,8),"pounce":(3,5,35,38,12)}.get(kind)
        if not spec:return False
        radius,windup,cooldown,damage,cost=spec
        if c.stamina<cost or (kind=="trap" and r["traps_left"]<=0):return False
        p=tuple(a["tile"]);origin=s["positions"][BOSS]
        if grid.distance(origin,p)>(24 if kind=="pounce" else 12) or not bt.actor_visible(w,s,BOSS,p):return False
        c.stamina-=cost;r["cooldowns"][kind]=t+cooldown
        if kind=="trap":r["traps_left"]-=1
        cells=disk(s,p,radius)-sc.terrain(w)
        r["zones"].append({"kind":kind,"actor":BOSS,"cells":[list(q) for q in sorted(cells)],"due":t+windup,"until":t+windup+(60 if kind=="trap" else 1),"damage":damage,"center":list(p)})
        s["ready"][BOSS]=t+windup+3
    r["events"][kind]+=1
    return True

def previews(s):
    return [{"actor":z["actor"],"kind":"magic","due":z["due"],"cells":z["cells"]} for z in s["raid"]["zones"]]

def resolve_zones(w,s):
    t=s["tick"];r=s["raid"];keep=[]
    for z in r["zones"]:
        if w.characters[z["actor"]].hp<=0 or t>=z["until"]:continue
        if t<z["due"]:keep.append(z);continue
        cells=set(map(tuple,z["cells"]));hit=False
        if z["kind"]=="pounce":
            blocked=sc.terrain(w)|{tuple(p) for cid,p in s["positions"].items() if cid!=z["actor"]}
            dest=grid.near(z["center"],blocked,sc.dimensions(s))
            if grid.distance(dest,z["center"])<=2:s["positions"][z["actor"]]=list(dest)
            else:continue
        for target,p in list(s["positions"].items()):
            if target==z["actor"] or w.characters[target].hp<=0 or tuple(p) not in cells or s["dodge"].get(target,0)>t:continue
            sc.human_hit(w,s,z["actor"],target,"normal",1,direct_damage=z["damage"])
            if z["kind"]=="trap":s["move_ready"][target]=max(s["move_ready"].get(target,0),t+12)
            hit=True
        if z["kind"]=="trap" and not hit:keep.append(z)
        if hit:r["events"][z["kind"]+"_hit"]+=1
    r["zones"]=keep

def step(lab):
    w=lab.w;s=sc.state(w);t=s["tick"]
    ritual=s["raid_ritual"];party=set(HEROES)|set(ritual.get("participants",[]))
    if w.characters[BOSS].hp<=0 or not any(w.characters[x].hp>0 and x in s["positions"] for x in party):return
    living=[cid for cid in s["positions"] if w.characters[cid].hp>0]
    plans={}
    for cid in living:
        v=duel.view(lab,cid);v["hp"]=100*v["hp"]/v.get("max_hp",100)
        plans[cid],lab.duel["notes"][cid]=((__import__("beast_magic").plan(w,s,cid,v) or boss_plan(v,s)) if cid==BOSS else __import__("ritual_chorus").plan(lab,cid,v) if cid in ritual.get("participants",[]) else ritual_plan(lab,cid,v) if cid in ("b","c") else mixed.plan(lab,cid,v))
    for cid in sorted(living,reverse=bool(t%2)):
        for lane in ("operation","magic","combat"):
            for a in plans[cid][lane]:
                action=a["action"]
                ok=(__import__("beast_magic").start(w,s,cid,a["skill"],a["tile"]) if action=="beast_magic" else boss_action(lab,a) if cid==BOSS and action.startswith("raid_") else support(w,s,cid,a["target"]) if action=="raid_support" else channel(w,s,cid,a["slot"]) if action=="ritual_node" else mixed.species_attack(w,s,cid,a) if action=="species_attack" else duel.dispatch(lab,cid,a))
                (lab.duel["actions"] if ok else lab.duel["rejected"])[cid][action]+=1
    if ritual.get("mode")=="chorus":__import__("ritual_chorus").start_group(w,s)
    sc.tick(w,None);__import__("duel_field").tick(w,s);__import__("special_commitment").tick(w,s)
    resolve_zones(w,s);resolve_ritual(w,s)
    lab.observer_note="裂域獸王｜儀式 "+str(len(s["raid_ritual"]["completed"]))+"/12｜"+str(w.characters[BOSS].hp)+"/"+str(w.characters[BOSS].max_hp)
    lab.observer_actions=sum(sum(x.values()) for x in lab.duel["actions"].values())
