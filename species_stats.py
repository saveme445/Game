"""Species-specific attribute ceilings (human 100 reference, not global saturation)."""
PROFILES={
 "human":{},
 "eclipse_dragon":{"STR":240,"END":230,"CON":210,"AGI":75,"DEX":60,"BAL":140,"REF":145,"SPD":125,"VIS":170,"PER":190,"HEA":130,"MANA_CAP":300,"MANA_OUT":250,"MANA_CTL":185,"MANA_REC":220,"MANA_SEN":200,"SML":155,"INT":80,"COM":35},
 "seer":{"VIS":180,"PER":190,"HEA":145,"MANA_SEN":180,"MANA_CTL":150,"STR":65,"CON":80,"SPD":90},
 "ridgeback":{"STR":135,"CON":125,"END":150,"AGI":65,"DEX":60,"MANA_OUT":40},
 "elder":{"STR":170,"CON":190,"END":180,"AGI":40,"SPD":55,"DEX":45},
 "stalker":{"AGI":165,"SPD":180,"REF":160,"DEX":120,"CON":75,"END":85,"STR":90},
 "sentinel":{"CON":210,"END":190,"STR":155,"AGI":35,"SPD":55,"DEX":40,"MANA_OUT":130},
 "pursuer":{"SPD":200,"AGI":160,"END":145,"REF":150,"CON":70,"MANA_OUT":45},
 "ironhorn":{"STR":185,"CON":150,"END":160,"SPD":130,"AGI":60,"DEX":40},
 "spell_hunter":{"MANA_SEN":180,"MANA_CTL":150,"PER":155,"AGI":140,"SPD":145,"CON":70,"STR":90}
}
def ceiling(species,key):
    if species not in PROFILES:raise ValueError("Unknown species")
    return PROFILES[species].get(key,100)
def validate(species,values,keys):
    import math
    if set(values)!=set(keys) or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=ceiling(species,k) for k,v in values.items()):raise ValueError("Invalid species attribute scores")
def apply(c,species,values):
    attrs={k:min(v,ceiling(species,k)) for k,v in c.attributes.items()}
    attrs.update(values);validate(species,attrs,c.attributes)
    c.species=species;c.attributes=attrs;c.stamina=c.max_stamina;c.mana=c.attributes["MANA_CAP"]
    return c

def wilderness(lab):
    import spatial_combat as sc
    w=lab.w;s=sc.state(w)
    for cid,kind in s.get("multi_species",{}).items():
        c=w.characters[cid]
        apply(c,kind,{k:round(v*.85) for k,v in PROFILES[kind].items()})
        c.hp=c.max_hp
        if cid in s.get("survival",{}).get("territory",{}):
            t=s["survival"]["territory"][cid]
            t["sense"]=round(t["sense"]*max(.7,c.effective("PER")/100))
    return lab
