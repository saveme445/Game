"""Experimental action compatibility, not the canonical spell-learning or luck runtime.
Only explicitly granted fixture knowledge can use these original test effects.
"""
import magic_physics as physics
import magic_composition as composition
import magic_fusion as fusion
import combat_presentation as presentation
SPELLS={
 "enchant":{"name":"附魔","ticks":12,"mana":8,"focus":25,"hands":False},
 "ward":{"name":"防護屏障","ticks":8,"mana":6,"focus":20,"hands":False},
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
    return v["metrics"]["mana"]
def stamina_price(s,spec):
    # Experimental laboratory price. Real spell tiers/materials remain separate.
    return max(1,(spec["ticks"]+4)//5 + int(spec["hands"])) if s.get("lab_price_v2") else 0

def pay_cast(s,c,spec,mana):
    stamina=stamina_price(s,spec)
    if c.mana<mana or c.stamina<stamina:return False
    c.mana-=mana;c.stamina-=stamina
    return True

def init(s):
    return s.setdefault("magic",{"known":{},"queue":{},"casting":{},"effects":{},"notice":{}})
def combo_submit(w,s,cid,spells):
    # Coordinated two-cast sequences, not simultaneous or fused magic.
    if not isinstance(spells,list) or len(spells)!=2 or any(not isinstance(x,str) or x not in composition.RECIPES for x in spells) or spells[0]==spells[1]:return False
    m=init(s);c=w.characters[cid]
    if cid not in s["positions"] or c.hp<=0 or w.current_activity(cid)!="awake" or m["queue"].get(cid) or cid in m["casting"]:return False
    if not all(knows(s,cid,x) for x in spells) or c.mana<sum(cost(s,cid,x) for x in spells) or c.stamina<sum(stamina_price(s,SPELLS[x]) for x in spells):return False
    m["queue"][cid]=list(spells)
    m["notice"][cid]="已安排雙術式連攜；依序詠唱"
    return True
def link_profile(s,cid,spells):
    if not isinstance(spells,list) or len(spells)!=2 or any(not isinstance(x,str) or x not in composition.RECIPES for x in spells) or spells[0]==spells[1]:return None
    if "magic_circle" not in init(s)["known"].get(cid,[]) or not all(knows(s,cid,x) for x in spells):return None
    specs=[SPELLS[x] for x in spells]
    return {"mana":sum(cost(s,cid,x) for x in spells)+2,"ticks":(max(x["ticks"] for x in specs)+4)*(3 if s.get("long_magic") else 1),
            "focus":sum(x["focus"] for x in specs)+5,"hands":any(x["hands"] for x in specs)}
def link_submit(w,s,cid,spells):
    # A shared control circuit with two output modules. Not a new physical reaction.
    m=init(s);c=w.characters[cid];spec=link_profile(s,cid,spells)
    if not spec or cid not in s["positions"] or c.hp<=0 or w.current_activity(cid)!="awake" or m["queue"].get(cid) or cid in m["casting"]:return False
    if c.mana<spec["mana"] or spec["focus"]+physical_focus(s,cid)>effective_capacity(w,s,cid) or (spec["hands"] and physical_focus(s,cid)>0):return False
    if not pay_cast(s,c,spec,spec["mana"]):return False
    m["casting"][cid]={"spell":spells[0],"linked":list(spells),"due":s["tick"]+spec["ticks"], "start":s["tick"],"duration":spec["ticks"],"focus":spec["focus"],"hands":spec["hands"]}
    m["notice"][cid]="雙輸出魔法陣詠唱中"
    return True
def fusion_submit(w,s,cid,key):
    spec=fusion.profile(s,cid,key);m=init(s);c=w.characters[cid]
    if spec and s.get("long_magic"):spec=dict(spec,ticks=spec["ticks"]*3)
    if not spec or cid not in s["positions"] or c.hp<=0 or w.current_activity(cid)!="awake" or m["queue"].get(cid) or cid in m["casting"]:return False
    if c.mana<spec["mana"] or spec["focus"]+physical_focus(s,cid)>effective_capacity(w,s,cid) or (spec["hands"] and physical_focus(s,cid)>0):return False
    if not pay_cast(s,c,spec,spec["mana"]):return False
    m["casting"][cid]={"spell":key,"fusion":key,"due":s["tick"]+spec["ticks"], "start":s["tick"],"duration":spec["ticks"],"focus":spec["focus"],"hands":spec["hands"]}
    m["notice"][cid]=spec["name"]+"詠唱中"
    return True
def research_submit(w,s,cid,nodes,signature):
    import magic_research as research
    review=research.compile_nodes(nodes,init(s)["known"].get(cid,[]))
    spec=next((x for x in review["candidates"] if x["id"]==signature),None)
    if not spec:return False
    if s.get("long_magic"):spec=dict(spec,ticks=spec["ticks"]*3)
    m=init(s);c=w.characters[cid]
    if cid not in s["positions"] or c.hp<=0 or w.current_activity(cid)!="awake" or m["queue"].get(cid) or cid in m["casting"]:return False
    if c.mana<spec["mana"] or spec["focus"]+physical_focus(s,cid)>effective_capacity(w,s,cid) or (spec["hands"] and physical_focus(s,cid)>0):return False
    if not pay_cast(s,c,spec,spec["mana"]):return False
    m["casting"][cid]={"spell":spec["recipe"],"fusion":spec["recipe"],"research_nodes":list(nodes),"signature":signature,"due":s["tick"]+spec["ticks"], "start":s["tick"],"duration":spec["ticks"],"focus":spec["focus"],"hands":spec["hands"]}
    m["notice"][cid]=spec["name"]+"詠唱中"
    return True
def cast_spec(cast):
    return cast if "linked" in cast or "fusion" in cast or "cast_mode" in cast else SPELLS[cast["spell"]]
def combo_view(s,cid):
    return [{"id":k,"name":SPELLS[k]["name"],"mana":cost(s,cid,k)} for k in composition.RECIPES if knows(s,cid,k)]
def capacity(c):return 25+.65*c.effective("FOC")+.10*c.effective("MANA_CTL")
def active_effect(s,cid,key):
    return init(s)["effects"].get(cid,{}).get(key,0)>s["tick"]
def effective_capacity(w,s,cid):
    if __import__("beast_magic").active(s,cid,"silence"):return 0
    bonus=8 if cid=="a" and s.get("lab_talent")=="concentration" else 0
    return bonus+capacity(w.characters[cid])+(init(s).get("effect_values",{}).get(cid,{}).get("focus",15*init(s).get("strength",{}).get(cid,{}).get("focus",1)) if active_effect(s,cid,"focus") else 0)
def physical_focus(s,cid):
    return 30 if cid in s["pending"] or cid in s.get("special_attempt",{}) else 15 if s["tick"]<s["ready"].get(cid,0) else 10 if s["tick"]<s["guard"].get(cid,0) else 0
def allow_physical(w,s,cid,verb):
    m=init(s);cast=m["casting"].get(cid)
    if not cast:return True
    spec=cast_spec(cast)
    load=30 if verb not in ("guard","hunt_evade") else 10
    return not spec["hands"] and spec["focus"]+load<=effective_capacity(w,s,cid)
def allow_move(w,s,cid,sprint=False):
    cast=init(s)["casting"].get(cid)
    return not cast or (not cast.get("anchor") and cast_spec(cast)["focus"]+(25 if sprint else 10)<=effective_capacity(w,s,cid))
def submit(w,s,cid,spell):
    m=init(s)
    if spell not in SPELLS or not knows(s,cid,spell) or cid not in s["positions"] or w.characters[cid].hp<=0:return False
    q=m["queue"].setdefault(cid,[])
    if w.current_activity(cid)!="awake" or len(q)>=LIMIT:return False
    q.append(spell);return True
def interrupted(s,cid):
    m=init(s)
    if m["casting"].pop(cid,None):
        m["notice"][cid]="詠唱中斷"
        presentation.emit(s,"interrupt",cid,origin=s["positions"].get(cid))
    m["queue"].pop(cid,None)
def on_hit(s,cid):
    e=init(s)["effects"].get(cid,{})
    if e.pop("enchant",0)>s["tick"]:return 1+init(s).get("effect_values",{}).get(cid,{}).get("enchant",.35*init(s).get("strength",{}).get(cid,{}).get("enchant",1))
    return 1.0
def ward(s,cid):
    e=init(s)["effects"].get(cid,{})
    if e.get("ward",0)>s["tick"]:
        e.pop("ward",None);e.pop("counter_shell",None);return 1-init(s).get("effect_values",{}).get(cid,{}).get("ward",.5*init(s).get("strength",{}).get(cid,{}).get("ward",1))
    return 1.0
def ray_cells(w,s,cid,reach):
    import spatial_combat as sc
    x,y=s["positions"][cid];dx,dy=s["facing"].get(cid,[1,0]);blocked=sc.terrain(w)
    cells=[]
    for i in range(1,reach+1):
        p=(x+i*dx,y+i*dy)
        if not sc.legal(p,blocked,sc.dimensions(s)) or fusion.active(s,p,"mist"):break
        cells.append(p)
    return cells
def resolve_ray(w,s,cid,spell,scale=1):
    import spatial_combat as sc
    import combat_core
    spec=SPELLS[spell];t=s["tick"];x,y=s["positions"][cid];dx,dy=s["facing"].get(cid,[1,0])
    v=variant(s,cid,spell)
    if not v or not v["valid"]:return False
    if v["mode"]=="field":return physics.place_composite_field(w,s,cid,v["field"])
    blocked=sc.terrain(w);h=w.settlement["hunt"];target=None
    for p in ray_cells(w,s,cid,v["range"]):
        if sc.beast_present(w) and h["beast_hp"]>0 and s["beast"] is not None and tuple(s["beast"])==p:target="beast";break
        target=next((other for other,pos in s["positions"].items() if other!=cid and w.characters[other].hp>0 and tuple(pos)==p),None)
        if target:break
    if target is None:return False
    base=v["damage"] if spell=="ember" else v["metrics"]["damage"]
    power=max(1,round(base*(.5+w.characters[cid].effective("MANA_OUT")/100)*scale))
    if s.get("twenty",{}).get("world_raid"):
        q=s["beast"] if target=="beast" else s["positions"][target]
        power=__import__("damage_falloff").radial(power,s["positions"][cid],q,v["range"])
        if not power:return False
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
    if spell=="frost" and "phase_change" in v["used"]:s["move_ready"][target]=max(s["move_ready"].get(target,0),t+v["metrics"]["slow"])
    return True
def resolve_one(w,s,cid,spell,scale=1):
    m=init(s);t=s["tick"];c=w.characters[cid];e=m["effects"].setdefault(cid,{})
    hit=True
    v=variant(s,cid,spell)
    strength=v["strength"] if v else 1
    values=v["metrics"] if v else {}
    actual=m.setdefault("effect_values",{}).setdefault(cid,{})
    if not knows(s,cid,spell):return False
    m.setdefault("strength",{}).setdefault(cid,{})[spell]=strength
    if spell in physics.PRIMITIVES:hit=physics.cast_primitive(w,s,cid,spell)
    elif spell in composition.NEW:hit=composition.cast_node(w,s,cid,spell)
    elif spell=="enchant":
        if "trigger" in v["used"]:
            e["enchant"]=t+values["duration"];actual["enchant"]=values["bonus"]
        else:
            # No release circuit: retain a visible field, not bonus damage.
            hit=physics.cast_primitive(w,s,cid,"fire_source")
    elif spell=="ward":
        e["ward"]=t+values["duration"];actual["ward"]=values["reduction"]
    elif spell=="disrupt":
        import spatial_combat as sc
        hit=False
        if s["swing"] and s["beast"] is not None and sc.beast_present(w) and sc.distance(s["positions"][cid],s["beast"])<=values["range"]:
            s["swing"]["due"]+=values["delay"];hit=True
        else:
            # A sensed, currently casting actor is a compatible interference target.
            if "sense" in v["used"]:
                choices=[other for other in m["casting"] if other!=cid and other in s["positions"] and sc.distance(s["positions"][cid],s["positions"][other])<=values["range"]]
                if choices:
                    target=min(choices,key=lambda other:(sc.distance(s["positions"][cid],s["positions"][other]),other))
                    m["casting"][target]["due"]+=values["delay"];hit=True
    elif spell in ("ember","frost"):
        hit=resolve_ray(w,s,cid,spell,scale)
        if not hit:m["notice"][cid]=SPELLS[spell]["name"]+"落空"
    elif spell=="mend":
        # Repair without sensing is less precise; no free full healing.
        c.hp=min(c.max_hp,c.hp+values["heal"])
    elif spell=="vigor":c.stamina=min(c.max_stamina,c.stamina+values["restore"])
    elif spell=="stride":
        # Without directional force, a breeze is a field rather than a speed buff.
        if "impulse" in v["used"]:e["stride"]=t+values["duration"]
        else:hit=physics.cast_primitive(w,s,cid,"gas_flow")
    elif spell=="focus":
        e["focus"]=t+values["duration"];actual["focus"]=values["bonus"]
    m["notice"][cid]=SPELLS[spell]["name"]+("（重構）" if v and not v["full"] else "")+("完成" if hit else "未形成有效術式")
    if s.get("chapter_scene"):
        from skill_model import practice_gain
        key="spell_"+spell
        c.skills[key]=min(100,c.skills.get(key,0)+practice_gain(c,key,SPELLS[spell]["ticks"]/10/60))
        w.life_events.append({"type":"spell_cast","actor":cid,"spell":spell,"minute":w.minute})
    return hit
def tick(w,s):
    m=init(s);t=s["tick"];physics.tick_fields(s);composition.tick(s);fusion.expire(s)
    order=list(w.characters.items())
    if s.get("duel"):order.sort(key=lambda item:item[0],reverse=bool(t%2))
    for cid,c in order:
        if cid not in s["positions"] or c.hp<=0 or w.current_activity(cid)!="awake":
            interrupted(s,cid);continue
        e=m["effects"].setdefault(cid,{})
        for k,v in list(e.items()):
            if t>=v:e.pop(k)
        cast=m["casting"].get(cid)
        if cast and cast.get("anchor"):
            import cast_modes
            if list(s["positions"][cid])!=cast["anchor"] or cast_modes.footprint(w,s,cid,cast.get("circle_size",5)) is None:
                interrupted(s,cid);continue
        if cast and t>=cast["due"]:
            m["casting"].pop(cid)
            if "fusion" in cast:
                key=cast["fusion"]
                release_cells=presentation.spell_cells(w,s,cid,key)
                if cast.get("area"):
                    import cast_modes
                    release_cells=cast["circle_cells"];ok=cast_modes.resolve_area(w,s,cid,cast)
                    presentation.emit(s,"area_cast",cid,origin=list(s["positions"][cid]),spell=key,size=cast["circle_size"],cells=release_cells,ok=ok)
                    if ok and cast.get("commit_name"):presentation.emit(s,"commit_hit",cid,origin=list(s["positions"][cid]),name=cast["commit_name"])
                elif "research_nodes" in cast:
                    import magic_research as research
                    review=research.compile_nodes(cast["research_nodes"],m["known"].get(cid,[]))
                    spec=next((x for x in review["candidates"] if x["id"]==cast["signature"] and x["recipe"]==key),None)
                    ok=bool(spec and fusion.resolve(w,s,cid,key,spec["power"],spec["duration"]))
                else:ok=fusion.resolve(w,s,cid,key)
                if not cast.get("area"):presentation.emit(s,"magic",cid,spell=key,origin=list(s["positions"][cid]),facing=s["facing"].get(cid,[1,0]),ok=ok,cells=release_cells)
                m["notice"][cid]=fusion.RECIPES[key]["name"]+("完成" if ok else "未形成有效術式")
                if ok and s.get("chapter_scene"):w.life_events.append({"type":"fusion_cast","actor":cid,"spell":key,"minute":w.minute})
                continue
            spells=cast.get("linked",[cast["spell"]])
            outcomes=[]
            for spell in spells:
                if c.hp<=0 or cid not in s["positions"]:break
                release_cells=presentation.spell_cells(w,s,cid,spell) if s.get("lab_training") else []
                outcomes.append(resolve_one(w,s,cid,spell,cast.get("charge_scale",1)))
                presentation.emit(s,"magic",cid,spell=spell,origin=list(s["positions"][cid]),facing=s["facing"].get(cid,[1,0]),ok=outcomes[-1],cells=release_cells)
            if "linked" in cast:
                m["notice"][cid]="雙輸出結算 "+str(sum(outcomes))+"/"+str(len(spells))
        q=m["queue"].get(cid,[])
        if cid in m["casting"] or not q:continue
        spell=q[0];spec=dict(SPELLS[spell])
        if s.get("long_magic"):spec["ticks"]*=3
        if not knows(s,cid,spell):q.pop(0);m["notice"][cid]="缺少必要術式知識";continue
        if spec["focus"]+physical_focus(s,cid)>effective_capacity(w,s,cid) or (spec["hands"] and physical_focus(s,cid)>0):continue
        mana=cost(s,cid,spell)
        if c.mana<mana:
            m["queue"].pop(cid,None);m["notice"][cid]="魔力不足";continue
        if not pay_cast(s,c,spec,mana):
            q.pop(0);m["notice"][cid]="體力不足";continue
        q.pop(0)
        m["casting"][cid]={"spell":spell,"due":t+spec["ticks"], "start":t,"duration":spec["ticks"]}
        m["notice"][cid]=SPEC_LABEL(spell)+"詠唱中"
def SPEC_LABEL(spell):return SPELLS[spell]["name"]
