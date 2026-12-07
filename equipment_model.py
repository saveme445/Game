"""Provisional physical equipment: references to existing carried objects, never ownership rights.
Damage modifiers and timing are test balance, not final canon.
"""
WEAPONS={
 "stone":{"name":"手持石頭","reach":1,"cost":1.1,"time":1.15,"power":1.2,"wide":False},
 "wood":{"name":"手持木材","reach":2,"cost":1.15,"time":1.1,"power":1.12,"wide":False},
 "short_sword":{"name":"短劍","reach":2,"cost":1.0,"time":.9,"power":1.45,"wide":True},
 "spear":{"name":"長槍","reach":3,"cost":1.15,"time":1.2,"power":1.35,"wide":False},
 "greatsword":{"name":"大劍","reach":2,"cost":1.45,"time":1.4,"power":1.85,"wide":True},
 "dagger":{"name":"匕首","reach":1,"cost":.65,"time":.65,"power":.85,"wide":False},
 "staff":{"name":"法杖","reach":2,"cost":.9,"time":1.05,"power":.8,"wide":False},
 "bow":{"name":"弓","reach":1,"cost":1.0,"time":1.0,"power":1.0,"wide":False}}
ARMOR={"padded_coat":{"name":"厚布護衣","incoming":.78},"lab_coat":{"name":"布衣","incoming":.96}}
def slots(s,cid):return s.setdefault("worn",{}).setdefault(cid,{})
def object_for(w,s,cid,slot):
    oid=slots(s,cid).get(slot);o=w.objects.get(oid)
    table=WEAPONS if slot=="weapon" else ARMOR
    if o and o["owner"]==cid and o["state"]=="carried" and o["kind"] in table:return o
    slots(s,cid).pop(slot,None);return None
def equip(w,s,cid,slot,oid):
    if slot not in ("weapon","armor") or cid not in w.characters or w.characters[cid].hp<=0:return False
    if oid is None:slots(s,cid).pop(slot,None);return True
    if not isinstance(oid,str):return False
    o=w.objects.get(oid);table=WEAPONS if slot=="weapon" else ARMOR
    if not o or o["owner"]!=cid or o["state"]!="carried" or o["kind"] not in table:return False
    slots(s,cid)[slot]=oid
    s.get("packed",{}).pop(oid,None)
    return True
def attack(w,s,cid,base):
    o=object_for(w,s,cid,"weapon")
    if not o:return (*base,None,False)
    p=WEAPONS[o["kind"]];cost,windup,recovery,reach,power=base
    return (max(1,round(cost*p["cost"])),max(1,round(windup*p["time"])),max(2,round(recovery*p["time"])),1 if o["kind"]=="dagger" else max(reach,p["reach"]),power*p["power"],o["id"],p["wide"])
def valid_attack(w,s,cid,p):
    if not p.get("weapon"):return True
    o=object_for(w,s,cid,"weapon")
    return o is not None and o["id"]==p["weapon"]
def protection(w,s,cid):
    o=object_for(w,s,cid,"armor")
    return ARMOR[o["kind"]]["incoming"] if o else 1.0
def view(w,s,cid):
    result=[]
    for slot,table in (("weapon",WEAPONS),("armor",ARMOR)):
        worn=object_for(w,s,cid,slot)
        available=[]
        for o in w.objects.values():
            if o["state"]=="carried" and o["owner"]==cid and o["kind"] in table:
                spec=table[o["kind"]]
                desc=(f"射程 {spec['reach']} 格｜傷害 ×{spec['power']:.2f}｜動作時間 ×{spec['time']:.2f}" if slot=="weapon" else f"承傷 ×{spec['incoming']:.2f}")
                available.append({"id":o["id"],"name":o["label"],"detail":desc})
        result.append({"slot":slot,"name":"武器" if slot=="weapon" else "防具","equipped":worn["id"] if worn else None,"label":worn["label"] if worn else ("徒手" if slot=="weapon" else "未裝備"),"available":available})
    return result
def validate(w,s):
    data=s.get("worn",{})
    if not isinstance(data,dict) or not set(data)<=set(w.characters):raise ValueError("Invalid worn equipment")
    for cid,entry in data.items():
        if not isinstance(entry,dict) or not set(entry)<={"weapon","armor"} or any(not isinstance(v,str) for v in entry.values()):raise ValueError("Invalid worn slots")
        for slot in list(entry):object_for(w,s,cid,slot)
