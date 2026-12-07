"""Read-only visual payloads and bounded transient presentation events."""
import magic_ring
def emit(s,kind,cid,**data):
    if not s.get("lab_training"):return
    if kind in ("perfect_guard","perfect_dodge","backstab","interrupt_hit","enchanted_hit","arrow_hit","concealed_hit") or (kind in ("magic","area_cast") and data.get("ok")):
        import special_commitment
        special_commitment.credit(s,cid,"magic_success" if kind in ("magic","area_cast") else kind)
    events=s.setdefault("visual_events",[])
    s["visual_serial"]=s.get("visual_serial",0)+1
    events.append(dict(kind=kind,actor=cid,tick=s["tick"],serial=s["visual_serial"],**data))
    del events[:-32]
def view(s):return [e for e in s.get("visual_events",[]) if s["tick"]-e["tick"]<8]
def casting(s,cid):
    import parallel_magic as m
    cast=m.init(s)["casting"].get(cid)
    if not cast:return None
    spell=cast["spell"]
    if "research_nodes" in cast:nodes=cast["research_nodes"]
    elif "fusion" in cast:nodes=m.fusion.RECIPES[spell]["nodes"]
    elif "linked" in cast:
        nodes=list(dict.fromkeys(n for k in cast["linked"] for n in m.variant(s,cid,k)["used"]))
    elif spell in m.composition.RECIPES:nodes=m.variant(s,cid,spell)["used"]
    else:nodes=[spell]
    rings=[dict(magic_ring.layout(nodes[i:i+12])) for i in range(0,len(nodes),12)]
    duration=cast.get("duration",m.SPELLS.get(spell,{}).get("ticks",10))
    return dict(cast,rings=rings,start=cast.get("start",cast["due"]-duration),name=m.fusion.RECIPES.get(spell,m.SPELLS.get(spell,{})).get("name",spell))

def spell_cells(w,s,cid,spell):
    import parallel_magic as m
    if cid not in s["positions"]:return []
    if spell in ("mist","ice_floor","fire_fan"):cells=m.fusion.zone_cells(w,s,cid)
    elif spell=="frost_lance":cells=m.ray_cells(w,s,cid,4)
    elif spell in ("ember","frost"):
        v=m.variant(s,cid,spell)
        cells=m.ray_cells(w,s,cid,1 if v["mode"]=="field" else v["range"]) if v and v["valid"] else []
    elif spell=="disrupt":
        v=m.variant(s,cid,spell);r=v["metrics"]["range"] if v and v["valid"] else 0
        import spatial_combat as sc
        x,y=s["positions"][cid]
        cells=[(x+dx,y+dy) for dx in range(-r,r+1) for dy in range(-r,r+1) if abs(dx)+abs(dy)<=r and sc.legal((x+dx,y+dy),set(),sc.dimensions(s))]
    else:cells=[]
    return [list(p) for p in sorted(cells)]
def previews(w,s):
    import spatial_combat as sc,parallel_magic as m
    rows=[]
    for cid,p in s["pending"].items():
        if cid in s["positions"]:rows.append({"actor":cid,"kind":"physical","due":p["due"],"cells":[list(q) for q in sorted(sc.pending_cells(w,s,cid,p))]})
    for cid,c in m.init(s)["casting"].items():
        cells=set(map(tuple,c["circle_cells"])) if c.get("area") else {tuple(p) for spell in c.get("linked",[c["spell"]]) for p in spell_cells(w,s,cid,spell)}
        if cells:rows.append({"actor":cid,"kind":"magic","due":c["due"],"cells":[list(q) for q in sorted(cells)]})
    return rows
