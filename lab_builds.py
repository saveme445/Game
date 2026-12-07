"""Sandbox-only character configuration, no story grants."""
import equipment_model as gear
EDITABLE=("STR","END","CON","AGI","DEX","BAL","REF","SPD","FOC","MANA_CAP","MANA_OUT","MANA_CTL","MANA_REC")
PRESETS={
 "vanguard":{"STR":85,"END":85,"CON":80,"DEX":45,"AGI":40,"SPD":40,"FOC":35,"MANA_CAP":35,"MANA_OUT":30,"MANA_CTL":35},
 "skirmisher":{"STR":50,"END":65,"CON":45,"DEX":85,"AGI":85,"SPD":85,"FOC":50,"MANA_CAP":45,"MANA_OUT":45,"MANA_CTL":50},
 "arcanist":{"STR":30,"END":40,"CON":35,"DEX":45,"AGI":55,"SPD":55,"FOC":90,"MANA_CAP":100,"MANA_OUT":90,"MANA_CTL":90},
 "spellblade":{"STR":65,"END":65,"CON":60,"DEX":65,"AGI":65,"SPD":65,"FOC":75,"MANA_CAP":70,"MANA_OUT":65,"MANA_CTL":75}}
LABELS={"vanguard":"重裝戰士","skirmisher":"敏捷游擊","arcanist":"純魔術師","spellblade":"魔武均衡"}
KITS={"unarmed":"徒手","short_sword":"短劍","spear":"長槍","greatsword":"大劍","dagger":"匕首","staff":"法杖"}
TALENTS={"none":"不配置","footwork":"步法：移動負重附加間隔減1","economy":"節制：物理出招體力成本約減15%","concentration":"專注：魔法專注容量+8"}
def apply(c,values):
    if not isinstance(values,dict) or not values or not set(values)<=set(EDITABLE):return False
    if any(type(x) not in (int,float) or not 10<=x<=100 or int(x)!=x for x in values.values()):return False
    c.attributes.update({k:int(v) for k,v in values.items()})
    c.stamina=c.max_stamina;c.mana=c.attributes["MANA_CAP"]
    return True
def view(c,lab):
    return {"attributes":{k:c.attributes[k] for k in EDITABLE},"presets":[{"id":k,"name":v} for k,v in LABELS.items()],
            "kits":[{"id":k,"name":v} for k,v in KITS.items()],"kit":lab.kit,
            "talents":[{"id":k,"name":v} for k,v in TALENTS.items()],"talent":lab.talent}
def kit(w,s,cid,kind):
    if kind not in KITS:return False
    # Only replace the explicitly spawned sandbox loadout, never player loot.
    for oid in list(s.get("lab_kit_objects",[])):
        if oid in w.objects:del w.objects[oid]
        s.get("packed",{}).pop(oid,None)
    s["lab_kit_objects"]=[]
    gear.equip(w,s,cid,"weapon",None)
    if kind!="unarmed":
        oid=w.add(kind,None,"carried",owner=cid,label=KITS[kind])
        s["lab_kit_objects"]=[oid]
        gear.equip(w,s,cid,"weapon",oid)
    w.sync()
    return True
