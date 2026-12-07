"""Experimental action compatibility, not the canonical spell-learning or luck runtime.
Only explicitly granted fixture knowledge can use these original test effects.
"""
SPELLS={
 "enchant":{"name":"附魔","ticks":12,"mana":8,"focus":25,"hands":False},
 "ward":{"name":"護持","ticks":8,"mana":6,"focus":20,"hands":False},
 "disrupt":{"name":"干擾","ticks":10,"mana":10,"focus":35,"hands":True}}
LIMIT=3
def init(s):
    return s.setdefault("magic",{"known":{},"queue":{},"casting":{},"effects":{},"notice":{}})
def capacity(c):return 25+.65*c.effective("FOC")+.10*c.effective("MANA_CTL")
def physical_focus(s,cid):
    return 30 if cid in s["pending"] or cid in s.get("special_attempt",{}) else 15 if s["tick"]<s["ready"].get(cid,0) else 10 if s["tick"]<s["guard"].get(cid,0) else 0
def allow_physical(w,s,cid,verb):
    m=init(s);cast=m["casting"].get(cid)
    if not cast:return True
    spec=SPELLS[cast["spell"]]
    load=30 if verb in ("hunt_strike","hunt_heavy") else 10
    return not spec["hands"] and spec["focus"]+load<=capacity(w.characters[cid])
def allow_move(w,s,cid,sprint=False):
    cast=init(s)["casting"].get(cid)
    return not cast or SPELLS[cast["spell"]]["focus"]+(25 if sprint else 10)<=capacity(w.characters[cid])
def submit(w,s,cid,spell):
    m=init(s)
    if spell not in SPELLS or spell not in m["known"].get(cid,[]) or cid not in s["positions"] or w.characters[cid].hp<=0:return False
    q=m["queue"].setdefault(cid,[])
    if len(q)>=LIMIT:return False
    q.append(spell);return True
def interrupted(s,cid):
    m=init(s)
    if m["casting"].pop(cid,None):m["notice"][cid]="詠唱中斷"
    m["queue"].pop(cid,None)
def on_hit(s,cid):
    e=init(s)["effects"].get(cid,{})
    if e.pop("enchant",None) is not None:return 1.35
    return 1.0
def ward(s,cid):
    e=init(s)["effects"].get(cid,{})
    if e.get("ward",0)>s["tick"]:
        e.pop("ward",None);return .5
    return 1.0
def tick(w,s):
    m=init(s);t=s["tick"]
    for cid,c in w.characters.items():
        if cid not in s["positions"] or c.hp<=0:
            interrupted(s,cid);continue
        e=m["effects"].setdefault(cid,{})
        for k,v in list(e.items()):
            if t>=v:e.pop(k)
        cast=m["casting"].get(cid)
        if cast and t>=cast["due"]:
            spell=cast["spell"];m["casting"].pop(cid)
            if spell=="enchant":e["enchant"]=t+100
            elif spell=="ward":e["ward"]=t+60
            elif spell=="disrupt":
                if s["swing"] and s["beast"] is not None and sum(abs(a-b) for a,b in zip(s["positions"][cid],s["beast"]))<=5:
                    s["swing"]["due"]+=4
            m["notice"][cid]=SPELLS[spell]["name"]+"完成"
        q=m["queue"].get(cid,[])
        if cid in m["casting"] or not q:continue
        spell=q[0];spec=SPELLS[spell]
        if spec["focus"]+physical_focus(s,cid)>capacity(c) or (spec["hands"] and physical_focus(s,cid)>0):continue
        if c.mana<spec["mana"]:
            m["queue"].pop(cid,None);m["notice"][cid]="魔力不足";continue
        q.pop(0);c.mana-=spec["mana"]
        m["casting"][cid]={"spell":spell,"due":t+spec["ticks"]}
        m["notice"][cid]=SPEC_LABEL(spell)+"詠唱中"
def SPEC_LABEL(spell):return SPELLS[spell]["name"]
