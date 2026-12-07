"""Experimental action compatibility, not the canonical spell-learning or luck runtime.
Only explicitly granted fixture knowledge can use these original test effects.
"""
import magic_physics as physics
import magic_composition as composition
SPELLS={
 "enchant":{"name":"附魔","ticks":12,"mana":8,"focus":25,"hands":False},
 "ward":{"name":"護持","ticks":8,"mana":6,"focus":20,"hands":False},
 "disrupt":{"name":"干擾","ticks":10,"mana":10,"focus":35,"hands":True},
 "ember":{"name":"火矢","ticks":9,"mana":9,"focus":32,"hands":True,"range":5,"damage":12},
 "frost":{"name":"霜縛","ticks":11,"mana":11,"focus":33,"hands":True,"range":4,"damage":5},
 "mend":{"name":"微光治癒","ticks":14,"mana":12,"focus":30,"hands":False},
 "vigor":{"name":"回息","ticks":9,"mana":9,"focus":22,"hands":False},
 "stride":{"name":"輕風步","ticks":8,"mana":8,"focus":22,"hands":False},
 "focus":{"name":"凝神","ticks":10,"mana":10,"focus":20,"hands":False}}
SPELLS.update(physics.PRIMITIVES)
SPELLS.update(composition.NEW)
LIMIT=3
def knows(s,cid,spell):
    known=init(s)["known"].get(cid,[])
    return spell in known and (spell not in composition.RECIPES or composition.plan(spell,known)["valid"])
def variant(s,cid,spell):
    return composition.plan(spell,init(s)["known"].get(cid,[])) if spell in composition.RECIPES else None
def cost(s,cid,spell):
    spec=SPELLS[spell];v=variant(s,cid,spell)
    if v is None:return spec["mana"]
    if spell=="ember":return physics.recipe_cost(v["used"])
    return max(1,round(spec["mana"]*v["strength"]))
def init(s):
    return s.setdefault("magic",{"known":{},"queue":{},"casting":{},"effects":{},"notice":{}})
def capacity(c):return 25+.65*c.effective("FOC")+.10*c.effective("MANA_CTL")
def active_effect(s,cid,key):
    return init(s)["effects"].get(cid,{}).get(key,0)>s["tick"]
def effective_capacity(w,s,cid):
    return capacity(w.characters[cid])+(15*init(s).get("strength",{}).get(cid,{}).get("focus",1) if active_effect(s,cid,"focus") else 0)
def physical_focus(s,cid):
    return 30 if cid in s["pending"] or cid in s.get("special_attempt",{}) else 15 if s["tick"]<s["ready"].get(cid,0) else 10 if s["tick"]<s["guard"].get(cid,0) else 0
def allow_physical(w,s,cid,verb):
    m=init(s);cast=m["casting"].get(cid)
    if not cast:return True
    spec=SPELLS[cast["spell"]]
    load=30 if verb not in ("guard","hunt_evade") else 10
    return not spec["hands"] and spec["focus"]+load<=effective_capacity(w,s,cid)
def allow_move(w,s,cid,sprint=False):
    cast=init(s)["casting"].get(cid)
    return not cast or SPELLS[cast["spell"]]["focus"]+(25 if sprint else 10)<=effective_capacity(w,s,cid)
def submit(w,s,cid,spell):
    m=init(s)
    if spell not in SPELLS or not knows(s,cid,spell) or cid not in s["positions"] or w.characters[cid].hp<=0:return False
    q=m["queue"].setdefault(cid,[])
    if w.current_activity(cid)!="awake" or len(q)>=LIMIT:return False
    q.append(spell);return True
def interrupted(s,cid):
    m=init(s)
    if m["casting"].pop(cid,None):m["notice"][cid]="詠唱中斷"
    m["queue"].pop(cid,None)
def on_hit(s,cid):
    e=init(s)["effects"].get(cid,{})
    if e.pop("enchant",None) is not None:return 1+.35*init(s).get("strength",{}).get(cid,{}).get("enchant",1)
    return 1.0
def ward(s,cid):
    e=init(s)["effects"].get(cid,{})
    if e.get("ward",0)>s["tick"]:
        e.pop("ward",None);return 1-.5*init(s).get("strength",{}).get(cid,{}).get("ward",1)
    return 1.0
def resolve_ray(w,s,cid,spell):
    import spatial_combat as sc
    import combat_core
    spec=SPELLS[spell];t=s["tick"];x,y=s["positions"][cid];dx,dy=s["facing"].get(cid,[1,0])
    v=variant(s,cid,spell)
    if not v or not v["valid"]:return False
    if v["mode"]=="field":return physics.place_composite_field(w,s,cid,v["field"])
    blocked=sc.terrain(w);h=w.settlement["hunt"];target=None
    for i in range(1,v["range"]+1):
        p=(x+i*dx,y+i*dy)
        if not sc.legal(p,blocked):break
        if sc.beast_present(w) and h["beast_hp"]>0 and s["beast"] is not None and tuple(s["beast"])==p:target="beast";break
        target=next((other for other,pos in s["positions"].items() if other!=cid and w.characters[other].hp>0 and tuple(pos)==p),None)
        if target:break
    if target is None:return False
    base=v["damage"] if spell=="ember" else max(1,round(spec["damage"]*v["strength"]))
    power=max(1,round(base*(.5+w.characters[cid].effective("MANA_OUT")/100)))
    if target=="beast":
        damage=combat_core.beast_damage(w,h,cid,power,kind="magic_strike")
        sc.flash(s,"beast",f"-{damage}")
        if h["beast_hp"]<=0:
            s["swing"]=None;s["target"]=None;s["locks"].clear()
            for oid in h["beast_drops"]:w.objects[oid]["tile"]=list(s["beast"])
            w.sync()
    else:
        if t<s["dodge"].get(target,0):return False
        sc.human_hit(w,s,cid,target,"normal",1,direct_damage=power)
    if spell=="frost" and "phase_change" in v["used"]:s["move_ready"][target]=max(s["move_ready"].get(target,0),t+max(1,round(14*v["strength"])))
    return True
def tick(w,s):
    m=init(s);t=s["tick"];physics.tick_fields(s);composition.tick(s)
    for cid,c in w.characters.items():
        if cid not in s["positions"] or c.hp<=0 or w.current_activity(cid)!="awake":
            interrupted(s,cid);continue
        e=m["effects"].setdefault(cid,{})
        for k,v in list(e.items()):
            if t>=v:e.pop(k)
        cast=m["casting"].get(cid)
        if cast and t>=cast["due"]:
            spell=cast["spell"];m["casting"].pop(cid)
            hit=True
            v=variant(s,cid,spell)
            strength=v["strength"] if v else 1
            if v and not v["valid"]:m["notice"][cid]="術式已失效";continue
            m.setdefault("strength",{}).setdefault(cid,{})[spell]=strength
            if spell in physics.PRIMITIVES:hit=physics.cast_primitive(w,s,cid,spell)
            elif spell in composition.NEW:hit=composition.cast_node(w,s,cid,spell)
            elif spell=="enchant":
                if "trigger" in v["used"]:e["enchant"]=t+max(1,round(100*strength))
                else:
                    # No release circuit: retain a visible field, not bonus damage.
                    hit=physics.cast_primitive(w,s,cid,"fire_source")
            elif spell=="ward":e["ward"]=t+max(1,round(60*strength))
            elif spell=="disrupt":
                if s["swing"] and s["beast"] is not None and sum(abs(a-b) for a,b in zip(s["positions"][cid],s["beast"]))<=5:
                    s["swing"]["due"]+=max(1,round(4*strength))
                else:hit=False
            elif spell in ("ember","frost"):
                hit=resolve_ray(w,s,cid,spell)
                if not hit:m["notice"][cid]=SPELLS[spell]["name"]+"落空"
            elif spell=="mend":
                # Repair without sensing is less precise; no free full healing.
                c.hp=min(100,c.hp+10*strength*(1 if "bio_sense" in v["used"] else .5))
            elif spell=="vigor":c.stamina=min(c.max_stamina,c.stamina+16*strength*(1 if "metabolic" in v["used"] else .5))
            elif spell=="stride":
                # Without directional force, a breeze is a field rather than a speed buff.
                if "impulse" in v["used"]:e["stride"]=t+max(1,round(60*strength))
                else:hit=physics.cast_primitive(w,s,cid,"gas_flow")
            elif spell=="focus":e["focus"]=t+max(1,round(80*strength))
            m["notice"][cid]=SPELLS[spell]["name"]+("（重構）" if v and not v["full"] else "")+("完成" if hit else "未形成有效術式")
            if s.get("chapter_scene"):
                from skill_model import practice_gain
                key="spell_"+spell
                c.skills[key]=min(100,c.skills.get(key,0)+practice_gain(c,key,SPELLS[spell]["ticks"]/10/60))
                w.life_events.append({"type":"spell_cast","actor":cid,"spell":spell,"minute":w.minute})
        q=m["queue"].get(cid,[])
        if cid in m["casting"] or not q:continue
        spell=q[0];spec=SPELLS[spell]
        if not knows(s,cid,spell):q.pop(0);m["notice"][cid]="缺少必要術式知識";continue
        if spec["focus"]+physical_focus(s,cid)>effective_capacity(w,s,cid) or (spec["hands"] and physical_focus(s,cid)>0):continue
        mana=cost(s,cid,spell)
        if c.mana<mana:
            m["queue"].pop(cid,None);m["notice"][cid]="魔力不足";continue
        q.pop(0);c.mana-=mana
        m["casting"][cid]={"spell":spell,"due":t+spec["ticks"]}
        m["notice"][cid]=SPEC_LABEL(spell)+"詠唱中"
def SPEC_LABEL(spell):return SPELLS[spell]["name"]
