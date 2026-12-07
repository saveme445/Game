"""Lab-only cast mode and independent local circle footprint; no free resource gains."""
import math
import parallel_magic as m
import combat_presentation as fx
MODES=("normal","quick","silent")
SILENT={"ward","stride"}
def options(w,s,cid,spell,mode="normal",size=1):
    if not s.get("lab_training") or spell not in m.composition.RECIPES or mode not in MODES or type(size) is not int or size not in (1,5):return None
    v=m.variant(s,cid,spell)
    if not v or not v["valid"]:return None
    c=w.characters[cid];spec=dict(m.SPELLS[spell]);mana=m.cost(s,cid,spell)
    if mode!="normal":
        if not v["full"] or c.effective("MANA_CTL")<45:return None
        if mode=="silent" and (spell not in SILENT or size!=1):return None
        spec["ticks"]=0 if mode=="silent" else max(1,math.ceil(spec["ticks"]*.6))
        spec["focus"]+=15 if mode=="silent" else 8
        mana=math.ceil(mana*(1.75 if mode=="silent" else 1.35))
    if size==5:
        spec["ticks"]+=6;spec["focus"]+=4;mana+=4
    return dict(spec,mana=mana,mode=mode,size=size)
def footprint(w,s,cid):
    import spatial_combat as sc
    x,y=s["positions"][cid];blocked=sc.terrain(w)
    cells=[(x+dx,y+dy) for dy in range(-2,3) for dx in range(-2,3)]
    return [list(p) for p in cells] if all(sc.legal(p,blocked,sc.dimensions(s)) for p in cells) else None
def submit(w,s,cid,spell,mode,size):
    if not isinstance(spell,str) or cid not in s["positions"] or w.characters[cid].hp<=0 or w.current_activity(cid)!="awake":return False
    spec=options(w,s,cid,spell,mode,size)
    if not spec:return False
    state=m.init(s);c=w.characters[cid];t=s["tick"]
    if cid in state["casting"] or state["queue"].get(cid) or t<state.get("mode_ready",{}).get(cid,0):return False
    if spec["focus"]+m.physical_focus(s,cid)>m.effective_capacity(w,s,cid) or (spec["hands"] and m.physical_focus(s,cid)>0):return False
    cells=footprint(w,s,cid) if size==5 else []
    if size==5 and cells is None:return False
    # Faster release still consumes at least original stamina plus a surcharge.
    stamina=max(m.stamina_price(s,m.SPELLS[spell]),m.stamina_price(s,spec))+(2 if mode!="normal" else 0)+(2 if size==5 else 0)
    if c.mana<spec["mana"] or c.stamina<stamina:return False
    c.mana-=spec["mana"];c.stamina-=stamina
    state.setdefault("mode_ready",{})[cid]=t+max(12,spec["ticks"])
    if mode=="silent":
        fx.emit(s,"silent_cast",cid,origin=list(s["positions"][cid]),spell=spell)
        ok=m.resolve_one(w,s,cid,spell);fx.emit(s,"magic",cid,spell=spell,origin=list(s["positions"][cid]),facing=s["facing"].get(cid,[1,0]),ok=ok,cells=fx.spell_cells(w,s,cid,spell));return True
    state["casting"][cid]={"spell":spell,"start":t,"due":t+spec["ticks"],"duration":spec["ticks"],"focus":spec["focus"],"hands":spec["hands"],"cast_mode":mode,"circle_size":size,"circle_cells":cells,"anchor":list(s["positions"][cid]) if size==5 else None}
    state["notice"][cid]=m.SPEC_LABEL(spell)+"｜"+("5×5 陣" if size==5 else "速攻" if mode=="quick" else "詠唱")
    return True
