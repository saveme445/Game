"""Prototype compositional planner. All masks resolve to an explicit result;
missing prerequisites disable only dependent nodes. Game units, not SI.
Layered graph is a data model, not a free-form graphical editor.
"""
from itertools import product
import magic_physics as p
from magic_profiles import metrics

# Each new primitive can independently produce a bounded typed field marker.
# Domain-specific persistent material/biological simulation is not yet present.
NODES={
 "heat_extract":("熱能抽取","thermal",-1),
 "water_control":("水分控制","water",1),
 "phase_change":("相變控制","ice",1),
 "material_bind":("物質結合","binding",1),
 "energy_store":("能量儲存","storage",1),
 "trigger":("條件釋放","trigger",1),
 "force_field":("力場產生","force",1),
 "impulse":("動量轉移","impulse",1),
 "dissipate":("能量吸收","absorption",1),
 "sense":("魔力感應","sense",1),
 "phase_mod":("相位調整","phase",1),
 "counter_field":("反向擾動","counter",1),
 "bio_sense":("生理感知","biosense",1),
 "tissue_repair":("組織修復","repair",1),
 "metabolic":("代謝控制","metabolic",1),
 "bio_energy":("生理能量轉換","bioenergy",1),
 "pressure":("氣壓控制","pressure",1),
 "feedback":("回饋控制","feedback",1),
 "attention":("注意力控制","attention",1)}
NEW={k:{"name":v[0],"mana":1,"ticks":5,"focus":20,"hands":False,
        "detail":"獨立術式：建立 "+v[1]+" 型暫態場；目前為抽象狀態，完整物理／生理交互作用待開發。"} for k,v in NODES.items()}
# Ordered candidate graphs. Core is the minimum necessary operative node.
# Dependencies are explicit, not percentages of pages read.
RECIPES={
 "ember":(p.FIRE_ARROW,"fire_source",{"energy_transfer":("fire_source",),"amplify":("fire_source",),"compress":("fire_source",),"reshape":("fire_source",)}),
 "frost":(("heat_extract","energy_transfer","water_control","phase_change","reshape","magic_circle"),"heat_extract",{"energy_transfer":("heat_extract",),"phase_change":("heat_extract","water_control"),"reshape":("phase_change",)}),
 "enchant":(("fire_source","energy_transfer","material_bind","energy_store","trigger","magic_circle"),"material_bind",{"energy_transfer":("fire_source",),"material_bind":("fire_source",),"energy_store":("material_bind",),"trigger":("energy_store",)}),
 "ward":(("force_field","reshape","impulse","dissipate","trigger","magic_circle"),"force_field",{"reshape":("force_field",),"impulse":("force_field",),"dissipate":("force_field",),"trigger":("force_field",)}),
 "disrupt":(("sense","phase_mod","counter_field","energy_transfer","magic_circle"),"counter_field",{"phase_mod":("sense",),"energy_transfer":("counter_field",)}),
 "mend":(("bio_sense","tissue_repair","metabolic","bio_energy","magic_circle"),"tissue_repair",{"metabolic":("bio_sense",),"bio_energy":("tissue_repair",)}),
 "vigor":(("bio_sense","metabolic","bio_energy","feedback","magic_circle"),"bio_energy",{"metabolic":("bio_sense",),"feedback":("bio_energy",)}),
 "stride":(("gas_flow","pressure","impulse","feedback","magic_circle"),"gas_flow",{"pressure":("gas_flow",),"impulse":("pressure",),"feedback":("impulse",)}),
 "focus":(("bio_sense","attention","feedback","magic_circle"),"attention",{"feedback":("attention",)})}
def requirements():return {k:list(v[0]) for k,v in RECIPES.items()}
def plan(spell,known):
    seq,core,deps=RECIPES[spell];known=set(known);used=[]
    for op in seq:
        if op in known and all(x in used for x in deps.get(op,())):used.append(op)
    valid=core in used
    full=valid and len(used)==len(seq)
    # Weight actual resolved capabilities, not known-but-disconnected nodes.
    strength=(len(used)/len(seq)) if valid else 0
    if spell=="ember" and valid:
        field=p.blank()
        for op in used:field=p.operation(op,field)
        delivery=sum(x in used for x in ("gas_flow","energy_transfer","reshape"))
        mode="ray" if delivery else "field"
        reach=1+int("gas_flow" in used)+int("energy_transfer" in used)+2*int("reshape" in used)
        # Energy is conserved through concentration and transfer; control changes coupling.
        damage=p.arrow_damage({"field":field}) if mode=="ray" else 0
    else:field=None;mode="effect" if valid else "invalid";reach=0;damage=0
    if valid and spell=="stride" and "impulse" not in used:mode="breeze"
    if valid and spell=="enchant" and "trigger" not in used:mode="stored_field"
    if valid and spell=="frost" and "phase_change" not in used:mode="cooling_ray"
    if not valid:mode="invalid"
    if spell=="frost" and valid:
        reach=1+int("energy_transfer" in used)+int("phase_change" in used)+int("reshape" in used)
    return {"spell":spell,"valid":valid,"full":full,"used":used,"missing":[x for x in seq if x not in used],
            "strength":strength,"mode":mode,"range":reach,"damage":damage,"field":field,
            "metrics":metrics(spell,seq,used,valid)}
def variants(spell):
    seq=RECIPES[spell][0]
    for mask in product((False,True),repeat=len(seq)):
        known=[op for op,b in zip(seq,mask) if b]
        yield known,plan(spell,known)
def graph(spell,known,layer_map=None):
    """Produce an acyclic, layer-aware dependency graph for the resolved recipe."""
    result=plan(spell,known);used=result["used"];deps=RECIPES[spell][2];layer_map=layer_map or {}
    nodes=[]
    for i,op in enumerate(used):
        layer=layer_map.get(op,0)
        if type(layer) is not int or not 0<=layer<=7:raise ValueError("layer out of range")
        nodes.append({"id":op,"layer":layer,"order":i})
    from magic_ring import layout
    rings=[]
    for layer in sorted({n["layer"] for n in nodes}):
        rings.append(dict(layout([n["id"] for n in nodes if n["layer"]==layer]),layer=layer))
    links=[]
    for op in used:
        for src in deps.get(op,()):
            a=next(n for n in nodes if n["id"]==src);b=next(n for n in nodes if n["id"]==op)
            if a["layer"]>b["layer"]:raise ValueError("reverse interlayer dependency")
            links.append({"from":src,"to":op,"via":a["layer"]!=b["layer"]})
    return {"nodes":nodes,"links":links,"rings":rings,"result":result}
def cast_node(w,s,cid,op):
    import spatial_combat as sc
    x,y=s["positions"][cid];dx,dy=s["facing"].get(cid,[1,0]);tile=(x+dx,y+dy)
    if not sc.legal(tile,sc.terrain(w),sc.dimensions(s)):return False
    # Selected standalone nodes have bounded concrete effects on existing world state.
    # Others still only create typed markers, pending domain simulation.
    import parallel_magic as m
    if op=="heat_extract":
        row=p.fields(s).get(p.tile_key(s,tile))
        if not row or row["field"]["heat"]<=0:return False
        row["field"]["heat"]=max(0,row["field"]["heat"]-2)
        # Removed energy is an explicit sink into the abstract environment.
    elif op in ("force_field","tissue_repair","bio_energy","attention"):
        char=w.characters[cid];state=m.init(s)
        effects=state["effects"].setdefault(cid,{})
        strengths=state.setdefault("strength",{}).setdefault(cid,{})
        actual=state.setdefault("effect_values",{}).setdefault(cid,{})
        if op=="force_field":effects["ward"]=s["tick"]+10;strengths["ward"]=.2;actual["ward"]=.1
        elif op=="tissue_repair":char.hp=min(100,char.hp+1)
        elif op=="bio_energy":char.stamina=min(char.max_stamina,char.stamina+2)
        elif op=="attention":effects["focus"]=s["tick"]+10;strengths["focus"]=.2;actual["focus"]=3
    data=s.setdefault("typed_magic_fields",{})
    key=p.tile_key(s,tile)+":"+op
    data[key]={"tile":list(tile),"node":op,"kind":NODES[op][1],"value":NODES[op][2],"until":s["tick"]+100}
    return True
def tick(s):
    for k,v in list(s.get("typed_magic_fields",{}).items()):
        if v["until"]<=s["tick"]:del s["typed_magic_fields"][k]
def view(s):
    prefix=p.location_key(s)+":"
    return [v for k,v in s.get("typed_magic_fields",{}).items() if k.startswith(prefix) and v["until"]>s["tick"]]
def validate(s):
    fields=s.get("typed_magic_fields",{})
    if not isinstance(fields,dict) or len(fields)>12000:raise ValueError("invalid typed fields")
    for k,v in fields.items():
        if not isinstance(k,str) or not isinstance(v,dict) or set(v)!={"tile","node","kind","value","until"} or v["node"] not in NODES:raise ValueError("invalid typed field")
        t=v["tile"]
        if not isinstance(t,list) or len(t)!=2 or any(type(i) is not int for i in t) or not __import__("arena_grid").legal(t,set(),__import__("arena_grid").dimensions(s)) or type(v["until"]) is not int or v["until"]<0:raise ValueError("invalid field position")
        if (v["kind"],v["value"])!=NODES[v["node"]][1:]:raise ValueError("invalid field type")
