"""Species-specific magic and timed monster states, real hit cells and paid casts."""
from collections import Counter
import spatial_combat as sc, arena_grid as grid, battle_terrain as bt, parallel_magic as magic
SPECS={
 "eye_bolt":dict(label="靈眼震波",range=14,radius=2,ticks=12,cost=12,cd=55,damage=35,status="slow"),
 "seal":dict(label="斷詠封印",range=10,radius=2,ticks=10,cost=14,cd=75,damage=18,status="silence"),
 "stone_shell":dict(label="岩甲硬化",range=0,radius=0,ticks=8,cost=10,cd=100,status="shell"),
 "venom_mist":dict(label="毒霧吐息",range=7,radius=3,ticks=15,cost=12,cd=85,damage=20,status="venom"),
 "rage":dict(label="獵血狂暴",range=0,radius=0,ticks=7,cost=0,cd=120,status="rage"),
 "rift":dict(label="裂域寒潮",range=18,radius=4,ticks=20,cost=20,cd=90,damage=65,status="slow"),
}
SKILLS={"seer":("eye_bolt","seal"),"spell_hunter":("seal","eye_bolt"),"sentinel":("stone_shell","rift"),"elder":("stone_shell","rage"),"stalker":("venom_mist","rage"),"pursuer":("rage",),"ridgeback":("rage",),"ironhorn":("stone_shell","rage")}
LABELS={"slow":"霜縛","silence":"封魔","shell":"岩甲","rage":"狂暴","venom":"中毒"}
DURATION={"slow":30,"silence":35,"shell":70,"rage":80,"venom":50}
def init(s):
    return s.setdefault("beast_magic",{"casts":{},"states":{},"ready":{},"events":Counter()})
def active(s,cid,name):
    return init(s)["states"].get(cid,{}).get(name,{}).get("until",0)>s["tick"] if s.get("beast_magic_enabled") else False
def apply_status(s,cid,name,source):
    init(s)["states"].setdefault(cid,{})[name]={"until":s["tick"]+DURATION[name],"source":source,"next":s["tick"]+10}
def equip(w,s,cid):
    c=w.characters[cid];c.attributes["MANA_CAP"]=80;c.mana=80
    c.attributes["MANA_OUT"]=65;c.attributes["MANA_CTL"]=65
def choose(w,s,cid,v):
    if not s.get("beast_magic_enabled"):return None
    state=init(s);p=s["positions"][cid];c=w.characters[cid];t=s["tick"]
    if cid in state["casts"]:return "hold",None
    if not v["stage"].startswith("可行動"):return None
    enemies=[x for x in v["people"] if x.get("hostile") and x["hp"]>0]
    if not enemies:return None
    target=min(enemies,key=lambda x:grid.distance(p,x["tile"]));d=grid.distance(p,target["tile"])
    # A currently visible channel or spell preview draws interruptive species.
    emitters={x["actor"] for x in v.get("attack_preview",[]) if x["kind"]=="magic"}
    channels={x.get("actor") for x in v.get("raid_ritual",{}).get("channels",[]) if x.get("actor") in {e["id"] for e in enemies}}
    casting=emitters|channels
    if casting:
        target=min(enemies,key=lambda x:(x["id"] not in casting,grid.distance(p,x["tile"])));d=grid.distance(p,target["tile"])
    skills=("rift","stone_shell","seal","rage") if s.get("raid") and cid=="beast1" else SKILLS.get(s["multi_species"].get(cid),())
    for k in skills:
        spec=SPECS[k]
        if c.mana<spec["cost"] or c.stamina<6 or t<state["ready"].get(cid,{}).get(k,0):continue
        if spec["range"]==0:
            if c.hp/c.max_hp>(.8 if k=="stone_shell" else .6) or active(s,cid,spec["status"]):continue
            return k,p[:]
        if k=="seal" and target["id"] not in casting:continue
        if 2<=d<=spec["range"]:return k,target["tile"][:]
    return None
def plan(w,s,cid,v):
    choice=choose(w,s,cid,v)
    if not choice:return None
    k,p=choice;lanes={"operation":[],"magic":[],"combat":[]}
    if k=="hold":return lanes,"維持魔獸術式"
    lanes["magic"]=[{"action":"beast_magic","skill":k,"tile":p}]
    return lanes,SPECS[k]["label"]
def start(w,s,cid,k,p):
    if not s.get("beast_magic_enabled") or cid not in s.get("multi_species",{}) or k not in SPECS or cid not in s["positions"]:return False
    allowed=("rift","stone_shell","seal","rage") if s.get("raid") and cid=="beast1" else SKILLS.get(s["multi_species"][cid],())
    if k not in allowed:return False
    state=init(s);spec=SPECS[k];c=w.characters[cid];t=s["tick"];origin=s["positions"][cid]
    if c.hp<=0 or sc.busy(s,cid) or cid in state["casts"] or c.mana<spec["cost"] or c.stamina<6 or t<state["ready"].get(cid,{}).get(k,0):return False
    if grid.distance(origin,p)>spec["range"] or not bt.actor_visible(w,s,cid,p):return False
    if spec["range"]==0 and p!=origin:return False
    cells=[] if not spec["range"] else [[x,y] for x in range(p[0]-spec["radius"],p[0]+spec["radius"]+1) for y in range(p[1]-spec["radius"],p[1]+spec["radius"]+1) if (x-p[0])**2+(y-p[1])**2<=spec["radius"]**2 and grid.legal((x,y),sc.terrain(w),sc.dimensions(s))]
    c.mana-=spec["cost"];c.stamina-=6;state["ready"].setdefault(cid,{})[k]=t+spec["cd"]
    state["casts"][cid]={"actor":cid,"skill":k,"label":spec["label"],"start":t,"due":t+spec["ticks"],"origin":origin[:],"hp":c.hp,"cells":cells}
    s["ready"][cid]=t+spec["ticks"]+4
    state["events"][k+"_start"]+=1
    return True
def tick(w,s):
    if not s.get("beast_magic_enabled"):return
    st=init(s);t=s["tick"]
    for cid,cast in list(st["casts"].items()):
        c=w.characters[cid];spec=SPECS[cast["skill"]]
        if c.hp<cast["hp"] or c.hp<=0 or s["positions"].get(cid)!=cast["origin"]:
            del st["casts"][cid];st["events"]["interrupted"]+=1;continue
        if t<cast["due"]:continue
        del st["casts"][cid]
        if not spec["range"]:apply_status(s,cid,spec["status"],cid)
        else:
            cells=set(map(tuple,cast["cells"]))
            for other,p in list(s["positions"].items()):
                if other==cid or w.characters[other].hp<=0 or tuple(p) not in cells or t<s["dodge"].get(other,0):continue
                before=w.characters[other].hp
                raw=spec["damage"]
                if s.get("twenty",{}).get("world_raid"):
                    raw=__import__("damage_falloff").radial(raw,cast["origin"],p,spec["range"]+spec["radius"])
                    if not raw:continue
                sc.human_hit(w,s,cid,other,"normal",1,direct_damage=raw)
                if w.characters[other].hp>0 and (not s.get("twenty",{}).get("prepared") or w.characters[other].hp<before):apply_status(s,other,spec["status"],cid)
                st["events"][cast["skill"]+"_hit"]+=1
        sc.presentation.emit(s,"monster_magic",cid,origin=cast["origin"],cells=cast["cells"],spell=cast["skill"],name=spec["label"])
        st["events"][cast["skill"]+"_release"]+=1
    for cid,states in list(st["states"].items()):
        for k,row in list(states.items()):
            if row["until"]<=t or w.characters[cid].hp<=0:del states[k];continue
            if k=="slow":s["move_ready"][cid]=max(s["move_ready"].get(cid,0),t+1) if t%3==0 else s["move_ready"].get(cid,0)
            if k=="silence":magic.interrupted(s,cid)
            if k=="venom" and t>=row["next"]:
                row["next"]=t+10
                source=row["source"]
                if cid in s["positions"] and source in s["positions"] and w.characters[source].hp>0:sc.human_hit(w,s,source,cid,"normal",1,direct_damage=6)
def previews(s):
    return [{"actor":cid,"kind":"magic","due":row["due"],"cells":row["cells"],"skill":row["skill"]} for cid,row in init(s)["casts"].items()] if s.get("beast_magic_enabled") else []
def view(s,cid):
    if not s.get("beast_magic_enabled"):return {}
    st=init(s)
    return {"cast":st["casts"].get(cid),"states":[{"id":k,"name":LABELS[k],"until":r["until"]} for k,r in st["states"].get(cid,{}).items() if r["until"]>s["tick"]]}
