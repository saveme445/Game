"""Sandbox-only character configuration, no story grants."""
import equipment_model as gear
EDITABLE=("STR","END","CON","AGI","DEX","BAL","REF","SPD","VIS","PER","HEA","MANA_SEN","FOC","MANA_CAP","MANA_OUT","MANA_CTL","MANA_REC")
PRESETS={
 "scout":{"STR":45,"END":65,"CON":45,"AGI":95,"DEX":85,"BAL":80,"REF":90,"SPD":90,"VIS":95,"PER":100,"HEA":85,"MANA_SEN":90,"FOC":70,"MANA_CAP":65,"MANA_OUT":35,"MANA_CTL":80},
 "vanguard":{"STR":90,"END":90,"CON":95,"DEX":40,"AGI":15,"SPD":20,"REF":35,"BAL":75,"FOC":35,"MANA_CAP":35,"MANA_OUT":30,"MANA_CTL":35},
 "skirmisher":{"STR":50,"END":65,"CON":45,"DEX":85,"AGI":85,"SPD":85,"FOC":50,"MANA_CAP":45,"MANA_OUT":45,"MANA_CTL":50},
 "arcanist":{"STR":30,"END":40,"CON":35,"DEX":45,"AGI":55,"SPD":55,"FOC":90,"MANA_CAP":100,"MANA_OUT":90,"MANA_CTL":90},
 "lancer":{"STR":65,"END":75,"CON":55,"DEX":75,"AGI":85,"SPD":95,"VIS":65,"FOC":45,"MANA_CAP":30,"MANA_OUT":30,"MANA_CTL":35},
 "sniper":{"STR":30,"END":55,"CON":35,"DEX":95,"AGI":60,"SPD":85,"VIS":100,"FOC":70,"MANA_CAP":20,"MANA_OUT":20,"MANA_CTL":25},
 "archer":{"STR":35,"END":65,"CON":40,"DEX":90,"AGI":75,"SPD":80,"VIS":85,"FOC":45,"MANA_CAP":25,"MANA_OUT":25,"MANA_CTL":30},
 "spellblade":{"STR":65,"END":65,"CON":60,"DEX":65,"AGI":65,"SPD":65,"FOC":75,"MANA_CAP":70,"MANA_OUT":65,"MANA_CTL":75}}
LABELS={"scout":"盜賊斥侯","vanguard":"重裝戰士","skirmisher":"敏捷游擊","arcanist":"純魔術師","spellblade":"魔武均衡","archer":"純遠程弓手","sniper":"狙擊手（精密弓）","lancer":"疾風槍士"}
KITS={"unarmed":"徒手","short_sword":"短劍","spear":"長槍","greatsword":"大劍","dagger":"匕首","staff":"法杖","bow":"弓"}
TALENTS={"none":"不配置","footwork":"步法：移動負重附加間隔減1","economy":"節制：物理出招體力成本約減15%","concentration":"專注：魔法專注容量+8"}
def apply(c,values):
    if not isinstance(values,dict) or not values or not set(values)<=set(EDITABLE):return False
    if any(type(x) not in (int,float) or not 0<=x<=100 or int(x)!=x for x in values.values()):return False
    c.attributes.update({k:int(v) for k,v in values.items()})
    c.stamina=c.max_stamina;c.mana=c.attributes["MANA_CAP"]
    __import__("combat_stats").enable(c)
    return True
def view(c,lab):
    return {"derived":__import__("combat_stats").summary(c),"attributes":{k:c.attributes[k] for k in EDITABLE},"presets":[{"id":k,"name":v} for k,v in LABELS.items()],
            "kits":[{"id":k,"name":v} for k,v in KITS.items()],"kit":lab.kit,
            "talents":[{"id":k,"name":v} for k,v in TALENTS.items()],"talent":lab.talent}
def kit(w,s,cid,kind):
    if kind not in KITS:return False
    # Only replace the explicitly spawned sandbox loadout, never player loot.
    fixtures=s.setdefault("lab_kit_by_actor",{})
    for oid in list(fixtures.get(cid,s.get("lab_kit_objects",[]) if cid=="a" else [])):
        if oid in w.objects:del w.objects[oid]
        s.get("packed",{}).pop(oid,None)
    fixtures[cid]=[]
    if cid=="a":s["lab_kit_objects"]=fixtures[cid]
    gear.equip(w,s,cid,"weapon",None)
    if kind!="unarmed":
        oid=w.add(kind,None,"carried",owner=cid,label=KITS[kind])
        fixtures[cid].append(oid)
        gear.equip(w,s,cid,"weapon",oid)
        if kind=="bow":
            for _ in range(24):fixtures[cid].append(w.add("arrow",None,"carried",owner=cid,label="箭矢"))
    w.sync()
    return True
