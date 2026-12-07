"""First playable Western estate: stateful fictional obligations, not a mandatory quest.
Institutional actions are attributed to a named NPC and logged as system events."""
from game import HOME
from daily_life import DAY, interrupt
from copy import deepcopy

WORK=120
COST=18
RATION=2
DUE=18*60
DEMAND="領主的命令：今日十八點前到我這裡服兩小時勞役。拒絕或逾期，可能受罰。"

def state(w):
    return w.settlement.get("manor") if w.settlement else None

def enable(w,tenant):
    if state(w) is not None: return
    steward=next((cid for cid in ("d","b","c") if cid in w.characters and cid!=tenant),None)
    if steward is None: raise ValueError("Estate needs a steward")
    w.settlement["manor"]={"tenant":tenant,"steward":steward,"day":w.minute//DAY,
        "status":"pending","announced":False,"punished":False,"work_until":0,
        "reserve":24,"rent_collected":0,"served_days":0,"missed_days":0,"history":[]}
    w.characters[tenant].identity="西國領地農奴，只有配給農地的耕作權與小屋居住權。"
    w.characters[steward].identity="西國領主任命的領地管事，負責徵收地租和監督勞役。"
    w.characters[steward].goals.insert(0,"Supervise estate labor and collect rent while on duty")
    w.characters[tenant].goals.insert(0,"Survive the estate and decide whether to obey its obligations")
    acc=w.settlement["accounts"][tenant]
    acc.update(coins=4,seed=6)
    food=[o for o in w.objects.values() if o["kind"]=="food" and o["owner"]==tenant]
    for o in food[6:]: del w.objects[o["id"]]
    w.sync()
    log(w,"birth","你是領地農奴；配給的農田與住宅屬於領主。")

def log(w,kind,text,**extra):
    m=state(w)
    e={"minute":w.minute,"kind":kind,"text":text,**extra}
    m["history"].append(e)
    w.life_events.append({"type":"manor",**e})
    return e

def deadline(m): return m["day"]*DAY+DUE

def due(w):
    m=state(w)
    return bool(m and (m["status"]=="refused" or (m["status"]=="pending" and w.minute>=deadline(m))))

def view(w,actor):
    m=state(w)
    if not m: return None
    role="serf" if actor==m["tenant"] else "steward" if actor==m["steward"] else "villager"
    return {"role":role,"tenant":m["tenant"],"steward":m["steward"],
            "tenant_name":w.characters[m["tenant"]].name,"steward_name":w.characters[m["steward"]].name,
            "status":m["status"],"deadline":deadline(m),"punished":m["punished"],
            "work_until":m["work_until"],"known_law":"Tenant works 120 minutes daily for up to 2 rations; each 4-grain harvest gives 1 rent to estate and owes 1 public tax. Refusal or overdue work may be punished by the steward. Tenant may refuse, leave or defend themself."}

def steward_on_duty(w):
    m=state(w)
    from hunt import stripped
    return bool(m and not stripped(w,m["tenant"]) and w.characters[m["tenant"]].hp>0 and w.characters[m["steward"]].hp>0
                and (6*60<=w.minute%DAY<DUE or (due(w) and not m["punished"])) and m["status"]!="served")

def next_order(w):
    m=state(w)
    if not m or not steward_on_duty(w): return None
    a,b=m["steward"],m["tenant"]
    loc=w.characters[a].location
    if loc!=HOME:
        from village_context import route
        path=route(loc,HOME)
        return (a,{"action":"move","destination":path[0]}) if path else None
    if w.characters[b].location!=loc: return None
    if not m["announced"]: return a,{"action":"manor_demand","target":b,"text":DEMAND}
    if due(w) and not m["punished"] and w.characters[a].stamina>=8 and w.minute>=w.settlement["attack_at"].get(a,0):
        return a,{"action":"manor_punish","target":b}
    return None

def cancel(w,actor):
    m=state(w)
    if m and actor==m["tenant"] and m["status"]=="working":
        m.update(status="refused",work_until=0)
        log(w,"interrupted","勞役遭中斷，今日義務尚未完成。")

def advance(w,previous):
    m=state(w)
    if not m: return
    tenant=w.characters[m["tenant"]]
    if m["status"]=="working":
        d=w.daily[m["tenant"]]
        if tenant.hp<=0 or d["activity"]!="labor":
            cancel(w,m["tenant"])
        elif w.minute>=m["work_until"]:
            import storage
            qty=min(RATION,m["reserve"])
            if storage.state(w): qty=min(qty,max(0,int(storage.capacity(w,tenant.id)-storage.carried(w,tenant.id))))
            m["reserve"]-=qty
            for _ in range(qty): w.add("food",None,"carried",owner=tenant.id)
            m.update(status="served",work_until=0)
            m["served_days"]+=1
            log(w,"served",f"勞役完成，領地發放 {qty} 份糧食。",ration=qty)
            w.sync()
    day=w.minute//DAY
    if day>m["day"]:
        missing=day-m["day"]-(1 if m["status"]=="served" else 0)
        m["missed_days"]+=missing
        if m["status"]=="working": interrupt(w.daily[m["tenant"]],w.minute)
        m.update(day=day,status="pending",announced=False,punished=False,work_until=0)
        log(w,"new_day","新的一天：領地再次要求勞役。",missed_days=missing)

def collect_rent(w,actor,units):
    m=state(w)
    if not m or actor!=m["tenant"]: return 0
    m["reserve"]+=units; m["rent_collected"]+=units
    log(w,"rent",f"收成被領主扣去 {units} 份作為地租。",quantity=units)
    return units

def perform(w,actor,action):
    m=state(w); verb=action.get("action")
    if verb not in ("manor_demand","manor_serve","manor_refuse","manor_punish"): return None
    def result(ok,msg,minutes=0,**extra): return {"ok":ok,"message":msg,"minutes":minutes,**extra}
    if not m: return result(False,"No estate obligation")
    from hunt import stripped
    if stripped(w,m["tenant"]): return result(False,"Former estate identity revoked")
    tenant,steward=m["tenant"],m["steward"]
    c=w.characters[actor]
    authority=verb in ("manor_demand","manor_punish")
    target=tenant if authority else steward
    if actor!=(steward if authority else tenant) or action.get("target")!=target:
        return result(False,"No estate authority")
    other=w.characters[target]
    if other.hp<=0 or c.hp<=0 or other.location!=c.location or c.location!=HOME:
        return result(False,"Target unavailable")
    if verb=="manor_demand":
        if m["announced"] or action.get("text")!=DEMAND: return result(False,"Order already given")
        m["announced"]=True
        log(w,"demand",DEMAND)
        return result(True,"Estate order delivered",1)
    if verb=="manor_refuse":
        if m["status"] not in ("pending","working"): return result(False,"No pending labor")
        if m["status"]=="working": interrupt(w.daily[tenant],w.minute)
        m.update(status="refused",work_until=0)
        log(w,"refused","你拒絕了領主的勞役命令。")
        return result(True,"Labor refused",1)
    if verb=="manor_serve":
        if m["status"] not in ("pending","refused") or w.minute+WORK>deadline(m):
            return result(False,"No time for today's labor")
        if c.stamina<COST: return result(False,"Insufficient stamina")
        c.stamina-=COST
        m.update(status="working",work_until=w.minute+WORK)
        w.daily[tenant].update(activity="labor",until=m["work_until"],object_id=None)
        log(w,"working","你開始兩小時的無薪勞役。")
        return result(True,"Labor started",WORK)
    if not due(w) or m["punished"]: return result(False,"No valid punishment")
    from settlement import perform as settlement_action
    r=settlement_action(w,actor,{"action":"attack","target":tenant})
    if r["ok"]:
        m["punished"]=True
        log(w,"punishment",f"管事因你拒絕或逾期而毆打你，造成 {r['damage']} 點傷害。",damage=r["damage"])
    return r

def validate(w,m):
    if not isinstance(m,dict) or m.get("tenant") not in w.characters or m.get("steward") not in w.characters or m["tenant"]==m["steward"]:
        raise ValueError("Invalid manor roles")
    if m.get("status") not in ("pending","working","served","refused") or not isinstance(m.get("history"),list): raise ValueError("Invalid manor status")
    for k in ("day","work_until","reserve","rent_collected","served_days","missed_days"):
        if type(m.get(k)) is not int or m[k]<0: raise ValueError("Invalid manor counter")
    for k in ("announced","punished"):
        if type(m.get(k)) is not bool: raise ValueError("Invalid manor flag")
    if "alpha_story" in m:
        import alpha_story
        alpha_story.validate(m["alpha_story"])
    return deepcopy(m)
