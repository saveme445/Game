"""Fictional estate persecution, first-night survival, and persistent loss of status.
Scene-level prototype: no authoritative tile pursuit yet."""
from game import HOME,WILD
from daily_life import DAY,interrupt
from skill_model import practice_gain
import random
import manor
import night_world as night

def state(w): return (w.settlement or {}).get("hunt")
def enable(w):
    if state(w): return
    m=manor.state(w); hero=m["tenant"]
    prey=[hero]+[cid for cid in ("b",) if cid in w.characters and cid!=hero and w.characters[cid].hp>0]
    warrior=next((cid for cid in ("f","e","c") if cid in w.characters and cid not in prey and cid!=m["steward"]),None)
    start=w.minute//DAY*DAY+18*60
    w.settlement["hunt"]={"start":start,"end":start+11*60,"phase":"announced","prey":prey,"stripped":[],"loot":[],"warrior":warrior,"beast_hp":75,"beast_target":None,"evade_until":{},"returned":[],"next_encounter":start+120,"former_names":{},"cargo":[],"cargo_departed":False,"pursuit_resolved":False}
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
            "danger":c.location==WILD and night.form(w) is not None and s["beast_hp"]>0 and s["phase"]=="active",
            "can_evade":c.stamina>=4 and w.minute>=s["evade_until"].get(cid,0),
            "pursued":active(w,cid) and c.location==WILD and not s["pursuit_resolved"],
            "returned":cid in s["returned"]}
def confiscate(w,s):
    # Legacy inventory is carried; reserve two portable meals, treat the rest and account balances as household assets.
    for cid in s["prey"]:
        c=w.characters[cid]
        candidates=[x for x in w.characters if x not in s["prey"] and x!=s["warrior"] and w.characters[x].hp>0]
        if candidates:
            recipient=max(candidates,key=lambda x:(w.characters[x].personality["greed"],x))
            a=w.settlement["accounts"][cid]; b=w.settlement["accounts"][recipient]
            coins,seed=a["coins"],a["seed"]; a["coins"]=a["seed"]=0; b["coins"]+=coins; b["seed"]+=seed
            food=[o for o in w.objects.values() if o["owner"]==cid and o["kind"]=="food"][2:]
            for o in food: o["owner"]=recipient
            for o in w.objects.values():
                if o["kind"]=="farm_plot" and o.get("farm_owner")==cid: o["farm_owner"]=recipient
            s["loot"].append({"victim":cid,"recipient":recipient,"coins":coins,"seed":seed,"food":len(food)})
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
    if s["phase"]=="active" and w.minute>=s["end"]:
        s["phase"]="ended"
        s["beast_target"]=None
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
    if not night.form(w) or w.minute<s["next_encounter"] or s["beast_hp"]<=0: return
    s["next_encounter"]=w.minute+30
    # An unrelated fighter crosses the region on their own errand; the beast may redirect.
    warrior=s["warrior"]
    if warrior and w.minute>=s["start"]+180 and w.minute<s["start"]+270 and w.characters[warrior].hp>0:
        c=w.characters[warrior]
        if not s["cargo_departed"] and c.location in (HOME,WILD) and c.stamina>=5:
            # The marked consignment is existing owned grain, not a spawned quest item.
            cargo=[o["id"] for o in w.objects.values() if o["kind"]=="food" and o["owner"]==warrior][:3]
            if cargo:
                s["cargo"]=cargo; s["cargo_departed"]=True
                c.location=WILD; c.stamina-=5; interrupt(w.daily[warrior],w.minute)
        if s["cargo_departed"] and c.location==WILD and c.stamina>=5 and any(w.objects.get(oid,{}).get("owner")==warrior for oid in s["cargo"]):
            if s["beast_target"]!=warrior:
                manor.log(w,"beast_redirect","一名攜帶包裹的戰士經過荒野，魔獸的注意力轉向了他。")
            s["beast_target"]=warrior
            c.stamina=max(0,c.stamina-5)
            s["beast_hp"]=max(0,s["beast_hp"]-round(12+.25*c.skills["blade"]))
            c.hp=max(0,c.hp-5)
            return
    candidates=[cid for cid in s["prey"] if w.characters[cid].hp>0 and w.characters[cid].location==WILD]
    if not candidates: return
    cid=min(candidates,key=lambda x:(w.characters[x].effective("PER"),x))
    s["beast_target"]=cid; c=w.characters[cid]
    guarded=w.settlement["guard_until"].get(cid,0)>w.minute
    evading=s["evade_until"].get(cid,0)>w.minute
    damage=0 if evading else max(1,round((8-.04*c.effective("CON"))*(.5 if guarded else 1)))
    c.hp=max(0,c.hp-damage)
    c.stress=min(100,c.stress+3)
    w.life_events.append({"type":"beast_encounter","minute":w.minute,"actor":cid,"damage":damage})
def perform(w,cid,a):
    if a.get("action") not in ("hunt_evade","hunt_strike"): return None
    s=state(w); c=w.characters[cid]
    def r(ok,msg,**kw): return {"ok":ok,"message":msg,"minutes":5 if ok else 0,**kw}
    if not s or not (view(w,cid)["danger"] or (a["action"]=="hunt_evade" and view(w,cid)["pursued"])): return r(False,"No local beast threat")
    if a["action"]=="hunt_evade":
        if not view(w,cid)["can_evade"]: return r(False,"Insufficient stamina or cooldown")
        c.stamina-=max(1,4-round(c.skills.get("escape",0)/40)); s["evade_until"][cid]=w.minute+35+round(c.skills.get("escape",0)/10)
        draw=random.Random(night.state(w)["seed"]+w.minute+sum(map(ord,cid))).random()
        c.skills["escape"]=min(100,c.skills.get("escape",0)+practice_gain(c,"escape",5,outcome_draw=draw))
        return r(True,"Evaded into cover")
    if c.stamina<8 or w.minute<w.settlement["attack_at"].get(cid,0): return r(False,"Attack cooldown or stamina")
    c.stamina-=8; w.settlement["attack_at"][cid]=w.minute+10
    damage=max(1,round(.08*c.effective("STR")+.04*c.effective("DEX")+.1*c.skills.get("blade",0)))
    s["beast_hp"]=max(0,s["beast_hp"]-damage)
    return r(True,"Beast struck",damage=damage)
def validate(w,s):
    if not isinstance(s,dict) or s.get("phase") not in ("announced","active","ended"): raise ValueError("Invalid hunt")
    if type(s.get("start")) is not int or s.get("end")!=s["start"]+660: raise ValueError("Invalid hunt timing")
    for key in ("prey","stripped","returned"):
        if not isinstance(s.get(key),list) or len(set(s[key]))!=len(s[key]) or not set(s[key])<=set(w.characters): raise ValueError("Invalid hunt members")
    if not set(s["returned"])<=set(s["stripped"])<=set(s["prey"]): raise ValueError("Invalid status")
    if s["warrior"] is not None and s["warrior"] not in w.characters: raise ValueError("Invalid warrior")
    if type(s["beast_hp"]) is not int or not 0<=s["beast_hp"]<=75: raise ValueError("Invalid beast")
    if not isinstance(s["loot"],list) or not isinstance(s["evade_until"],dict): raise ValueError("Invalid hunt ledger")
    if not isinstance(s.get("former_names"),dict) or not set(s["former_names"])<=set(s["prey"]) or any(not isinstance(v,str) for v in s["former_names"].values()): raise ValueError("Invalid identity record")
    if type(s.get("pursuit_resolved")) is not bool or type(s.get("cargo_departed")) is not bool or not isinstance(s.get("cargo"),list) or len(set(s["cargo"]))!=len(s["cargo"]): raise ValueError("Invalid shipment")
