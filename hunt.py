"""Fictional estate persecution, first-night survival, and persistent loss of status.
Scene-level prototype: no authoritative tile pursuit yet."""
from game import HOME,WILD
from daily_life import DAY,interrupt
from skill_model import practice_gain
import random
import manor
import night_world as night
import combat_core as combat
import beast_species as species

def state(w): return (w.settlement or {}).get("hunt")
def enable(w):
    if state(w): return
    m=manor.state(w); hero=m["tenant"]
    prey=[hero]+[cid for cid in ("b",) if cid in w.characters and cid!=hero and w.characters[cid].hp>0]
    warrior=next((cid for cid in ("f","e","c") if cid in w.characters and cid not in prey and cid!=m["steward"]),None)
    start=w.minute//DAY*DAY+18*60
    w.settlement["hunt"]={"start":start,"end":start+11*60,"phase":"announced","prey":prey,"stripped":[],"loot":[],"warrior":warrior,"beast_species":species.RIFT_SCENT,"beast_hp":species.SPECIES[species.RIFT_SCENT]["hp"],"beast_target":None,"evade_until":{},"returned":[],"next_encounter":start+120,"former_names":{},"cargo":[],"cargo_departed":False,"pursuit_resolved":False,"windup":None,"strikes":{},"strike_styles":{},"dawn_result":None,"beast_drops":[]}
    if "b" in prey and "b"!=hero:
        b=w.characters["b"]; b.skills.setdefault("blade",18)
        b.attributes["STR"]=max(b.attributes["STR"],64)
        b.attributes["CON"]=max(b.attributes["CON"],60)
    manor.log(w,"hunt_notice","領主公布狩獵名單。黃昏前，你仍能準備；狩獵到翌日五點結束。")
    if warrior:
        # Existing resident; combat training is real, hidden from other observers.
        c=w.characters[warrior]
        c.skills["blade"]=82
        for k in ("STR","DEX","REF","AGI","PER"): c.attributes[k]=80
        c.identity="寡言的村落戰士"
        c.goals.insert(0,"Move restricted supplies without drawing attention")
def active(w,cid):
    s=state(w)
    return bool(s and s["phase"]=="active" and cid in s["prey"])
def stripped(w,cid): return cid in (state(w) or {}).get("stripped",[])
def view(w,cid):
    s=state(w)
    if not s: return None
    c=w.characters[cid]
    return {"phase":s["phase"],"selected":cid in s["prey"],"status_lost":stripped(w,cid),"dawn":s["end"],
            "dawn_result":s.get("dawn_result") if cid==manor.state(w)["tenant"] else None,
            "beast_name":species.NAME_ZH if c.location==WILD and night.form(w) and s["phase"]=="active" else None,
            "attack_due":s["strikes"].get(cid),
            "danger":c.location==WILD and night.form(w) is not None and s["beast_hp"]>0 and s["phase"]=="active",
            "can_evade":c.stamina>=4 and w.minute>=s["evade_until"].get(cid,0),
            "pursued":active(w,cid) and c.location==WILD and not s["pursuit_resolved"],
            "returned":cid in s["returned"],
            "incoming":bool(s.get("windup") and s["windup"]["target"]==cid and c.location==WILD and c.effective("PER")+.3*c.skills.get("night_survival",0)>25),
            "strike_ready":cid not in s.get("strikes",{}) and w.minute>=w.settlement["attack_at"].get(cid,0)}
def confiscate(w,s):
    # Legacy inventory is carried; reserve two portable meals, treat the rest and account balances as household assets.
    for cid in s["prey"]:
        c=w.characters[cid]
        candidates=[x for x in w.characters if x not in s["prey"] and x!=s["warrior"] and w.characters[x].hp>0]
        if candidates:
            recipient=max(candidates,key=lambda x:(w.characters[x].personality["greed"],x))
            a=w.settlement["accounts"][cid]; b=w.settlement["accounts"][recipient]
            coins,seed=a["coins"],a["seed"]; a["coins"]=a["seed"]=0; b["coins"]+=coins; b["seed"]+=seed
            import storage
            if storage.state(w): count=storage.confiscate(w,cid,recipient)
            else:
                food=[o for o in w.objects.values() if o["owner"]==cid and o["kind"]=="food"][2:]
                for o in food: o["owner"]=recipient
                count=len(food)
            for o in w.objects.values():
                if o["kind"]=="farm_plot" and o.get("farm_owner")==cid: o["farm_owner"]=recipient
            s["loot"].append({"victim":cid,"recipient":recipient,"coins":coins,"seed":seed,"food":count})
        s["former_names"][cid]=c.name
        c.identity="遭剝奪身分的無籍者"
        s["stripped"].append(cid)
    w.sync()
def update(w):
    s=state(w)
    if not s: return
    if s["phase"]=="announced" and w.minute>=s["start"]:
        s["phase"]="active"
        confiscate(w,s)
        for cid in s["prey"]:
            if w.characters[cid].hp>0:
                manor.cancel(w,cid); interrupt(w.daily[cid],w.minute)
                w.characters[cid].location=WILD
        manor.log(w,"hunt_start","狩獵開始。被選中的人遭驅逐，黎明之前無法返回村落。")
    hero=w.characters[manor.state(w)["tenant"]]
    if s.get("dawn_result") is None and hero.hp<=0:
        s["dawn_result"]="dead"
        manor.log(w,"dawn_result","你未能撐過黎明。")
    if s["phase"]=="active" and w.minute>=s["end"]:
        if s.get("dawn_result") is None:
            s["dawn_result"]="survived" if hero.hp>0 else "dead"
            if hero.hp>0: manor.log(w,"dawn_result","你活過了第一夜。傷勢與財產變動仍然保留。")
        s["phase"]="ended"
        s["beast_target"]=None; s["windup"]=None; s["strikes"].clear(); s["strike_styles"].clear()
        manor.log(w,"hunt_end","黎明鐘聲響起。狩獵結束，活著的人可以返回。")
    if s["phase"]=="ended":
        for cid in s["prey"]:
            c=w.characters[cid]
            if c.hp>0 and c.location==HOME and cid not in s["returned"]:
                s["returned"].append(cid); c.identity="隱匿過往的無籍農奴"
                c.name="Ash" if cid==manor.state(w)["tenant"] else "Reed"
                if cid==manor.state(w)["tenant"]:
                    manor.log(w,"hunt_return","你回到村落，原有財產與身分已不復存在。暫時以無籍農奴身分求生。")
def encounter(w):
    s=state(w)
    if not s or s["phase"]!="active": return
    if "spatial" in s:
        # The interactive client drives real-time hits. Do not also apply invisible scene damage.
        if w.minute>=s["start"]+30:s["pursuit_resolved"]=True
        warrior=s["warrior"]
        if night.form(w) and warrior and w.minute>=s["start"]+180 and w.minute<s["start"]+270 and not s["cargo_departed"]:
            c=w.characters[warrior]
            cargo=[o["id"] for o in w.objects.values() if o["kind"]=="food" and o["owner"]==warrior and o["state"]=="carried"][:3]
            if c.hp>0 and c.location in (HOME,WILD) and c.stamina>=5 and cargo:
                s["cargo"]=cargo;s["cargo_departed"]=True;c.location=WILD;c.stamina-=5;interrupt(w.daily[warrior],w.minute)
        return
    if not s["pursuit_resolved"] and w.minute>=s["start"]+30:
        s["pursuit_resolved"]=True
        # A bounded fictional pressure event before the transformation, not spatial pathfinding.
        hunter=w.characters[manor.state(w)["steward"]]
        if hunter.hp>0:
            for cid in s["prey"]:
                c=w.characters[cid]
                if c.hp<=0 or c.location!=WILD: continue
                if s["evade_until"].get(cid,0)>w.minute: continue
                damage=max(1,round(5+.05*hunter.effective("STR")-.05*c.effective("AGI")))
                c.hp=max(0,c.hp-damage)
                w.life_events.append({"type":"hunt_pressure","minute":w.minute,"actor":cid,"damage":damage})
            manor.log(w,"hunt_pressure","追捕仍未結束。荒野也不是安全之地。")
    if not night.form(w): return
    for cid,due in list(s["strikes"].items()):
        if due<=w.minute:
            del s["strikes"][cid]
            style=s["strike_styles"].pop(cid,"normal")
            c=w.characters[cid]
            if c.hp>0 and c.location==WILD and s["beast_hp"]>0 and w.current_activity(cid)=="awake": combat.strike(w,s,cid,style)
    pending=s["windup"]
    if pending and pending["due"]<=w.minute:
        s["windup"]=None
        if s["beast_hp"]>0: combat.hit(w,s,pending["target"])
    if s["beast_hp"]<=0:
        s["windup"]=None; s["strikes"].clear(); s["strike_styles"].clear()
        return
    warrior=s["warrior"]
    if warrior and w.minute>=s["start"]+180 and w.minute<s["start"]+270 and w.characters[warrior].hp>0:
        c=w.characters[warrior]
        if not s["cargo_departed"] and c.location in (HOME,WILD) and c.stamina>=5:
            cargo=[o["id"] for o in w.objects.values() if o["kind"]=="food" and o["owner"]==warrior and o["state"]=="carried"][:3]
            if cargo:
                s["cargo"]=cargo; s["cargo_departed"]=True
                c.location=WILD; c.stamina-=5; interrupt(w.daily[warrior],w.minute)
    if w.minute<s["next_encounter"] or s["windup"]: return
    candidates=[cid for cid,c in w.characters.items() if c.hp>0 and c.location==WILD]
    cid=species.choose_target(w,s["beast_species"],candidates)
    if cid is None: return
    if cid==warrior and s["beast_target"]!=warrior and s["cargo_departed"]:
        manor.log(w,"beast_redirect","一名攜帶包裹的戰士經過荒野，魔獸的注意力轉向了他。")
    s["beast_target"]=cid
    traits=species.SPECIES[s["beast_species"]]
    s["windup"]={"target":cid,"due":w.minute+traits["windup_minutes"]}
    s["next_encounter"]=w.minute+traits["recovery_minutes"]
    if warrior in candidates and s["cargo_departed"] and w.characters[warrior].stamina>=8:
        c=w.characters[warrior]
        c.stamina-=8; s["strikes"][warrior]=w.minute+5

def perform(w,cid,a):
    if a.get("action") not in ("hunt_evade","hunt_strike","hunt_heavy"): return None
    s=state(w); c=w.characters[cid]
    if s and "spatial" in s:
        import spatial_combat as spatial
        ok=spatial.action(w,cid,a["action"])
        return {"ok":ok,"message":"Combat action" if ok else "Combat action unavailable","minutes":0}
    def r(ok,msg,**kw): return {"ok":ok,"message":msg,"minutes":5 if ok else 0,**kw}
    if not s or not (view(w,cid)["danger"] or (a["action"]=="hunt_evade" and view(w,cid)["pursued"])): return r(False,"No local beast threat")
    if a["action"]=="hunt_evade":
        if not view(w,cid)["can_evade"]: return r(False,"Insufficient stamina or cooldown")
        c.stamina-=max(1,4-round(c.skills.get("escape",0)/40)); s["evade_until"][cid]=w.minute+35+round(c.skills.get("escape",0)/10)
        draw=random.Random(night.state(w)["seed"]+w.minute+sum(map(ord,cid))).random()
        c.skills["escape"]=min(100,c.skills.get("escape",0)+practice_gain(c,"escape",5,outcome_draw=draw))
        return r(True,"Evaded into cover")
    style="heavy" if a["action"]=="hunt_heavy" else "normal"
    spec=combat.ATTACKS[style]
    if c.stamina<spec["cost"] or not view(w,cid)["strike_ready"]: return r(False,"Attack cooldown or stamina")
    c.stamina-=spec["cost"]; w.settlement["attack_at"][cid]=w.minute+spec["recovery"]
    s["strikes"][cid]=w.minute+spec["windup"];s["strike_styles"][cid]=style
    return r(True,"Attack preparing")
def validate(w,s):
    if not isinstance(s,dict) or s.get("phase") not in ("announced","active","ended"): raise ValueError("Invalid hunt")
    if type(s.get("start")) is not int or s.get("end")!=s["start"]+660: raise ValueError("Invalid hunt timing")
    for key in ("prey","stripped","returned"):
        if not isinstance(s.get(key),list) or len(set(s[key]))!=len(s[key]) or not set(s[key])<=set(w.characters): raise ValueError("Invalid hunt members")
    if not set(s["returned"])<=set(s["stripped"])<=set(s["prey"]): raise ValueError("Invalid status")
    if s["warrior"] is not None and s["warrior"] not in w.characters: raise ValueError("Invalid warrior")
    s.setdefault("beast_species",species.RIDGEBACK_HUNTER)
    if s["beast_species"]=="rift_scent": s["beast_species"]=species.RIDGEBACK_HUNTER
    s.setdefault("dawn_result",None)
    s.setdefault("beast_drops",[])
    if s["dawn_result"] not in (None,"survived","dead"): raise ValueError("Invalid dawn result")
    if not isinstance(s["beast_drops"],list) or any(not isinstance(x,str) for x in s["beast_drops"]): raise ValueError("Invalid beast drops")
    if s["beast_species"] not in species.SPECIES: raise ValueError("Invalid beast species")
    if type(s["beast_hp"]) is not int or not 0<=s["beast_hp"]<=species.SPECIES[s["beast_species"]]["hp"]: raise ValueError("Invalid beast")
    if not isinstance(s["loot"],list) or not isinstance(s["evade_until"],dict): raise ValueError("Invalid hunt ledger")
    if not isinstance(s.get("former_names"),dict) or not set(s["former_names"])<=set(s["prey"]) or any(not isinstance(v,str) for v in s["former_names"].values()): raise ValueError("Invalid identity record")
    if type(s.get("pursuit_resolved")) is not bool or type(s.get("cargo_departed")) is not bool or not isinstance(s.get("cargo"),list) or len(set(s["cargo"]))!=len(s["cargo"]): raise ValueError("Invalid shipment")

    if s.get("windup") is not None:
        p=s["windup"]
        if not isinstance(p,dict) or set(p)!={"target","due"} or p["target"] not in w.characters or type(p["due"]) is not int: raise ValueError("Invalid windup")
    if not isinstance(s.get("strikes"),dict) or not set(s["strikes"])<=set(w.characters) or any(type(v) is not int for v in s["strikes"].values()): raise ValueError("Invalid strike queue")

    s.setdefault("strike_styles",{})
    if not isinstance(s["strike_styles"],dict) or not set(s["strike_styles"])<=set(s["strikes"]) or any(v not in combat.ATTACKS for v in s["strike_styles"].values()):raise ValueError("Invalid attack style")

    if "spatial" in s:
        import spatial_combat
        spatial_combat.validate(w,s["spatial"])
