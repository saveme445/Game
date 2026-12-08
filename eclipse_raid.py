"""20-person expedition against the Eclipse Wyrm. Dedicated laboratory encounter.
No global HP scaling, immunity, hidden damage or forced defeat. Geometry is authoritative."""
from collections import Counter
from copy import deepcopy
import raid_arena as raid, ritual_chorus as chorus, spatial_combat as sc
import arena_grid as grid, pvp_duel as duel, mixed_arena as mixed, beast_magic as bm
import parallel_magic as magic, lab_builds, battle_terrain as bt
from game import WILD, HOME
BOSS=raid.BOSS
EXTRA=("guard2","guard3","blade1","blade2","ranger1","ranger2","medic")
ROLES=("vanguard","vanguard","spellblade","spellblade","archer","scout","arcanist")
LABELS=("重盾衛士 II","重盾衛士 III","魔劍士 I","魔劍士 II","遠射弓手","斥侯","戰地醫術士")
PHASES=("沉眠外殼","破陣獵殺","深淵共鳴","末日狂潮")
# radius, range, windup, cooldown, raw damage, mana, stamina
SPECS={"crush":(3,5,5,12,90,0,7),"rupture":(4,26,14,40,125,12,8),
       "ring":(12,0,18,60,145,18,12),"lance":(0,32,12,35,150,14,8),
       "collapse":(5,35,22,85,190,25,14),"storm":(7,35,24,65,210,26,15),
       "summon":(0,0,15,120,0,20,10)}
NAMES={"crush":"碎骨重爪","rupture":"地脈裂爆","ring":"逆相震環","lance":"蝕界光束","collapse":"斷陣坍縮","storm":"末日魔潮","summon":"深淵孵化"}

def configure(lab,seed=42):
    chorus.configure(lab);w=lab.w;s=sc.state(w);r=s["raid_ritual"]
    ids=["a"]+r["participants"]+list(EXTRA)
    s["twenty"]={"party":ids,"phase":1,"zones":[],"ready":{},"events":Counter(),"summons":0,"exposure_until":0,"retreat":False,"escaped":[],"home":[1205,1000],"heals":[],"last_release":0,"outcome":"ongoing"}
    d=s["twenty"];b=w.characters[BOSS]
    b.name="蝕界古龍・厄洛薩";b.combat_hp_cap=20000;b.hp=b.max_hp
    b.attributes.update(STR=100,CON=100,END=100,AGI=85,SPD=85,DEX=90,REF=100,BAL=100,PER=100,VIS=100,HEA=100,MANA_CAP=100,MANA_OUT=100,MANA_CTL=100,MANA_REC=100)
    b.mana=100;b.stamina=b.max_stamina
    # Separate roles; exactly twenty humans, not twenty including the boss.
    for i,(cid,role,label) in enumerate(zip(EXTRA,ROLES,LABELS)):
        c=deepcopy(w.characters["a"]);c.id=cid;c.name=label;c.location=WILD
        c.attributes={k:50 for k in c.attributes};c.conditioning={k:1.0 for k in c.attributes};c.skills={"blade":50,"archery":50}
        lab_builds.apply(c,lab_builds.PRESETS[role]);w.characters[cid]=c
        w.daily[cid]=__import__("daily_life").new_state();w.minds[cid]=deepcopy(w.minds["a"])
        lab_builds.kit(w,s,cid,duel.BUILDS[role]);magic.init(s)["known"][cid]=[] if role=="archer" else list(magic.SPELLS)
        if role=="scout":s["scout_actors"].append(cid);c.skills.update(tracking=75,stealth=60)
        s["teams"][cid]="party";lab.duel["builds"][cid]=role;lab.duel["policies"][cid]="utility"
        lab.duel["actions"][cid]=Counter();lab.duel["rejected"][cid]=Counter()
        p=(1243+i%3*3,994+(i//3)*5)
        s["positions"][cid]=list(grid.near(p,sc.terrain(w)|{tuple(q) for q in s["positions"].values()},sc.dimensions(s)))
        s["facing"][cid]=[1,0];s["trap_charges"][cid]=2
        __import__("ranged_support").init(s,cid)
    for cid in r["participants"]:r["materials"][cid]=8
    # Clear extended encounter geometry but retain the surrounding world.
    s["arena_terrain"]=[p for p in s["arena_terrain"] if grid.distance(p,raid.CENTER)>55]
    s["terrain_features"]=[];bt.invalidate(s)
    if seed!=42:
        for cid in ids:
            p=s["positions"][cid];q=(p[0]+(3 if seed==71 else -3),p[1]+(2 if seed==71 else -2))
            s["positions"][cid]=list(grid.near(q,sc.terrain(w)|{tuple(x) for k,x in s["positions"].items() if k!=cid},sc.dimensions(s)))
    w.sync();sc.ensure(w);lab.actor="a";lab.pov=False
    return lab

def phase(w,s):
    d=s["twenty"];ratio=w.characters[BOSS].hp/w.characters[BOSS].max_hp
    p=1+sum(ratio<=x for x in (.75,.45,.20))
    if p>d["phase"]:
        for n in range(d["phase"]+1,p+1):d["events"]["phase_"+str(n)]+=1
        d["phase"]=p
    return p

def geometry(s,kind,origin,target):
    radius,reach,*_=SPECS[kind];blocked=set(map(tuple,s.get("arena_terrain",[])))
    if kind=="summon":return set()
    if kind=="ring":
        # Hollow center, genuine safe pocket inside the shockwave.
        return {p for p in raid.disk(s,origin,12) if (p[0]-origin[0])**2+(p[1]-origin[1])**2>=25}-blocked
    if kind=="lance":
        path=list(bt.line(origin,target));cells=set()
        for p in path:
            if p in blocked:break
            cells|=raid.disk(s,p,1)
        return cells-{tuple(origin)}-blocked
    return raid.disk(s,target,radius)-blocked

def start(w,s,kind,target):
    d=s["twenty"];c=w.characters[BOSS];t=s["tick"];origin=s["positions"][BOSS]
    if kind not in SPECS or c.hp<=0 or sc.busy(s,BOSS) or d["zones"] or t<d["ready"].get(kind,0):return False
    radius,reach,windup,cd,raw,mana,stamina=SPECS[kind]
    if c.mana<mana or c.stamina<stamina or grid.distance(origin,target)>reach or not bt.actor_visible(w,s,BOSS,target):return False
    if kind=="summon" and d["summons"]>=3:return False
    if kind=="collapse" and d["phase"]<2 and not s["raid_ritual"]["group"]:return False
    if kind=="storm" and d["phase"]<3:return False
    if d.get("prepared"):raw*=max(.5,(c.effective("STR") if kind=="crush" else c.effective("MANA_OUT"))/100)
    c.mana-=mana;c.stamina-=stamina
    # Phase 4 shortens warning but preserves a minimum 0.5 s counterplay.
    duration=max(5,round(windup*(.75 if d["phase"]==4 else 1)))
    d["zones"].append({"actor":BOSS,"kind":kind,"label":NAMES[kind],"origin":origin[:],"center":list(target),"start":t,"due":t+duration,"cells":[list(p) for p in sorted(geometry(s,kind,origin,target))],"damage":round(raw*(1+.12*(d["phase"]-1))),"hp":c.hp})
    d["ready"][kind]=t+cd;s["ready"][BOSS]=t+duration+3
    d["events"][kind+"_start"]+=1
    return True

def spawn(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];p=s["positions"][BOSS]
    wave=d["summons"];d["summons"]+=1
    for i,kind in enumerate(("spell_hunter","stalker","sentinel")):
        cid="abyss_"+str(wave)+"_"+str(i);c=deepcopy(w.characters["beast2"]);c.id=cid;c.name="深淵眷獸・"+__import__("arena_monsters").PROFILES[kind]["name"];c.location=WILD
        c.combat_hp_cap=1200 if kind!="sentinel" else 2000;c.hp=c.max_hp
        c.attributes.update(STR=80,CON=65,END=80,AGI=75,SPD=80,VIS=85,PER=90);c.stamina=c.max_stamina
        w.characters[cid]=c;w.daily[cid]=__import__("daily_life").new_state();w.minds[cid]=deepcopy(w.minds["beast2"])
        s["positions"][cid]=list(grid.near((p[0]+i-1,p[1]+3),sc.terrain(w)|{tuple(q) for q in s["positions"].values()},sc.dimensions(s)))
        s["teams"][cid]=s["teams"][BOSS];s["multi_species"][cid]=kind;s["facing"][cid]=[-1,0];s["trap_charges"][cid]=2
        bm.equip(w,s,cid);magic.init(s)["known"][cid]=[]
        if d.get("prepared"):
            import species_stats as species
            species.apply(c,kind,{k:round(v*.85) for k,v in species.PROFILES[kind].items()});c.hp=c.max_hp
        lab.duel["builds"][cid]="monster";lab.duel["policies"][cid]="species_adapter";lab.duel["actions"][cid]=Counter();lab.duel["rejected"][cid]=Counter()
    w.sync()

def resolve(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];t=s["tick"];keep=[]
    for z in d["zones"]:
        b=w.characters[BOSS]
        if b.hp<=0:continue
        # Massive body resists small hits; cumulative 2% max HP during one cast breaks concentration.
        if z["hp"]-b.hp>=.02*b.max_hp:
            d["events"]["cast_interrupted"]+=1;continue
        if t<z["due"]:keep.append(z);continue
        if z["kind"]=="summon":spawn(lab)
        else:
            cells=set(map(tuple,z["cells"]))
            for cid,p in list(s["positions"].items()):
                if cid==BOSS or w.characters[cid].hp<=0 or tuple(p) not in cells or s["dodge"].get(cid,0)>t:continue
                before=w.characters[cid].hp
                sc.human_hit(w,s,BOSS,cid,"normal",1,direct_damage=z["damage"])
                if w.characters[cid].hp>0 and (not d.get("prepared") or w.characters[cid].hp<before):
                    if z["kind"] in ("rupture","ring"):bm.apply_status(s,cid,"slow",BOSS)
                    if z["kind"] in ("collapse","storm"):bm.apply_status(s,cid,"silence",BOSS)
                    if z["kind"]=="lance":bm.apply_status(s,cid,"venom",BOSS)
                d["events"][z["kind"]+"_hit"]+=1
        d["events"][z["kind"]+"_release"]+=1
        sc.presentation.emit(s,"monster_magic",BOSS,origin=z["origin"],cells=z["cells"],name=z["label"],spell=z["kind"])
    d["zones"]=keep
    # Ritual opens a real vulnerability window, no scripted HP threshold or invincibility.
    releases=s["raid"]["events"]["ritual_release"]
    if releases>d["last_release"]:
        d["last_release"]=releases;d["exposure_until"]=t+120;d["events"]["exposed"]+=1
    for heal in list(d["heals"]):
        cid=heal["actor"];target=heal["target"];c=w.characters[cid];q=w.characters[target]
        if c.hp<heal["hp"] or c.hp<=0 or q.hp<=0 or s["positions"].get(cid)!=heal["origin"] or bm.active(s,cid,"silence"):
            d["heals"].remove(heal);continue
        if t>=heal["due"]:
            d["heals"].remove(heal)
            if target in s["positions"] and grid.distance(s["positions"][cid],s["positions"][target])<=7 and bt.actor_visible(w,s,cid,s["positions"][target]):
                amount=min(q.max_hp-q.hp,round(30+40*c.effective("MANA_OUT")/100));q.hp+=amount;d["events"]["healed"]+=amount
                sc.flash(s,target,"+"+str(amount)+" 治療")

def boss_plan(lab,v):
    w=lab.w;s=sc.state(w);d=s["twenty"];p=s["positions"][BOSS];t=s["tick"]
    if d["zones"]:return raid.lanes(),"古龍維持術式"
    if bm.init(s)["casts"].get(BOSS):return raid.lanes(),"維持魔法"
    enemies=[x for x in v["people"] if x.get("hostile") and x["hp"]>0]
    if not enemies:return raid.lanes([raid.walk(v,p,raid.CENTER)]),"返回領地"
    caster_ids={x["actor"] for x in v.get("attack_preview",[]) if x["kind"]=="magic"}|{x["actor"] for x in v.get("raid_ritual",{}).get("channels",[])}
    near=min(enemies,key=lambda x:grid.distance(p,x["tile"]))
    target=min(enemies,key=lambda x:grid.distance(p,x["tile"])-8*(x["id"] in caster_ids))
    c=w.characters[BOSS]
    if v["stage"].startswith("可行動"):
        can=lambda k,q: t>=d["ready"].get(k,0) and grid.distance(p,q)<=SPECS[k][1] and c.mana>=SPECS[k][5] and c.stamina>=SPECS[k][6]
        options=[]
        if d["summons"]<3 and (t>=65+150*d["summons"] or d["phase"]>d["summons"]+1):options.append(("summon",p))
        if d["phase"]>=2 or s["raid_ritual"]["group"]:
            candidates=[e for e in enemies if e["id"] in caster_ids and grid.distance(p,e["tile"])<=35]
            if candidates:options.append(("collapse",min(candidates,key=lambda e:grid.distance(p,e["tile"]))["tile"]))
        if d["phase"]>=3:options.append(("storm",target["tile"]))
        if sum(5<=grid.distance(p,e["tile"])<=12 for e in enemies)>=3:options.append(("ring",p))
        if grid.distance(p,near["tile"])<=5:options.append(("crush",near["tile"]))
        options.extend([("rupture",target["tile"]),("lance",target["tile"])])
        for k,q in options:
            if can(k,q):return raid.lanes(spells=[{"action":"eclipse_cast","skill":k,"tile":q}]),NAMES[k]
    return raid.lanes([raid.walk(v,p,target["tile"],True)]),"古龍追獵"

def hero_plan(lab,cid,v):
    w=lab.w;s=sc.state(w);d=s["twenty"];p=s["positions"][cid];r=s["raid_ritual"]
    if cid in d["escaped"]:return raid.lanes(),"脫離討伐"
    if d["retreat"] or v["hp"]<.18*v["max_hp"]:
        if cid in magic.init(s)["casting"]:magic.interrupted(s,cid)
        return raid.lanes([raid.walk(v,p,d["home"],True)]),"撤離保命"
    if d.get("prepared"):
        planned=__import__("breakthrough_raid").plan(lab,cid,v)
        if planned:return planned
    if cid in r["participants"] and r["group"]:return raid.lanes(),"維持同步術式"
    danger={tuple(q) for row in v.get("attack_preview",[]) if row["actor"] not in d["party"] for q in row["cells"]}
    if tuple(p) in danger:
        blocked=sc.terrain(w)|{tuple(x["tile"]) for x in v["people"] if x["id"]!=cid}
        opts=[(p[0]+dx,p[1]+dy) for dx,dy in grid.DIRS if grid.legal((p[0]+dx,p[1]+dy),blocked,sc.dimensions(s))]
        if opts:
            q=max(opts,key=lambda x:(x not in danger,min((grid.distance(x,y) for y in danger),default=0),-grid.distance(x,d["home"])))
            return raid.lanes([raid.walk(v,p,q,True)]),"離開魔法預告"
    if any(x["actor"]==cid for x in d["heals"]):return raid.lanes(),"維持治療術式"
    if cid not in r["participants"] and r["group"] and r["group"]["due"]-v["tick"]<=45 and grid.distance(p,r["center"])<19:
        q=max((tuple(p[i]+delta[i] for i in range(2)) for delta in grid.DIRS),key=lambda q:grid.distance(q,r["center"]))
        return raid.lanes([raid.walk(v,p,q,True)]),"撤出己方儀式爆發區"
    if cid=="medic" and not any(x["actor"]==cid for x in d["heals"]):
        injured=[x for x in v["people"] if x["id"] in d["party"] and x["hp"]>0 and x["hp"]<.65*x["max_hp"] and grid.distance(p,x["tile"])<=7]
        if injured and v["mana"]>=15 and v["stage"].startswith("可行動"):
            target=min(injured,key=lambda x:x["hp"]/x["max_hp"])
            return raid.lanes(spells=[{"action":"raid_heal","target":target["id"]}]),"戰地治療"
    if cid in r["participants"] and not r["finished"]:
        if all(w.characters[x].hp>0 for x in r["participants"]) and r["materials"][cid]>=2:
            return chorus.plan(lab,cid,v)
    v["hp"]=100*v["hp"]/v["max_hp"]
    return mixed.plan(lab,cid,v)

def heal(w,s,cid,target):
    d=s["twenty"];c=w.characters[cid];t=s["tick"]
    if cid!="medic" or target not in d["party"] or target not in s["positions"] or sc.busy(s,cid) or cid in magic.init(s)["casting"] or bm.active(s,cid,"silence") or c.mana<15 or c.stamina<5 or any(x["actor"]==cid for x in d["heals"]):return False
    if grid.distance(s["positions"][cid],s["positions"][target])>7 or not bt.actor_visible(w,s,cid,s["positions"][target]):return False
    c.mana-=15;c.stamina-=5;s["ready"][cid]=t+23
    d["heals"].append({"actor":cid,"target":target,"origin":s["positions"][cid][:],"hp":c.hp,"due":t+20})
    return True

def step(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"];t=s["tick"]
    if d["outcome"]!="ongoing":return
    phase(w,s)
    living=[cid for cid in d["party"] if w.characters[cid].hp>0 and cid not in d["escaped"] and cid in s["positions"]]
    if w.characters[BOSS].hp<=0:d["outcome"]="win";return
    if not living:d["outcome"]="retreat" if d["escaped"] else "loss";return
    if len(living)<=10 or (sum(w.characters[c].hp for c in living)<.35*sum(w.characters[c].max_hp for c in d["party"])):d["retreat"]=True
    plans={}
    for cid in list(s["positions"]):
        if w.characters[cid].hp<=0 or cid in d["escaped"]:continue
        v=duel.view(lab,cid)
        plans[cid],lab.duel["notes"][cid]=(boss_plan(lab,v) if cid==BOSS else hero_plan(lab,cid,v) if cid in d["party"] else mixed.plan(lab,cid,v))
    for cid in sorted(plans,reverse=bool(t%2)):
        for lane in ("operation","magic","combat"):
            for a in plans[cid][lane]:
                k=a["action"]
                ok=(start(w,s,a["skill"],a["tile"]) if k=="eclipse_cast" else heal(w,s,cid,a["target"]) if k=="raid_heal" else bm.start(w,s,cid,a["skill"],a["tile"]) if k=="beast_magic" else mixed.species_attack(w,s,cid,a) if k=="species_attack" else duel.dispatch(lab,cid,a))
                (lab.duel["actions"] if ok else lab.duel["rejected"])[cid][k]+=1
    if not d["retreat"]:
        if d.get("prepared"):__import__("breakthrough_raid").start_group(w,s)
        else:chorus.start_group(w,s)
    sc.tick(w,None);__import__("duel_field").tick(w,s);__import__("special_commitment").tick(w,s)
    resolve(lab)
    if d.get("prepared"):__import__("breakthrough_raid").tick(w,s)
    else:raid.resolve_ritual(w,s)
    # Reuse the circle only after an actual release and finite cooling period.
    if not d.get("prepared") and r["finished"] and s["tick"]>=r["release_until"]+100 and all(r["materials"][cid]>=2 for cid in r["participants"]):
        r.update(finished=False,completed={},energy={},group=None,channels={},released_cells=[])
    for cid in living:
        if w.characters[cid].hp>0 and cid in s["positions"] and grid.distance(s["positions"][cid],d["home"])<=2:
            if d["retreat"] or w.characters[cid].hp<.18*w.characters[cid].max_hp:
                d["escaped"].append(cid);w.characters[cid].location=HOME;s["positions"].pop(cid,None)
    lab.observer_note="蝕界古龍｜"+PHASES[d["phase"]-1]+"｜討伐隊 "+str(len(living))+"/20｜HP "+str(w.characters[BOSS].hp)
    lab.observer_actions=sum(sum(x.values()) for x in lab.duel["actions"].values())

def previews(s):
    return [{"actor":BOSS,"kind":"magic","due":z["due"],"cells":z["cells"],"skill":z["kind"]} for z in s["twenty"]["zones"]]

def damage_factor(s,victim):
    if not s.get("twenty") or victim!=BOSS:return 1
    d=s["twenty"]
    return 1.55 if d["exposure_until"]>s["tick"] else .55 if d["phase"]==1 else .8 if d["phase"]==2 else 1

def view(w,s):
    d=s["twenty"];b=w.characters[BOSS]
    return {"name":b.name,"phase":d["phase"],"phase_name":PHASES[d["phase"]-1],"boss_hp":b.hp,"boss_max":b.max_hp,"alive":sum(w.characters[x].hp>0 for x in d["party"]),"escaped":len(d["escaped"]),"total":20,"summons":d["summons"],"exposed":d["exposure_until"]>s["tick"],"retreat":d["retreat"],"outcome":d["outcome"],"cast":d["zones"][0] if d["zones"] else None,"prepared":bool(d.get("prepared")),"wards":d.get("wards",{}),"pulse_damage":d.get("pulse_damage",[]),"charge_spent":d.get("charge_spent",0)}
