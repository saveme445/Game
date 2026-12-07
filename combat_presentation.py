"""Read-only visual payloads and bounded transient presentation events."""
import magic_ring
def emit(s,kind,cid,**data):
    if not s.get("lab_training"):return
    events=s.setdefault("visual_events",[])
    events.append(dict(kind=kind,actor=cid,tick=s["tick"],**data))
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
