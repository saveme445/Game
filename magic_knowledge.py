"""First non-linear grimoire study integration.
These public prototype teaching notes are not secret lore or a complete invention system.
All chapters may be studied in any order, and casting needs the coupled set.
"""
import parallel_magic as magic
import magic_physics as physics
import magic_composition as composition
import spatial_combat as sc
from game import HOME,WILD

CONCEPTS=("principle","control","application")
CONCEPT_NAMES={"principle":"原理","control":"控制","application":"術式","practice":"獨立術式","composition":"複合結構"}
def parts_for(spell):
    if spell in physics.PRIMITIVES or spell in composition.NEW:return ("practice",)
    if spell in composition.RECIPES:return ("composition",)
    return CONCEPTS
SOURCE_SPECS={
 "village":("基礎術式手稿",HOME,("ward","mend","vigor","magic_circle","energy_transfer","force_field","impulse","dissipate","trigger","bio_sense","tissue_repair","metabolic","bio_energy")),
 "craft":("物質與氣流筆記",HOME,("enchant","stride","focus","gas_flow","amplify","compress","reshape","material_bind","energy_store","pressure","feedback","attention")),
 "wilderness":("元素術式殘頁",WILD,("ember","frost","disrupt","fire_source","heat_extract","water_control","phase_change","sense","phase_mod","counter_field"))}
def state(s):return s.setdefault("study_magic",{"understood":{},"active":{}})
def seed_sources(w):
    for source,(label,loc,spells) in SOURCE_SPECS.items():
        if any(o.get("magic_source")==source for o in w.objects.values()):continue
        oid=w.add("magic_notes",loc,"furniture",label=label)
        w.objects[oid]["magic_source"]=source
    w.sync()
def sections(s,cid,spell):return state(s)["understood"].setdefault(cid,{}).setdefault(spell,[])
def source_available(w,s,cid,oid,spell):
    o=w.objects.get(oid);p=s["positions"].get(cid)
    if not o or p is None or o["location"]!=w.characters[cid].location or "tile" not in o:return False
    spec=SOURCE_SPECS.get(o.get("magic_source"))
    return bool(spec and spell in spec[2] and sc.distance(p,o["tile"])<=1)
def choices(w,s,cid):
    if cid not in s["positions"] or cid in state(s)["active"]:return []
    understood=state(s)["understood"].get(cid,{})
    out=[]
    for oid,o in w.objects.items():
        spec=SOURCE_SPECS.get(o.get("magic_source"))
        if not spec:continue
        for spell in spec[2]:
            if not source_available(w,s,cid,oid,spell):continue
            for concept in parts_for(spell):
                if concept not in understood.get(spell,[]):
                    out.append({"action":{"action":"study_spell","object_id":oid,"spell":spell,"concept":concept},"label":"研讀 "+magic.SPELLS[spell]["name"]+"・"+CONCEPT_NAMES[concept]})
    return out
def begin(w,s,cid,a):
    if a not in [r["action"] for r in choices(w,s,cid)] or sc.busy(s,cid) or cid in magic.init(s)["casting"] or w.current_activity(cid)!="awake":return False
    c=w.characters[cid]
    if c.hp<=0 or c.stamina<2:return False
    c.stamina-=2
    duration=max(10,round(22-.12*c.effective("LRN")-.06*c.effective("FOC")))
    state(s)["active"][cid]={"object_id":a["object_id"],"spell":a["spell"],"concept":a["concept"],"start":w.minute,"due":w.minute+duration,"hp":c.hp}
    return True
def cancel(s,cid):return state(s)["active"].pop(cid,None) is not None
def tick(w,s,cid,combat=False):
    a=state(s)["active"].get(cid)
    if not a:return None
    c=w.characters[cid]
    if combat or c.hp<a["hp"] or c.hp<=0 or w.current_activity(cid)!="awake" or not source_available(w,s,cid,a["object_id"],a["spell"]):
        cancel(s,cid);return "研讀中斷"
    if w.minute<a["due"]:return None
    cancel(s,cid)
    spell=a["spell"];part=a["concept"];known=sections(s,cid,spell)
    if part not in known:known.append(part)
    w.life_events.append({"type":"magic_study","actor":cid,"spell":spell,"concept":part,"minute":w.minute})
    if set(parts_for(spell))<=set(known):
        entries=magic.init(s)["known"].setdefault(cid,[])
        if spell not in entries:entries.append(spell)
        if spell in composition.RECIPES and not magic.knows(s,cid,spell):return "已理解複合結構；仍缺有效核心術式"
        return "已習得 "+magic.SPELLS[spell]["name"]
    return "理解 "+magic.SPELLS[spell]["name"]+"・"+CONCEPT_NAMES[part]
def view(s,cid):
    return {"known":[spell for spell in magic.init(s)["known"].get(cid,[]) if magic.knows(s,cid,spell)],"requirements":composition.requirements(),"variants":{spell:composition.plan(spell,magic.init(s)["known"].get(cid,[])) for spell in composition.RECIPES},"sections":state(s)["understood"].get(cid,{}),"active":state(s)["active"].get(cid)}
def validate(w,s):
    data=s.get("study_magic")
    if data is None:return
    if not isinstance(data,dict) or set(data)!={"understood","active"}:raise ValueError("Invalid magic study")
    for cid,spells in data["understood"].items():
        if cid not in w.characters or not isinstance(spells,dict):raise ValueError("Invalid scholar")
        for spell,parts in spells.items():
            if spell not in magic.SPELLS or not isinstance(parts,list) or len(parts)!=len(set(parts)) or not set(parts)<=set(CONCEPT_NAMES):raise ValueError("Invalid concept")
    for cid,a in data["active"].items():
        if cid not in w.characters or not isinstance(a,dict) or a.get("spell") not in magic.SPELLS or a.get("concept") not in CONCEPT_NAMES or a.get("object_id") not in w.objects or type(a.get("due")) is not int or type(a.get("start")) is not int or a["due"]<=a["start"] or not isinstance(a.get("hp"),(int,float)):raise ValueError("Invalid study progress")
