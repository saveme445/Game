"""Optional discovery: one real parcel and a finite funded reward."""
from game import HOME,WILD
FOOD=3
REWARD=5
VERBS=("parcel_recover","parcel_return","parcel_keep","parcel_drop")
def state(w):
    return (w.settlement or {}).get("parcel")
def enable(w):
    if state(w): return
    owner="e"
    if owner not in w.characters or w.characters[owner].hp<=0: return
    acc=w.settlement["accounts"][owner]
    foods=[o["id"] for o in w.objects.values() if o["kind"]=="food" and o["owner"]==owner]
    if len(foods)<FOOD or acc["coins"]<REWARD: return
    for oid in foods[:FOOD]: del w.objects[oid]
    acc["coins"]-=REWARD
    bag=w.add("lost_parcel",WILD,"furniture",label="遺失的糧袋")
    board=w.add("notice_board",HOME,"furniture",label="村落告示牌")
    w.objects[bag]["tile"]=[5,13]
    w.objects[board]["tile"]=[16,16]
    w.settlement["parcel"]={"owner":owner,"carrier":None,"object_id":bag,"board_id":board,
                            "food":FOOD,"reward":REWARD,"status":"lost","resolver":None}
    w.sync()
def view(w,actor):
    p=state(w)
    if not p: return None
    c=w.characters[actor]
    visible=p["status"]=="lost" and w.objects[p["object_id"]]["location"]==c.location
    if c.location!=HOME and not visible and actor not in (p["owner"],p["carrier"],p["resolver"]): return None
    return {"owner":p["owner"],"owner_name":w.characters[p["owner"]].name,
            "status":p["status"],"food":p["food"] if actor==p["carrier"] else None,
            "reward":p["reward"],"visible_object":p["object_id"] if visible else None,
            "holding":p["carrier"]==actor,
            "owner_nearby":w.characters[p["owner"]].location==c.location and w.characters[p["owner"]].hp>0,
            "notice":"Elina lost a marked grain parcel near the wilderness path. Return it unopened for a funded reward." if p["status"] in ("lost","carried") else "The parcel is no longer available."}
def available(obs):
    p=obs.get("parcel")
    if not p: return []
    result=[]
    if p["visible_object"] and obs["self"]["stamina"]>=1:
        result.append({"action":"parcel_recover","object_id":p["visible_object"]})
    if p["holding"]:
        result.extend(({"action":"parcel_keep"},{"action":"parcel_drop"}))
        if p["owner_nearby"]: result.append({"action":"parcel_return","target":p["owner"]})
    return result
def release(w,p,loc):
    oid=w.add("lost_parcel",loc,"furniture",label="遺失的糧袋")
    p.update(status="lost",carrier=None,object_id=oid)
    w.sync()
def update(w):
    p=state(w)
    if p and p["status"]=="carried" and w.characters[p["carrier"]].hp<=0:
        release(w,p,w.characters[p["carrier"]].location)
def perform(w,actor,a):
    v=a.get("action")
    if v not in VERBS: return None
    p=state(w); c=w.characters[actor]
    def result(ok,msg,mins=0,**kw): return {"ok":ok,"message":msg,"minutes":mins,**kw}
    if not p: return result(False,"No parcel event")
    n=reward=0
    if v=="parcel_recover":
        if p["status"]!="lost" or a.get("object_id")!=p["object_id"] or w.objects[p["object_id"]]["location"]!=c.location:
            return result(False,"Parcel unavailable")
        if c.stamina<1: return result(False,"Insufficient stamina")
        import storage
        if not storage.can_add(w,actor,p["food"]): return result(False,"Pack full")
        c.stamina-=1
        del w.objects[p["object_id"]]
        p.update(status="carried",carrier=actor,object_id=None)
        msg="Parcel recovered"
    else:
        if p["status"]!="carried" or p["carrier"]!=actor: return result(False,"You do not hold the parcel")
        if v=="parcel_drop":
            release(w,p,c.location); msg="Parcel dropped"
        elif v=="parcel_return":
            owner=p["owner"]
            if a.get("target")!=owner or w.characters[owner].hp<=0 or w.characters[owner].location!=c.location:
                return result(False,"Recipient unavailable")
            import storage
            if not storage.can_add(w,owner,p["food"]): return result(False,"Pack full")
            for _ in range(p["food"]): w.add("food",None,"carried",owner=owner)
            reward=p["reward"] if actor!=owner else 0
            w.settlement["accounts"][actor]["coins"]+=reward
            w.settlement["accounts"][owner]["coins"]+=p["reward"]-reward
            if actor!=owner:
                rel=w.bonds.setdefault(owner,{}).setdefault(actor,{"affinity":0.,"trust":0.,"gifts":0,"roles":[]})
                rel["trust"]=min(100,rel["trust"]+8); rel["affinity"]=min(100,rel["affinity"]+4)
            p.update(status="returned",carrier=None,food=0,reward=0,resolver=actor)
            msg="Parcel returned"
        else:
            n=p["food"]
            import storage
            if not storage.can_add(w,actor,n): return result(False,"Pack full")
            for _ in range(n): w.add("food",None,"carried",owner=actor)
            w.settlement["accounts"][p["owner"]]["coins"]+=p["reward"]
            p.update(status="kept" if actor!=p["owner"] else "returned",carrier=None,food=0,reward=0,resolver=actor)
            msg="Parcel opened"
    w.sync()
    w.life_events.append({"type":"parcel","minute":w.minute,"actor":actor,"action":v,"status":p["status"]})
    if not w.realtime: w.advance_time(5,actor,v)
    return result(True,msg,5,produced=n,coins=reward,object_label="糧袋")
def validate(w,p):
    keys={"owner","carrier","object_id","board_id","food","reward","status","resolver"}
    if not isinstance(p,dict) or set(p)!=keys or p["owner"] not in w.characters: raise ValueError("Invalid parcel state")
    if p["status"] not in ("lost","carried","returned","kept"): raise ValueError("Invalid parcel status")
    if w.objects.get(p["board_id"],{}).get("kind")!="notice_board": raise ValueError("Missing notice board")
    active=p["status"] in ("lost","carried")
    if (p["food"],p["reward"])!=((FOOD,REWARD) if active else (0,0)): raise ValueError("Invalid parcel resources")
    if p["status"]=="lost":
        if p["carrier"] is not None or w.objects.get(p["object_id"],{}).get("kind")!="lost_parcel": raise ValueError("Missing parcel")
    elif p["status"]=="carried":
        if p["carrier"] not in w.characters or p["object_id"] is not None: raise ValueError("Invalid carrier")
    elif p["carrier"] is not None or p["object_id"] is not None or p["resolver"] not in w.characters: raise ValueError("Invalid resolved parcel")
    if active and p["resolver"] is not None: raise ValueError("Invalid resolver")
    if sum(o["kind"]=="lost_parcel" for o in w.objects.values())!=int(p["status"]=="lost"): raise ValueError("Duplicate parcel")
