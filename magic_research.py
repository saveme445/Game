"""Bounded composition discovery: the engine compiles, AI may describe or select.
No executable model output. A canonical signature is independent of slot order;
the ring's order remains visible, but arbitrary wiring is not implemented."""
from collections import Counter
import hashlib,json
import magic_ring
import magic_fusion as fusion

MODIFIERS={
 "frost_lance":{"amplify":"power","feedback":"duration"},
 "mist":{"feedback":"duration"},
 "fire_fan":{"amplify":"power","compress":"power"},
 "ice_floor":{"feedback":"duration"},
 "counter_shell":{"feedback":"duration"}}
def catalog(known):
    import magic_physics as p,magic_composition as c
    return [{"id":k,"name":v["name"],"detail":v["detail"]} for k,v in {**p.PRIMITIVES,**c.NEW}.items() if k in known]
def compile_nodes(nodes,known):
    if not isinstance(nodes,list):return {"status":"invalid","reason":"請選擇1至12個基礎術式","candidates":[]}
    try:ring=magic_ring.layout(nodes)
    except ValueError:return {"status":"invalid","reason":"每層限1至12個基礎術式","candidates":[]}
    if not set(nodes)<=set(known):return {"status":"invalid","reason":"尚未掌握所有術式","candidates":[]}
    chosen=Counter(nodes);candidates=[]
    for key,spec in fusion.RECIPES.items():
        req=Counter(spec["nodes"])
        if req-chosen:continue
        extra=chosen-req;mods=MODIFIERS[key]
        if any(k not in mods or v>2 for k,v in extra.items()):continue
        power=sum(v for k,v in extra.items() if mods[k]=="power")
        duration=sum(v for k,v in extra.items() if mods[k]=="duration")
        count=sum(extra.values())
        signature=hashlib.sha256(json.dumps([key,sorted(chosen.items())]).encode()).hexdigest()[:20]
        candidates.append({"id":signature,"recipe":key,"name":spec["name"]+("・重構" if count else ""),"nodes":list(nodes),
            "mana":spec["mana"]+sum(v*(2 if mods[k]=="power" else 1) for k,v in extra.items()),
            "ticks":spec["ticks"]+2*count,"focus":spec["focus"]+3*count,"hands":spec["hands"],
            "power":power,"duration":duration,"detail":spec["detail"]+("；增幅提高傷害預算，回饋延長作用。" if count else ""),"ring":ring})
    return {"status":"ready" if candidates else "unresolved","reason":"已通過候選效果編譯" if candidates else "尚無支援全部節點的作用模型；不忽略多餘節點，也不虛構可施展效果。",
            "candidates":candidates,"ring":ring}
def select(review,proposal):
    if not isinstance(proposal,dict) or set(proposal)!={"candidate","name","story"}:return None
    if not all(isinstance(proposal[k],str) for k in proposal) or not 1<=len(proposal["name"])<=40 or len(proposal["story"])>280:return None
    row=next((x for x in review.get("candidates",[]) if x["id"]==proposal["candidate"]),None)
    if not row:return None
    return dict(row,display_name=proposal["name"],story=proposal["story"])
def default_selection(review):
    if not review.get("candidates"):return None
    row=review["candidates"][0]
    return dict(row,display_name=row["name"],story=row["detail"])
def schema():
    return {"type":"object","properties":{"candidate":{"type":"string"},"name":{"type":"string"},"story":{"type":"string"}},"required":["candidate","name","story"],"additionalProperties":False}
def public_data():
    return {"recipes":fusion.RECIPES,"modifiers":MODIFIERS}
