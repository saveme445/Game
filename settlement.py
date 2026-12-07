"""Authoritative local economy and abstract RPG combat."""
from game import HOME,ROOMS,LODGE
from daily_life import interrupt
from copy import deepcopy
BUY={"seed":2,"food":3}
SELL={"seed":1,"food":2}
PLOTS=[(7+x,6+y) for y in range(6) for x in range(6)]

def owner_at(w,tile):
    import hunt
    ids=list(w.characters)
    owner=ids[((tile[1]-6)*6+tile[0]-7)*len(ids)//36]
    if hunt.stripped(w,owner):
        h=hunt.state(w)
        return next((x["recipient"] for x in h["loot"] if x["victim"]==owner),owner)
    return owner

def init(w,owner,new=False):
    if w.settlement is not None: return
    ids=list(w.characters)
    w.settlement={"home_owner":owner,"accounts":{cid:{"coins":30,"seed":12,"tax":0} for cid in ids},
                  "market":{"coins":600,"seed":144,"food":108},"treasury":0,
                  "threats":{},"attack_at":{},"guard_until":{}}
    for o in w.objects.values():
        if o["kind"]=="farm_plot":
            o["farm_owner"]=owner_at(w,o["tile"])
            o["crop"]="grain"
    if new:
        for tile in PLOTS:
            if tile[0]>=10: continue
            oid=w.add("farm_plot",HOME,"furniture",label="農田")
            w.objects[oid].update(tile=list(tile),farm_owner=owner_at(w,tile),crop="grain",
                                  ready_minute=w.minute+(tile[0]-7)*w.grow_minutes//3)
        for cid in ids:
            for _ in range(max(0,18-w.characters[cid].inventory.get("food",0))):
                w.add("food",None,"carried",owner=cid)
    beds=[o for o in w.objects.values() if o["kind"]=="bed"]
    for o in beds[1:]:
        o["location"]=LODGE
        o.pop("tile",None)
    for _ in range(max(0,len(ids)-len(beds))):
        w.add("bed",LODGE,"furniture",label="居民床鋪",use="rest")
    for cid,c in w.characters.items():
        if cid!=owner and c.location in ROOMS:
            c.location=LODGE
            interrupt(w.daily[cid],w.minute)
    for kind,label,tile in (("market","種子商店",(19,13)),("tax_office","糧稅徵收所",(23,13))):
        oid=w.add(kind,HOME,"furniture",label=label)
        w.objects[oid]["tile"]=list(tile)
    w.sync()

def account(w,actor): return w.settlement["accounts"][actor]
def view(w,actor):
    s=w.settlement
    import storage
    fields=[o for o in w.objects.values() if o["kind"]=="farm_plot" and o.get("farm_owner")==actor]
    return {**account(w,actor),"home_owner":s["home_owner"],"sleep_destination":storage.room(w,actor) if storage.state(w) else ROOMS[-1] if actor==s["home_owner"] else LODGE,
            "owned_plots":[{"id":o["id"],"crop":o.get("crop"),"ready":o.get("crop") is not None and w.minute>=o["ready_minute"]} for o in fields],
            "market":dict(s["market"]),"threat":deepcopy(s["threats"].get(actor)),
            "attack_ready":w.minute>=s["attack_at"].get(actor,0)}

def perform(w,actor,action):
    verb=action.get("action"); c=w.characters[actor]; acc=account(w,actor); s=w.settlement
    def result(ok,msg,minutes=0,**kw): return {"ok":ok,"message":msg,"minutes":minutes,**kw}
    def finish(msg,minutes=5,**kw):
        w.sync()
        if not w.realtime: w.advance_time(minutes,actor,verb)
        return result(True,msg,minutes,**kw)
    if verb not in ("sow","buy","sell","pay_tax","attack","guard","wake_other"): return None
    oid=action.get("object_id"); obj=w.objects.get(oid) if isinstance(oid,str) else None
    if verb=="sow":
        if c.location!=HOME or obj is None or obj["kind"]!="farm_plot" or obj.get("farm_owner")!=actor: return result(False,"Land belongs to another person")
        if obj.get("crop") is not None: return result(False,"Plot already planted")
        if acc["seed"]<1: return result(False,"No seeds")
        if c.stamina<3: return result(False,"Insufficient stamina")
        acc["seed"]-=1; c.stamina-=3
        obj.update(crop="grain",ready_minute=w.minute+15+w.grow_minutes)
        return finish("Seed planted",15)
    if verb in ("buy","sell","pay_tax"):
        kind="tax_office" if verb=="pay_tax" else "market"
        if obj is None or obj["kind"]!=kind or obj["location"]!=c.location: return result(False,"Visit the relevant office")
        if verb=="pay_tax":
            qty=min(acc["tax"],c.inventory.get("food",0))
            if qty<=0: return result(False,"No payable crop tax")
            food=[o for o in w.objects.values() if o["kind"]=="food" and o["owner"]==actor and o["state"]=="carried"][:qty]
            for o in food: del w.objects[o["id"]]
            acc["tax"]-=qty; s["treasury"]+=qty
            return finish("Crop tax paid",5,produced=qty)
        item=action.get("item")
        if not isinstance(item,str) or item not in BUY: return result(False,"Unknown market item")
        market=s["market"]
        if verb=="buy":
            cost=BUY[item]
            if acc["coins"]<cost or market[item]<1: return result(False,"Insufficient money or stock")
            import storage
            if item=="food" and not storage.can_add(w,actor,1): return result(False,"Pack full")
            acc["coins"]-=cost; market["coins"]+=cost; market[item]-=1
            if item=="seed": acc["seed"]+=1
            else: w.add("food",None,"carried",owner=actor)
        else:
            cost=SELL[item]
            if market["coins"]<cost or (acc["seed"] if item=="seed" else c.inventory.get("food",0))<1: return result(False,"Insufficient goods or market money")
            acc["coins"]+=cost; market["coins"]-=cost; market[item]+=1
            if item=="seed": acc["seed"]-=1
            else: del w.objects[next(o["id"] for o in w.objects.values() if o["kind"]=="food" and o["owner"]==actor and o["state"]=="carried")]
        return finish("Trade completed")
    if verb=="guard":
        if c.stamina<2: return result(False,"Insufficient stamina")
        c.stamina-=2; s["guard_until"][actor]=w.minute+10
        return finish("Guard raised",2)
    target=action.get("target")
    other=w.characters.get(target) if isinstance(target,str) else None
    if other is None or target==actor or other.hp<=0 or other.location!=c.location: return result(False,"Target unavailable")
    if verb=="wake_other":
        if w.current_activity(target)=="awake": return result(False,"Already awake")
        interrupt(w.daily[target],w.minute)
        from manor import cancel
        cancel(w,target)
        w.life_events.append({"type":"interruption","actor":actor,"target":target,"minute":w.minute})
        return finish("Rest interrupted",1)
    if w.minute<s["attack_at"].get(actor,0): return result(False,"Attack cooldown")
    if c.stamina<8: return result(False,"Insufficient stamina")
    c.stamina-=8
    damage=max(1,round(6+.15*c.effective("STR")-.07*other.effective("CON")))
    if s["guard_until"].get(target,0)>w.minute: damage=max(1,damage//2)
    other.hp=max(0,other.hp-damage)
    interrupt(w.daily[target],w.minute)
    from manor import cancel
    cancel(w,target)
    s["attack_at"][actor]=w.minute+5
    s["threats"][target]={"actor":actor,"minute":w.minute,"damage":damage}
    rel=w.bonds.setdefault(target,{}).setdefault(actor,{"affinity":0.,"trust":0.,"gifts":0,"roles":[]})
    rel["affinity"]=max(-100,rel["affinity"]-15); rel["trust"]=max(-100,rel["trust"]-20)
    w.life_events.append({"type":"attack","actor":actor,"target":target,"minute":w.minute,"damage":damage})
    return finish("Attack landed",5,damage=damage,target_hp=other.hp)

def validate(w,s):
    if not isinstance(s,dict) or s.get("home_owner") not in w.characters or set(s.get("accounts",{}))!=set(w.characters): raise ValueError("Invalid settlement")
    for acc in [*s["accounts"].values(),s["market"]]:
        if not isinstance(acc,dict) or any(type(v) is not int or v<0 for v in acc.values()): raise ValueError("Invalid economy balance")
    if any(set(a)!={"coins","seed","tax"} for a in s["accounts"].values()) or set(s["market"])!={"coins","seed","food"}: raise ValueError("Invalid account keys")
    if type(s["treasury"]) is not int or s["treasury"]<0: raise ValueError("Invalid treasury")
    for o in w.objects.values():
        if o["kind"]=="farm_plot" and (o.get("farm_owner") not in w.characters or o.get("crop") not in (None,"grain")): raise ValueError("Invalid plot")
    if "storage" in s:
        import storage
        storage.validate(w,s["storage"])
    if "night_world" in s:
        import night_world
        night_world.validate(w,s["night_world"])
    if "hunt" in s:
        import hunt
        hunt.validate(w,s["hunt"])
    if "parcel" in s:
        import opportunities
        opportunities.validate(w,s["parcel"])
    if "manor" in s:
        import manor
        manor.validate(w,s["manor"])
    return deepcopy(s)
