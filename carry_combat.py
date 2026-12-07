"""Laboratory physical containers, load and directional impact. No ownership protection."""
import random
import storage
from game import WILD
CONTAINERS={"lab_pack":{"name":"粗布背包","side":"rear","capacity":12},"lab_coat":{"name":"帶暗袋的布衣","side":"front","capacity":4}}
def setup(w,s,cid):
    pack=w.add("lab_pack",None,"carried",owner=cid,label="粗布背包")
    coat=w.add("lab_coat",None,"carried",owner=cid,label="帶暗袋的布衣")
    s.setdefault("equipment",{})[cid]=[pack,coat]
    s.setdefault("packed",{})
    # Every item retains its original object identity and holder.
    for oid,o in list(w.objects.items()):
        if o["owner"]!=cid or o["state"]!="carried" or oid in (pack,coat):continue
        for container in (coat,pack):
            if used(w,s,container)+storage.weight(o)<=CONTAINERS[w.objects[container]["kind"]]["capacity"]:
                s["packed"][oid]=container;break
    # A reproducible sample in the backpack even if all original rations fit the coat.
    oid=w.add("stone",None,"carried",owner=cid)
    s["packed"][oid]=pack
    w.sync()
def used(w,s,container):
    o=w.objects.get(container,{})
    return sum(storage.weight(w.objects[oid]) for oid,parent in s.get("packed",{}).items() if parent==container and oid in w.objects and w.objects[oid]["state"]=="carried" and w.objects[oid]["owner"]==o.get("owner"))
def load(w,s,cid):
    return storage.carried(w,cid),storage.capacity(w,cid)
def burden(w,s,cid):
    total,cap=load(w,s,cid)
    ratio=total/max(cap,1)
    return max(0,ratio-.35)
def transfer(w,s,cid,oid,container):
    o=w.objects.get(oid)
    if not o or o["state"]!="carried" or o["owner"]!=cid or oid in s.get("equipment",{}).get(cid,[]):return False
    if container is None:s["packed"].pop(oid,None);return True
    if container not in s.get("equipment",{}).get(cid,[]):return False
    dest=w.objects.get(container)
    if not dest or dest["state"]!="carried" or dest["owner"]!=cid:return False
    if s["packed"].get(oid)==container:return True
    if used(w,s,container)+storage.weight(o)>CONTAINERS[dest["kind"]]["capacity"]:return False
    s["packed"][oid]=container;return True
def pickup(w,s,cid,oid):
    o=w.objects.get(oid);pos=s["positions"].get(cid)
    if not o or not pos or o["state"]!="dropped" or o["location"]!=WILD or "tile" not in o or sum(abs(a-b) for a,b in zip(pos,o["tile"]))>1:return False
    if not storage.can_add(w,cid,storage.weight(o)):return False
    o.update(state="carried",owner=cid,location=None);o.pop("tile",None);s.get("packed",{}).pop(oid,None)
    w.sync();return True
def impact(w,s,cid,source,damage,roll=None):
    if damage<=0 or cid not in s["positions"] or cid not in s.get("equipment",{}):return []
    p=s["positions"][cid];face=s["facing"].get(cid,[1,0])
    dot=(source[0]-p[0])*face[0]+(source[1]-p[1])*face[1]
    side="front" if dot>0 else "rear" if dot<0 else "side"
    if side=="side":return []
    rng=random.Random(f"carry:{s['tick']}:{cid}:{source}:{damage}")
    chance=min(.65,.08+.025*damage)
    eligible=[]
    for oid,parent in list(s.get("packed",{}).items()):
        o=w.objects.get(oid);bag=w.objects.get(parent)
        if o and bag and o["owner"]==cid and o["state"]=="carried" and bag["owner"]==cid and bag["state"]=="carried" and CONTAINERS.get(bag["kind"],{}).get("side")==side:
            eligible.append(oid)
    if not eligible or (rng.random() if roll is None else roll)>=chance:return []
    oid=rng.choice(sorted(eligible));o=w.objects[oid]
    o.update(state="dropped",owner=None,location=w.characters[cid].location,tile=list(p));s["packed"].pop(oid,None)
    w.life_events.append({"type":"impact_drop","minute":w.minute,"actor":cid,"object_id":oid,"side":side})
    w.sync();return [oid]
def view(w,s,cid):
    containers=[]
    for oid in s.get("equipment",{}).get(cid,[]):
        o=w.objects.get(oid)
        if not o or o["state"]!="carried" or o["owner"]!=cid:continue
        spec=CONTAINERS[o["kind"]]
        containers.append({"id":oid,"name":o["label"],"side":spec["side"],"weight":storage.weight(o),"used":used(w,s,oid),"capacity":spec["capacity"]})
    items=[{"id":oid,"name":o["label"],"weight":storage.weight(o),"container":s.get("packed",{}).get(oid),"mark":o.get("mark")} for oid,o in w.objects.items() if o["state"]=="carried" and o["owner"]==cid and oid not in s.get("equipment",{}).get(cid,[])]
    total,cap=load(w,s,cid)
    return {"containers":containers,"items":items,"load":total,"capacity":cap,"burden":burden(w,s,cid)}
