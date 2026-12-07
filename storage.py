"""Physical custody, visible marks, shared scene storage, asynchronous freight.
Legacy object owner is custody/placement metadata, not legal title or an access lock."""
from game import HOME,WILD,ROOMS,LODGE
import random

ROOM_CAP=60
CAPACITY={HOME:80,LODGE:120,ROOMS[-1]:40,ROOMS[0]:30,ROOMS[1]:30,ROOMS[2]:12}
def room_capacity(loc): return CAPACITY.get(loc,0)
SIZE={"food":1.,"wood":2.,"stone":3.,"ridgeback_scale":1.,"ridgeback_hide":4.,"lab_pack":2.,"lab_coat":3.,"short_sword":2.5,"spear":3.5,"padded_coat":4.,"greatsword":6.,"dagger":.8,"staff":2.,"bow":2.,"arrow":.08}
VERBS=("store_item","withdraw_item","ship_item","mark_item","snatch_item")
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
def local_items(w,loc):
    return [o for o in w.objects.values() if o["state"]=="stored" and o.get("stored_at")==loc]
def used(w,cid,loc):
    # Shared physical space, including reserved incoming cargo, not per-person magic capacity.
    return sum(weight(o) for o in local_items(w,loc))+sum(weight(w.objects[x]) for x,f in state(w)["freight"].items() if f["destination"]==loc)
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
    places=tuple(dict.fromkeys((*locations(w,cid),*((loc,) if loc in CAPACITY else ()))))
    return {"load":carried(w,cid),"capacity":capacity(w,cid),"room_capacity":ROOM_CAP,
            "locations":[{"location":p,"used":used(w,cid,p),"capacity":room_capacity(p),"local":p==loc} for p in places],
            "local_stored":[{"id":o["id"],"kind":o["kind"],"weight":weight(o),"mark":o.get("mark")} for o in local_items(w,loc)] if loc in CAPACITY else [],
            "in_transit":[{"object_id":oid,"destination":f["destination"],"arrival":f["arrival"]} for oid,f in state(w)["freight"].items() if f["owner"]==cid]}
def perform(w,cid,a):
    v=a.get("action")
    if v not in VERBS:return None
    def r(ok,msg):return {"ok":ok,"message":msg,"minutes":5 if ok else 0}
    s=state(w); c=w.characters[cid]; loc=c.location
    if not s: return r(False,"No local storage")
    oid=a.get("object_id"); o=w.objects.get(oid) if isinstance(oid,str) else None
    if v=="mark_item":
        if not o or o["owner"]!=cid or o["state"]!="carried": return r(False,"Item not carried")
        if o.get("mark"): return r(False,"Item already marked")
        if c.stamina<1: return r(False,"Insufficient stamina")
        text=a.get("text","△")
        if not isinstance(text,str) or not 0<len(text.strip())<=40 or not text.strip().isprintable():return r(False,"Invalid mark text")
        c.stamina-=1; o["mark"]=text.strip()
        w.life_events.append({"type":"item_mark","minute":w.minute,"actor":cid,"object_id":oid})
        return r(True,"Item marked")
    if v=="snatch_item":
        target=a.get("target")
        other=w.characters.get(target) if isinstance(target,str) else None
        if not other or target==cid or other.hp<=0 or other.location!=loc:return r(False,"Target unavailable")
        if c.stamina<8 or w.minute<w.settlement["attack_at"].get(cid,0):return r(False,"Attack cooldown or stamina")
        choices=[x for x in w.objects.values() if x["state"]=="carried" and x["owner"]==target]
        if not choices:return r(False,"No accessible item")
        item=min(choices,key=lambda x:x["id"])
        if not can_add(w,cid,weight(item)):return r(False,"Pack full")
        c.stamina-=8; w.settlement["attack_at"][cid]=w.minute+10
        force=lambda p:.5*p.effective("STR")+.2*p.effective("DEX")+.2*p.effective("REF")+.1*p.stamina
        won=force(c)>force(other)+(10 if w.settlement["guard_until"].get(target,0)>w.minute else 0)
        if won:item["owner"]=cid
        rel=w.bonds.setdefault(target,{}).setdefault(cid,{"affinity":0.,"trust":0.,"gifts":0,"roles":[]})
        rel["trust"]=max(-100,rel["trust"]-15);rel["affinity"]=max(-100,rel["affinity"]-10)
        w.life_events.append({"type":"item_conflict","minute":w.minute,"actor":cid,"target":target,"transferred":won,"object_id":item["id"] if won else None})
        w.sync(); return r(True,"Item seized" if won else "Defender resisted")
    if loc not in CAPACITY:return r(False,"No local storage")
    if not o:return r(False,"Item unavailable")
    if v=="store_item":
        if o["state"]!="carried" or o["owner"]!=cid:return r(False,"Item not carried")
        if used(w,cid,loc)+weight(o)>room_capacity(loc):return r(False,"Storage full")
        o.update(state="stored",stored_at=loc)
    elif v=="withdraw_item":
        if o["state"]!="stored" or o.get("stored_at")!=loc:return r(False,"Item not stored here")
        if not can_add(w,cid,weight(o)):return r(False,"Pack full")
        previous=o["owner"]
        o.update(state="carried",owner=cid);o.pop("stored_at",None)
        w.life_events.append({"type":"item_taken","minute":w.minute,"actor":cid,"object_id":oid,"previous_custodian":previous})
    else:
        if o["state"]!="stored" or o.get("stored_at")!=loc:return r(False,"Item not stored here")
        dest=a.get("destination")
        if dest==loc or dest not in locations(w,cid):return r(False,"Invalid freight destination")
        if used(w,cid,dest)+weight(o)>room_capacity(dest):return r(False,"Storage full")
        acc=w.settlement["accounts"][cid]
        if acc["coins"]<1:return r(False,"Insufficient money or stock")
        acc["coins"]-=1;w.settlement["market"]["coins"]+=1
        s["serial"]+=1
        seed=w.settlement["night_world"]["seed"]+s["serial"]
        risk=.1
        import night_world
        if night_world.form(w):risk=.25
        o.update(state="transit",owner=cid);o.pop("stored_at",None)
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
        if o.get("stored_at")==dest or used(w,recipient,dest)+weight(o)<=room_capacity(dest):o.update(owner=recipient,stored_at=dest)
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
    for o in w.objects.values():
        if "mark" in o and (not isinstance(o["mark"],str) or not 0<len(o["mark"])<=40):raise ValueError("Invalid physical mark")
        if o["state"]=="stored" and o.get("stored_at") not in CAPACITY:raise ValueError("Invalid physical storage")
    for loc,cap in CAPACITY.items():
        load=sum(weight(o) for o in local_items(w,loc))+sum(weight(w.objects[x]) for x,f in s["freight"].items() if f["destination"]==loc)
        if load>cap+1e-8:raise ValueError("Storage exceeds physical capacity")
