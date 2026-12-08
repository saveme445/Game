"""Open-wilderness laboratory: continuous travel, territorial animals and retreat.
Bounded sparse map, not the persistent story world. No victory/reset at disengagement."""
from collections import Counter
from random import Random
import spatial_combat as sc, pvp_duel as duel, mixed_arena as mixed, arena_monsters as monsters
import arena_grid as grid, battle_terrain as bt, lab_builds, parallel_magic as magic, duel_field
from game import HOME
BASE_HP=100
def creature_hp(species):
    return max(1000,round(monsters.PROFILES[species]["hp"]/75*1000))

def configure(lab,seed=42,auto=False,role="spellblade",attrs=None):
    mixed.configure(lab,seed)
    w=lab.w;s=sc.state(w);rng=Random(seed)
    s["survival"]={"auto":auto,"home":[1120,1000],"territory":{},"memory":{},"retreat":False,"safe_ticks":0,"escaped":False,"encounters":0,"in_danger":False,"travel":0,"last":None,"rations":3,"rest":None,"rests":0}
    s["beast_magic_enabled"]=True;s["long_magic"]=True;s["range_v2"]=True;s["duel_field"]=True;s["lab_custom_stats"]=True
    active={"a","beast1","beast2","beast3","beast4","beast5","beast6"}
    for cid in list(s["positions"]):
        if cid not in active:
            w.characters[cid].location=HOME;s["positions"].pop(cid);s["teams"].pop(cid,None);s["multi_species"].pop(cid,None)
            for k in ("builds","policies","actions","rejected"):lab.duel[k].pop(cid,None)
    role=role if role in lab_builds.PRESETS else "spellblade"
    c=w.characters["a"];c.attributes.update({k:50 for k in c.attributes})
    lab_builds.apply(c,lab_builds.PRESETS[role])
    if attrs:lab_builds.apply(c,attrs)
    lab_builds.kit(w,s,"a",duel.BUILDS[role])
    magic.init(s)["known"]["a"]=[] if role in ("archer","sniper") else list(magic.SPELLS)
    s["sniper_actors"]=["a"] if role=="sniper" else [];s["scout_actors"]=["a"] if role=="scout" else []
    if role=="scout":c.skills.update(tracking=75,stealth=60)
    if role=="sniper":c.skills["elevation_sense"]=60
    s["positions"]["a"]=[1160,1000];s["teams"]["a"]="traveller"
    lab.duel["builds"]["a"]=role;lab.combat_role=role;lab.kit=duel.BUILDS[role]
    # Each animal has a territory and a finite pursuit/search horizon.
    species=("ridgeback","ridgeback","stalker","seer","spell_hunter","sentinel")
    for i,(cid,kind) in enumerate(zip(sorted(active-{"a"}),species)):
        center=(1178+i//2*85,1000+(i%2)*12-i//2*15)
        pos=grid.near((center[0]+rng.randint(-2,2),center[1]+rng.randint(-2,2)),sc.terrain(w)|{tuple(q) for q in s["positions"].values()},grid.HUGE)
        c=w.characters[cid];c.combat_hp_cap=creature_hp(kind);c.hp=c.max_hp
        c.name=monsters.PROFILES[kind]["name"];s["positions"][cid]=list(pos);s["multi_species"][cid]=kind
        s["teams"][cid]="wild:pack:"+kind if kind=="ridgeback" else "wild:"+cid
        c.attributes.update(STR=70,CON=65,END=75,AGI=75,SPD=80,VIS=65,PER=75)
        if kind=="seer":c.attributes.update(VIS=100,PER=100,HEA=100,MANA_SEN=100)
        c.stamina=c.max_stamina
        __import__("beast_magic").equip(w,s,cid)
        s["survival"]["territory"][cid]={"home":list(pos),"radius":24 if kind=="sentinel" else 36,"sense":22 if kind!="seer" else 40}
    lab.actor="a";lab.observer="duel" if auto else "off";lab.scenario="open_survival";lab.pov=True
    w.sync();sc.ensure(w)
    return lab

def move(v,p,q,sprint=False):
    blocked=set(map(tuple,v["terrain"]))|{tuple(r["tile"]) for r in v["people"] if r["id"]!=v["actor"]}
    n=tuple(q) if grid.distance(p,q)==1 and grid.legal(q,blocked,tuple(v["arena_size"])) else grid.step(p,q,blocked,tuple(v["arena_size"]),limit=512)
    return {"operation":[{"action":"move_intent","direction":[n[0]-p[0],n[1]-p[1]],"sprint":sprint}],"magic":[],"combat":[]}
def visible_threats(v,radius=40):
    p=next(r["tile"] for r in v["people"] if r["id"]==v["actor"])
    return [r for r in v["people"] if r.get("hostile") and r["hp"]>0 and grid.distance(p,r["tile"])<=radius]
def animal(lab,cid,v):
    s=sc.state(lab.w);state=s["survival"];territory=state["territory"][cid];p=tuple(s["positions"][cid]);home=territory["home"];t=s["tick"]
    targets=[r for r in visible_threats(v,territory["sense"]) if grid.distance(r["tile"],home)<=territory["radius"]]
    if grid.distance(p,home)>territory["radius"]:
        state["memory"].pop(cid,None)
        return move(v,p,home),"返回領地"
    if targets:
        target=min(targets,key=lambda r:grid.distance(p,r["tile"]))
        state["memory"][cid]={"tile":target["tile"][:],"until":t+35}
        # Restrict the inherited planner to eligible observed targets.
        v["people"]=[r for r in v["people"] if not r.get("hostile") or r in targets]
        return mixed.plan(lab,cid,v)
    memory=state["memory"].get(cid,{})
    if memory.get("until",0)>t and grid.distance(p,memory["tile"])>1:
        return move(v,p,memory["tile"]),"搜尋最後目擊位置"
    state["memory"].pop(cid,None)
    waypoints=[home,[home[0]+4,home[1]],[home[0],home[1]+4],[home[0]-4,home[1]]]
    return move(v,p,waypoints[(t//80)%4]),"巡邏領地"

def hero(lab,v):
    s=sc.state(lab.w);r=s["survival"];p=s["positions"]["a"];threats=visible_threats(v,40)
    # Threat estimate uses visible injury/size proxy (observed HP), never hidden attributes.
    danger=any(x["hp"]>2*v["max_hp"] for x in threats) or (bool(threats) and v["hp"]<.55*v["max_hp"])
    if danger:r["retreat"]=True
    if r["retreat"]:
        if threats and v["cast"]:magic.interrupted(s,"a")
        if grid.distance(p,r["home"])<=1 and not threats:return {"operation":[],"magic":[],"combat":[]},"在營地休整"
        return move(v,p,r["home"],True),"撤離・保存生命"
    if threats:
        v["hp"]=100*v["hp"]/v["max_hp"]
        return mixed.plan(lab,"a",v)
    return move(v,p,[1190,1000]),"探索"

def rest(lab):
    w=lab.w;s=sc.state(w);r=s["survival"];c=w.characters["a"];p=s["positions"].get("a")
    if not p or c.hp<=0 or r["in_danger"] or grid.distance(p,r["home"])>2 or r["rations"]<=0 or r["rest"] or "a" in magic.init(s)["casting"] or sc.busy(s,"a"):return False
    r["rations"]-=1;r["rest"]={"due":s["tick"]+100,"hp":c.hp,"tile":p[:]}
    return True

def update_rest(lab):
    w=lab.w;s=sc.state(w);r=s["survival"];c=w.characters["a"];p=s["positions"]["a"];t=s["tick"]
    if t%200==0:c.hunger=min(100,c.hunger+1)
    if c.hunger>=100 and t%100==0:c.hp=max(0,c.hp-1)
    attempt=r["rest"]
    if attempt:
        if r["in_danger"] or c.hp<attempt["hp"] or p!=attempt["tile"] or "a" in magic.init(s)["casting"] or sc.busy(s,"a"):
            r["rest"]=None
        elif t>=attempt["due"]:
            c.hp=min(c.max_hp,c.hp+round(c.max_hp*.1));c.stamina=min(c.max_stamina,c.stamina+35)
            c.mana=min(c.attributes["MANA_CAP"],c.mana+12);c.hunger=max(0,c.hunger-20)
            r["rest"]=None;r["rests"]+=1
    elif r["auto"] and r["escaped"] and r["retreat"] and (c.hp<.9*c.max_hp or c.stamina<.6*c.max_stamina or c.hunger>=20):
        rest(lab)

def step(lab):
    w=lab.w;s=sc.state(w);r=s["survival"];t=s["tick"];plans={}
    if w.characters["a"].hp<=0:return
    for cid in list(s["positions"]):
        if w.characters[cid].hp<=0 or (cid=="a" and not r["auto"]):continue
        v=duel.view(lab,cid)
        plans[cid],lab.duel["notes"][cid]=hero(lab,v) if cid=="a" else animal(lab,cid,v)
    for cid in sorted(plans,reverse=bool(t%2)):
        for lane in ("operation","magic","combat"):
            for a in plans[cid][lane]:
                ok=__import__("beast_magic").start(w,s,cid,a["skill"],a["tile"]) if a["action"]=="beast_magic" else mixed.species_attack(w,s,cid,a) if a["action"]=="species_attack" else duel.dispatch(lab,cid,a)
                (lab.duel["actions"] if ok else lab.duel["rejected"])[cid][a["action"]]+=1
    if not r["auto"] and lab.move_intent!=(0,0) and t<lab.move_deadline:
        sc.move(w,"a",*lab.move_intent,sprint=lab.move_sprint)
    sc.tick(w,"a");duel_field.tick(w,s);__import__("special_commitment").tick(w,s)
    if "a" not in s["positions"] or w.characters["a"].hp<=0:return
    p=s["positions"]["a"];near=any(grid.distance(p,q)<=25 and cid in s["multi_species"] and w.characters[cid].hp>0 and bt.actor_visible(w,s,"a",q) for cid,q in s["positions"].items())
    if near and not r["in_danger"]:r["encounters"]+=1;r["escaped"]=False
    if r["in_danger"] and not near:r["safe_ticks"]=0
    r["in_danger"]=near
    if near:r["safe_ticks"]=0
    else:r["safe_ticks"]+=1
    if r["encounters"] and r["safe_ticks"]>=30:r["escaped"]=True
    if r["last"] is not None:r["travel"]+=grid.distance(p,r["last"])
    r["last"]=p[:]
    update_rest(lab)
    lab.observer_note=("脫離追擊" if r["escaped"] else "危險" if near else "探索")+"｜營地距離 "+str(grid.distance(p,r["home"]))

def view(s):
    r=s["survival"]
    return {k:r[k] for k in ("home","retreat","escaped","in_danger","encounters","travel","safe_ticks","rations","rest","rests")}
