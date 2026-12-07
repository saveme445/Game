"""Local inventory capacity, private room allotments and asynchronous freight.
Food/wood/stone retain their original object IDs. Coin/seed accounts remain abstract."""
from game import HOME,WILD,ROOMS,LODGE
import random

ROOM_CAP=60
SIZE={"food":1.,"wood":2.,"stone":3.}
VERBS=("store_item","withdraw_item","ship_item")
def state(w): return (w.settlement or {}).get("storage")
def weight(o): return SIZE.get(o["kind"],1)*o.get("size",1)
def capacity(w,cid): return 12+.2*w.characters[cid].effective("STR")
def carried(w,cid): return sum(weight(o) for o in w.objects.values() if o["owner"]==cid and o["state"]=="carried")
def can_add(w,cid,amount): return not state(w) or carried(w,cid)+amount<=capacity(w,cid)+1e-8
def room(w,cid):
    import hunt
    return ROOMS[-1] if w.settlement["home_owner"]==cid and not hunt.stripped(w,cid) else LODGE
def locations(w,cid): return (HOME,room(w,cid))
def stored(w,cid,loc):
    return [o for o in w.objects.values() if o["owner"]==cid and o["state"]=="stored" and o.get("stored_at")==loc]
def used(w,cid,loc):
    # Inbound freight reserves destination space.
    return sum(weight(o) for o in stored(w,cid,loc))+sum(weight(w.objects[x]) for x,f in state(w)["freight"].items() if f["owner"]==cid and f["destination"]==loc)
def enable(w):
    if state(w): return
    w.settlement["storage"]={"freight":{},"serial":0}
    # Start with two meals in the pack; the rest are physically in a private allotment.
    for cid in w.characters:
        food=[o for o in w.objects.values() if o["owner"]==cid and o["state"]=="carried" and o["kind"]=="food"]
        for o in food[2:]: o.update(state="stored",stored_at=room(w,cid))
    w.sync()
def view(w,cid):
    if not state(w): return None
    loc=w.characters[cid].location
    return {"load":carried(w,cid),"capacity":capacity(w,cid),"room_capacity":ROOM_CAP,
            "locations":[{"location":p,"used":used(w,cid,p),"local":p==loc} for p in locations(w,cid)],
            "local_stored":[{"id":o["id"],"kind":o["kind"],"weight":weight(o)} for o in stored(w,cid,loc)] if loc in locations(w,cid) else [],
            "in_transit":[{"object_id":oid,"destination":f["destination"],"arrival":f["arrival"]} for oid,f in state(w)["freight"].items() if f["owner"]==cid]}
def perform(w,cid,a):
    v=a.get("action")
    if v not in VERBS:return None
    def r(ok,msg):return {"ok":ok,"message":msg,"minutes":5 if ok else 0}
    s=state(w); c=w.characters[cid]; loc=c.location
    if not s or loc not in locations(w,cid): return r(False,"No local storage")
    oid=a.get("object_id"); o=w.objects.get(oid) if isinstance(oid,str) else None
    if not o or o["owner"]!=cid:return r(False,"Item unavailable")
    if v=="store_item":
        if o["state"]!="carried":return r(False,"Item not carried")
        if used(w,cid,loc)+weight(o)>ROOM_CAP:return r(False,"Storage full")
        o.update(state="stored",stored_at=loc)
    elif v=="withdraw_item":
        if o["state"]!="stored" or o.get("stored_at")!=loc:return r(False,"Item not stored here")
        if not can_add(w,cid,weight(o)):return r(False,"Pack full")
        o.update(state="carried");o.pop("stored_at",None)
    else:
        if o["state"]!="stored" or o.get("stored_at")!=loc:return r(False,"Item not stored here")
        dest=a.get("destination")
        if dest==loc or dest not in locations(w,cid):return r(False,"Invalid freight destination")
        if used(w,cid,dest)+weight(o)>ROOM_CAP:return r(False,"Storage full")
        acc=w.settlement["accounts"][cid]
        if acc["coins"]<1:return r(False,"Insufficient money or stock")
        acc["coins"]-=1;w.settlement["market"]["coins"]+=1
        s["serial"]+=1
        seed=w.settlement["night_world"]["seed"]+s["serial"]
        risk=.1
        import night_world
        if night_world.form(w):risk=.25
        o.update(state="transit");o.pop("stored_at",None)
        s["freight"][oid]={"owner":cid,"destination":dest,"arrival":w.minute+60,"lost":random.Random(seed).random()<risk}
    w.sync()
    return r(True,v+" completed")
def advance(w):
    s=state(w)
    if not s:return
    changed=False
    for oid,f in list(s["freight"].items()):
        if f["arrival"]>w.minute:continue
        o=w.objects[oid]
        if f["lost"]:
            o.update(state="dropped",location=WILD,owner=None)
        else:o.update(state="stored",stored_at=f["destination"])
        del s["freight"][oid]
        w.life_events.append({"type":"freight","minute":w.minute,"actor":f["owner"],"object_id":oid,"lost":f["lost"]})
        changed=True
    if changed:w.sync()
def confiscate(w,victim,recipient):
    # Household goods only; physically carried items stay with their owner.
    items=[o for o in w.objects.values() if o["state"]=="stored" and o["owner"]==victim]
    dest=room(w,recipient)
    for o in items:
        if used(w,recipient,dest)+weight(o)<=ROOM_CAP:o.update(owner=recipient,stored_at=dest)
        else:
            o.update(owner=None,location=HOME,state="dropped");o.pop("stored_at",None)
    return sum(o["kind"]=="food" for o in items)
def validate(w,s):
    if not isinstance(s,dict) or set(s)!={"freight","serial"} or type(s["serial"]) is not int or s["serial"]<0:raise ValueError("Invalid storage")
    if not isinstance(s["freight"],dict):raise ValueError("Invalid freight")
    for oid,f in s["freight"].items():
        o=w.objects.get(oid,{})
        if o.get("state")!="transit" or o.get("owner")!=f.get("owner") or f.get("owner") not in w.characters or f.get("destination") not in (HOME,LODGE,*ROOMS) or type(f.get("arrival")) is not int or type(f.get("lost")) is not bool:raise ValueError("Invalid freight record")
    if set(s["freight"])!={o["id"] for o in w.objects.values() if o["state"]=="transit"}:raise ValueError("Missing freight record")
