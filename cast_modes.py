"""Lab-only cast mode and independent local circle footprint; no free resource gains."""
import math
import parallel_magic as m
import combat_presentation as fx
MODES=("normal","quick","silent","charged","overcharge")
SILENT={"ward","stride"}
def options(w,s,cid,spell,mode="normal",size=1):
    if not s.get("lab_training") or mode not in MODES or type(size) is not int or size not in (1,5,9):return None
    if mode in ("charged","overcharge"):
        if spell not in ("ember","frost") or size!=1:return None
        v=m.variant(s,cid,spell);c=w.characters[cid]
        if not v or not v["full"] or c.effective("MANA_CTL")<50:return None
        spec=dict(m.SPELLS[spell]);factor=3 if mode=="charged" else 8
        spec["ticks"]*=factor*(3 if s.get("long_magic") else 1)
        spec["mana"]=math.ceil(m.cost(s,cid,spell)*(2 if mode=="charged" else 4))
        spec["focus"]+=8 if mode=="charged" else 18
        # Integrated paid energy, limited by control/output, not time alone.
        scale=1+(factor-1)*.55*(.5+.5*c.effective("MANA_CTL")/100)*(.5+.5*c.effective("MANA_OUT")/100)
        return dict(spec,mode=mode,size=1,charge_scale=scale)
    if spell in ("fire_fan","ice_floor") and size in (5,9) and mode=="normal":
        base=m.fusion.profile(s,cid,spell)
        if not base:return None
        c=w.characters[cid]
        if c.effective("MANA_CTL")<(70 if size==9 else 50):return None
        spec=dict(base);spec["ticks"]+=18 if size==9 else 8
        if s.get("long_magic"):spec["ticks"]*=5
        spec["focus"]+=14 if size==9 else 8;spec["mana"]+=16 if size==9 else 8
        return dict(spec,mode=mode,size=size,area=True)
    if spell not in m.composition.RECIPES or size==9:return None
    v=m.variant(s,cid,spell)
    if not v or not v["valid"]:return None
    c=w.characters[cid];spec=dict(m.SPELLS[spell]);mana=m.cost(s,cid,spell)
    if s.get("long_magic"):spec["ticks"]*=3
    if mode!="normal":
        if not v["full"] or c.effective("MANA_CTL")<45:return None
        if mode=="silent" and (spell not in SILENT or size!=1):return None
        spec["ticks"]=0 if mode=="silent" else max(1,math.ceil(spec["ticks"]*.6))
        spec["focus"]+=15 if mode=="silent" else 8
        mana=math.ceil(mana*(1.75 if mode=="silent" else 1.35))
    if size==5:
        spec["ticks"]+=6;spec["focus"]+=4;mana+=4
    return dict(spec,mana=mana,mode=mode,size=size)
def footprint(w,s,cid,size=5):
    import spatial_combat as sc
    x,y=s["positions"][cid];blocked=sc.terrain(w)
    radius=size//2
    cells=[(x+dx,y+dy) for dy in range(-radius,radius+1) for dx in range(-radius,radius+1)]
    return [list(p) for p in cells] if all(sc.legal(p,blocked,sc.dimensions(s)) for p in cells) else None
def submit(w,s,cid,spell,mode,size):
    if not isinstance(spell,str) or cid not in s["positions"] or w.characters[cid].hp<=0 or w.current_activity(cid)!="awake":return False
    spec=options(w,s,cid,spell,mode,size)
    if not spec:return False
    state=m.init(s);c=w.characters[cid];t=s["tick"]
    if cid in state["casting"] or state["queue"].get(cid) or t<state.get("mode_ready",{}).get(cid,0):return False
    if spec["focus"]+m.physical_focus(s,cid)>m.effective_capacity(w,s,cid) or (spec["hands"] and m.physical_focus(s,cid)>0):return False
    cells=footprint(w,s,cid,size) if size>1 else []
    if size>1 and cells is None:return False
    # Faster release still consumes at least original stamina plus a surcharge.
    stamina=max(m.stamina_price(s,m.SPELLS.get(spell,spec)),m.stamina_price(s,spec))+(2 if mode!="normal" else 0)+(size//2 if size>1 else 0)
    if c.mana<spec["mana"] or c.stamina<stamina:return False
    c.mana-=spec["mana"];c.stamina-=stamina
    state.setdefault("mode_ready",{})[cid]=t+max(12,spec["ticks"])
    if mode=="silent":
        fx.emit(s,"silent_cast",cid,origin=list(s["positions"][cid]),spell=spell)
        ok=m.resolve_one(w,s,cid,spell);fx.emit(s,"magic",cid,spell=spell,origin=list(s["positions"][cid]),facing=s["facing"].get(cid,[1,0]),ok=ok,cells=fx.spell_cells(w,s,cid,spell));return True
    state["casting"][cid]={"spell":spell,"start":t,"due":t+spec["ticks"],"duration":spec["ticks"],"focus":spec["focus"],"hands":spec["hands"],"cast_mode":mode,"circle_size":size,"circle_cells":cells,"anchor":list(s["positions"][cid]) if size>1 or mode in ("charged","overcharge") else None,"charge_scale":spec.get("charge_scale",1)}
    if spec.get("area"):
        state["casting"][cid].update(fusion=spell,area=True)
        state["notice"][cid]=m.fusion.RECIPES[spell]["name"]+f"｜{size}×{size}區域陣"
        return True
    state["notice"][cid]=m.SPEC_LABEL(spell)+"｜"+("蓄能長詠唱" if mode in ("charged","overcharge") else "5×5 陣" if size==5 else "速攻" if mode=="quick" else "詠唱")
    return True

def resolve_area(w,s,cid,cast):
    cells={tuple(p) for p in cast["circle_cells"]};spell=cast["spell"];size=cast["circle_size"]
    if spell=="ice_floor":
        for p in cells:
            m.fusion.fields(s)[m.fusion.key_for(s,p,"ice")]={"tile":list(p),"kind":"ice","until":s["tick"]+50}
        return True
    victims=m.fusion.targets(w,s,cid,cells)
    budget=12*(.5+w.characters[cid].effective("MANA_OUT")/100)*(2.1 if size==9 else 1.5)
    for target in victims:m.fusion.hit(w,s,cid,target,max(1,round(budget/max(1,len(victims)))))
    return bool(victims)
