"""Synchronized ritual circuit. All twelve paid anchors must remain occupied.
The existing sequential ritual remains a different, valid construction route."""
from copy import deepcopy
from collections import Counter
import spatial_combat as sc, parallel_magic as magic, raid_arena as raid
import arena_grid as grid, pvp_duel as duel, lab_builds
from game import WILD,HOME

def configure(lab,solo=False):
    raid.enable_long(lab);w=lab.w;s=sc.state(w);r=s["raid_ritual"]
    s["beast_magic_enabled"]=True
    __import__("beast_magic").equip(w,s,raid.BOSS)
    r["mode"]="solo" if solo else "chorus"
    r["participants"]=["b"] if solo else ["b","c"]+["ritual_"+str(i) for i in range(2,12)]
    r["group"]=None;r["failed_at"]=-1000
    if solo:
        w.characters["c"].location=HOME;s["positions"].pop("c",None)
        r["materials"]["b"]=32
    else:
        template=w.characters["b"]
        for i,cid in enumerate(r["participants"]):
            if cid not in w.characters:
                c=deepcopy(template);c.id=cid;c.name="陣式術士 "+str(i+1);c.location=WILD
                w.characters[cid]=c;w.daily[cid]=__import__("daily_life").new_state();w.minds[cid]=deepcopy(w.minds["b"])
                lab_builds.kit(w,s,cid,"staff")
                magic.init(s)["known"][cid]=list(magic.SPELLS)
            s["teams"][cid]="party";lab.duel["builds"][cid]="arcanist";lab.duel["policies"][cid]="utility"
            lab.duel["actions"][cid]=Counter();lab.duel["rejected"][cid]=Counter()
            p=r["nodes"][i];s["positions"][cid]=grid.near((p[0]+(2 if p[0]>=r["center"][0] else -2),p[1]),sc.terrain(w)|{tuple(q) for k,q in s["positions"].items() if k!=cid},sc.dimensions(s))
            s["positions"][cid]=list(s["positions"][cid]);s["facing"][cid]=[1,0]
            r["materials"][cid]=6
    w.sync();sc.ensure(w)
    return lab

def plan(lab,cid,v):
    s=sc.state(lab.w);r=s["raid_ritual"]
    if r["mode"]=="solo":return raid.ritual_plan(lab,cid,v)
    if r["finished"]:return __import__("mixed_arena").plan(lab,cid,v)
    if r["group"]:return raid.lanes(),"同步維持魔法陣"
    i=r["participants"].index(cid);p=s["positions"][cid];q=r["nodes"][i]
    if p==q:return raid.lanes(),"等待其他術士就位"
    return raid.lanes([raid.walk(v,p,q)]),"前往同步錨點"

def start_group(w,s):
    r=s["raid_ritual"];t=s["tick"]
    if r.get("mode")!="chorus" or r["finished"] or r["group"] or t-r["failed_at"]<15:return False
    ids=r["participants"]
    for i,cid in enumerate(ids):
        c=w.characters[cid]
        if c.hp<=0 or s["positions"].get(cid)!=r["nodes"][i] or tuple(r["nodes"][i]) in sc.terrain(w) or sc.busy(s,cid) or cid in magic.init(s)["casting"] or not magic.knows(s,cid,"magic_circle") or __import__("beast_magic").active(s,cid,"silence") or c.mana<12 or c.stamina<10 or r["materials"][cid]<2:return False
    # All validations precede payment: no partial-start resource loss.
    for i,cid in enumerate(ids):
        c=w.characters[cid];c.mana-=12;c.stamina-=10;r["materials"][cid]-=2
        r["channels"][cid]={"actor":cid,"slot":i,"tile":r["nodes"][i][:],"start":t,"due":t+40,"hp":c.hp}
        r["energy"][i]=(.5+.5*c.effective("MANA_OUT")/100)*(.5+.5*c.effective("MANA_CTL")/100)
    r["group"]={"start":t,"anchors_due":t+40,"due":t+190}
    s["raid"]["events"]["chorus_start"]+=1
    return True

def tick(w,s):
    r=s["raid_ritual"];t=s["tick"]
    if r.get("mode")!="chorus":return False
    group=r["group"]
    if not group:
        if t>=r["release_until"]:r["released_cells"]=[]
        return True
    if any(w.characters[cid].hp<=0 or w.characters[cid].hp<ch["hp"] or s["positions"].get(cid)!=ch["tile"] or tuple(ch["tile"]) in sc.terrain(w) or cid in magic.init(s)["casting"] or __import__("beast_magic").active(s,cid,"silence") for cid,ch in r["channels"].items()):
        r["channels"].clear();r["completed"].clear();r["energy"].clear();r["group"]=None;r["failed_at"]=t
        s["raid"]["events"]["chorus_interrupted"]+=1
        return True
    if t>=group["anchors_due"] and not r["completed"]:
        r["completed"]={i:t for i in range(12)}
        for ch in r["channels"].values():ch.update(start=group["anchors_due"],due=group["due"],phase="core")
    if t<group["due"]:return True
    cells=raid.disk(s,r["center"],raid.RADIUS)-sc.terrain(w)
    r["finished"]=True;r["released_cells"]=[list(p) for p in sorted(cells)];r["release_until"]=t+20
    # The cooperative circle does not exempt the defending warrior or other allies.
    for cid,p in list(s["positions"].items()):
        if cid not in r["participants"] and w.characters[cid].hp>0 and tuple(p) in cells:
            sc.human_hit(w,s,r["participants"][0],cid,"normal",1,direct_damage=round((4800 if s.get("twenty") else 960)*sum(r["energy"].values())/12))
    r["channels"].clear();r["group"]=None;s["raid"]["events"]["ritual_release"]+=1
    return True
