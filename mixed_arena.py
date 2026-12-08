"""19-body integration prototype in the real spatial engine.
10 creature adapters use existing species attack geometry/timing but human-body
damage API (HP capped at 100). No claim of full native multi-beast lifecycle.
All plans are formed before action submission, own visibility only.
"""
from collections import Counter
from copy import deepcopy
import random
import spatial_combat as sc, pvp_duel as duel, arena_monsters as monsters
import lab_builds,parallel_magic as magic,battle_terrain as bt,duel_field,arena_grid as grid
from game import WILD,HOME
ROSTERS=(("vanguard","arcanist","sniper"),("lancer","spellblade","archer"),("scout","vanguard","arcanist"))
def configure(lab,seed=42):
    w=lab.w;s=sc.state(w);rng=random.Random(seed)
    s["mixed"]=True;s["teams"]={};s["multi_species"]={};s["radio"]=[];s["radio_count"]=0;s["friendly_hits"]=0;s["friendly_damage"]=0
    s["arena_size"]=list(grid.HUGE);s["arena_terrain"]=grid.obstacles(grid.HUGE);bt.setup(s)
    s["positions"]={};s["hostile"]={};s["sniper_actors"]=[];s["scout_actors"]=[];s["trap_charges"]={};s["traps"]=[]
    template=deepcopy(w.characters["a"])
    for c in w.characters.values():c.location=HOME
    builds={};policies={};occupied=set()
    for i in range(19):
        cid=chr(97+i) if i<9 else "beast"+str(i-8)
        if i<9:
            role=ROSTERS[i//3][i%3];team=str(i//3+1)
            center=((1225,991),(1274,991),(1250,1020))[i//3]
            pos=(center[0]+i%3*2,center[1]+i%3)
        else:
            species=list(monsters.PROFILES)[(i-9)%len(monsters.PROFILES)]
            role="monster";team="wild:pack:"+species if species in ("stalker","pursuer","ridgeback") else "wild:"+cid
            pos=(1235+(i-9)%5*7,997+(i-9)//5*9)
            s["multi_species"][cid]=species
        c=deepcopy(template);c.id=cid;c.name=lab_builds.LABELS[role]+team if i<9 else monsters.PROFILES[species]["name"]+str(i-8)
        c.attributes={k:50 for k in c.attributes};c.conditioning={k:1.0 for k in c.attributes}
        c.skills={"blade":30,"archery":30};c.location=WILD;c.hp=100;c.stress=0;c.hunger=0;c.inventory={}
        w.characters[cid]=c;w.daily[cid]=__import__("daily_life").new_state();w.minds[cid]=deepcopy(w.minds["a"])
        for oid,o in list(w.objects.items()):
            if o["owner"]==cid and o["state"]=="carried":del w.objects[oid];s.get("packed",{}).pop(oid,None)
        s.get("worn",{}).pop(cid,None);s.get("equipment",{}).pop(cid,None)
        if i<9:
            lab_builds.apply(c,lab_builds.PRESETS[role]);lab_builds.kit(w,s,cid,duel.BUILDS[role])
            magic.init(s)["known"][cid]=[] if role in ("archer","sniper") else list(magic.SPELLS)
            if role=="scout":s["scout_actors"].append(cid);c.skills.update(tracking=75,stealth=60)
            if role=="sniper":s["sniper_actors"].append(cid);c.skills["elevation_sense"]=60
            s["trap_charges"][cid]=3;__import__("ranged_support").init(s,cid)
        else:
            profile=monsters.PROFILES[species];c.combat_hp_cap=profile["hp"];c.hp=c.max_hp;c.stamina=c.max_stamina;c.mana=0
            c.attributes["STR"]=min(100,round(50*profile["damage"]));c.attributes["SPD"]=95 if profile["speed"]<=2 else 50
            magic.init(s)["known"][cid]=[];lab_builds.kit(w,s,cid,"unarmed")
            s["trap_charges"][cid]=2 if species in ("seer","spell_hunter") else 0
        pos=(pos[0]+rng.randint(-2,2),pos[1]+rng.randint(-2,2))
        pos=grid.near(pos,set(map(tuple,s["arena_terrain"]))|occupied,grid.HUGE);occupied.add(tuple(pos))
        s["positions"][cid]=list(pos);s["facing"][cid]=[1,0];s["teams"][cid]=team
        builds[cid]=role;policies[cid]="utility" if i<9 else "species_adapter"
    lab.duel={"builds":builds,"policies":policies,"notes":{},"actions":{k:Counter() for k in builds},"rejected":{k:Counter() for k in builds},"last":[]}
    lab.actor="a";lab.combat_role=builds["a"];lab.kit=duel.BUILDS[lab.combat_role];lab.observer="duel"
    w.sync();sc.ensure(w)
    return lab
def radio_receive(s,cid):
    t=s["tick"]
    return [dict(m) for m in s["radio"] if m["recipient"]==cid and m["deliver"]<=t<m["expires"]]
def plan(lab,cid,v):
    s=sc.state(lab.w);w=lab.w
    p=tuple(next(x["tile"] for x in v["people"] if x["id"]==cid))
    targets=[x for x in v["people"] if x.get("hostile") and x["hp"]>0]
    lanes={"operation":[],"magic":[],"combat":[]}
    if not targets:
        hints=radio_receive(s,cid)
        if hints:
            q=hints[-1]["tile"];n=grid.step(p,q,set(map(tuple,v["terrain"])),grid.HUGE,limit=512)
            lanes["operation"]=[{"action":"move_intent","direction":[n[0]-p[0],n[1]-p[1]]}]
            return lanes,"依通訊搜索，未取得目標視野"
        if v.get("last_seen"):return duel_field.search(v)
        # Patrol toward the contested center, not hidden actor positions.
        n=grid.step(p,(1250,1000),set(map(tuple,v["terrain"])),grid.HUGE,limit=512)
        lanes["operation"]=[{"action":"move_intent","direction":[n[0]-p[0],n[1]-p[1]]}]
        return lanes,"搜索"
    q=min(targets,key=lambda x:sc.distance(p,x["tile"]))["tile"]
    if cid in s["multi_species"]:
        spell=__import__("beast_magic").plan(w,s,cid,v)
        if spell:return spell
        species=s["multi_species"][cid];d=sc.distance(p,q);f=sc.direction_to(p,q)
        prof=monsters.PROFILES[species]
        # Pack members coordinate by visible allies; different species remain hostile.
        allies=[x for x in v["people"] if x["id"]!=cid and not x.get("hostile") and x["hp"]>0]
        if species in ("stalker","pursuer","ridgeback") and allies and d>2:
            target=min(targets,key=lambda x:sc.distance(p,x["tile"])+min(sc.distance(a["tile"],x["tile"]) for a in allies))
            q=target["tile"];d=sc.distance(p,q);f=sc.direction_to(p,q)
        if v["stage"].startswith("可行動") and v.get("trap_charges",0)>0 and 3<=d<=6 and species in ("seer","spell_hunter"):
            return {"operation":[],"magic":[],"combat":[{"action":"place_snare"}]},"佈置束縛陷阱"
        if d<=prof["range"] and (p[0]==q[0] or p[1]==q[1]) and v["stage"].startswith("可行動"):
            lanes["combat"]=[{"action":"species_attack","direction":list(f),"distance":d}]
        elif not sc.busy(s,cid):
            n=grid.step(p,q,set(map(tuple,v["terrain"]))|{tuple(x["tile"]) for x in v["people"] if x["id"]!=cid},grid.HUGE,limit=512)
            lanes["operation"]=[{"action":"move_intent","direction":[n[0]-p[0],n[1]-p[1]],"sprint":prof["speed"]<=2}]
        return lanes,"魔獸獨立追獵"
    role=lab.duel["builds"][cid];style="blade" if role in ("archer","sniper","lancer","vanguard") else "mixed"
    lanes,note=__import__("lab_observer").plan(v,style)
    lanes,note,_=__import__("lab_tactical").select(v,style,lanes,note)
    lanes,note=__import__("role_tactics").apply(v,lanes,note,style)
    lanes,note=duel_field.augment(v,lanes,note)
    lanes,note=__import__("ranged_support").augment(v,lanes,note)
    lanes,note=__import__("advanced_tactics").plan(v,lanes,note,style)
    if v.get("scout"):lanes,note=__import__("scout_combat").plan(v,lanes,note)
    return lanes,note
def species_attack(w,s,cid,a):
    if sc.busy(s,cid):return False
    profile={"arena_monster":s["multi_species"][cid],"beast_moves":s.setdefault("multi_moves",{}).get(cid,0)+1}
    s["multi_moves"][cid]=profile["beast_moves"]
    reach,wide,windup,recovery,kind,mult=monsters.attack(profile,a["distance"])
    t=s["tick"];p=s["positions"][cid]
    s["pending"][cid]={"due":t+windup,"style":"normal","origin":list(p),"facing":a["direction"],"reach":reach,"power":mult*(1.5 if __import__("beast_magic").active(s,cid,"rage") else 1),"wide":wide,"chain":0,"verb":"hunt_strike"}
    s["ready"][cid]=t+recovery
    sc.presentation.emit(s,"monster_windup",cid,origin=list(p),facing=a["direction"],reach=reach,move=kind)
    return True
def step(lab):
    w=lab.w;s=sc.state(w);t=s["tick"];living=[cid for cid in s["positions"] if w.characters[cid].hp>0]
    plans={};outgoing=[]
    for cid in living:
        v=duel.view(lab,cid)
        v["hp"]=100*v["hp"]/v.get("max_hp",100)
        plans[cid],lab.duel["notes"][cid]=plan(lab,cid,v)
        # Message contains last sighting only. No modification of recipient vision.
        if cid not in s["multi_species"] and t%20==0:
            targets=[x for x in v["people"] if x.get("hostile") and x["hp"]>0]
            if targets:
                q=min(targets,key=lambda x:sc.distance(s["positions"][cid],x["tile"]))
                for other in living:
                    if cid!=other and s["teams"][cid]==s["teams"][other] and sc.distance(s["positions"][cid],s["positions"][other])<=20:
                        outgoing.append({"sender":cid,"recipient":other,"tile":list(q["tile"]),"seen":t,"deliver":t+2,"expires":t+35})
    s["radio"]=[x for x in s["radio"] if x["expires"]>t]+outgoing;s["radio_count"]+=len(outgoing)
    for cid in sorted(living,reverse=bool(t%2)):
        for lane in ("operation","magic","combat"):
            for a in plans[cid][lane]:
                ok=__import__("beast_magic").start(w,s,cid,a["skill"],a["tile"]) if a["action"]=="beast_magic" else species_attack(w,s,cid,a) if a["action"]=="species_attack" else duel.dispatch(lab,cid,a)
                (lab.duel["actions"] if ok else lab.duel["rejected"])[cid][a["action"]]+=1
    sc.tick(w,None);duel_field.tick(w,s);__import__("special_commitment").tick(w,s)
    lab.observer_note="三隊混戰・獨立感知｜存活 "+str(sum(w.characters[k].hp>0 for k in lab.duel["builds"]))
    lab.observer_actions=sum(sum(x.values()) for x in lab.duel["actions"].values())
