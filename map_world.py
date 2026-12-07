"""Object-based local world; legacy World remains available for old tests/GUI."""
from dataclasses import asdict
from copy import deepcopy
import json
from behavior import evolve
from thought_network import new_mind, attention, remember, validate_mind, received_events, acknowledge_received
from game import Character, World, HOME, WILD, ROOMS, ITEMS, LODGE
import settlement as st
import opportunities as opp
import night_world as night
import hunt
import storage
import world_drops
import manor
from spatial_slots import assign_slots
import daily_life as dl

LIVING, KITCHEN, BATH, BED = ROOMS
PLACES = {HOME:"家門口", WILD:"荒野", LIVING:"客廳", KITCHEN:"廚房", BATH:"廁所", BED:"臥室", LODGE:"居民宿舍"}
LINKS = {HOME:(WILD,LIVING), WILD:(HOME,), LIVING:(HOME,KITCHEN,BATH,BED),
         KITCHEN:(LIVING,), BATH:(LIVING,), BED:(LIVING,), LODGE:(HOME,)}
FURNITURE = [(LIVING,"sofa","沙發","rest"),(LIVING,"table","桌子",None),
             (KITCHEN,"stove","爐灶",None),(KITCHEN,"counter","料理台",None),
             (BATH,"toilet","馬桶",None),(BATH,"sink","洗手台",None),
             (BED,"bed","床","rest"),(BED,"wardrobe","衣櫃",None)]
ITEM_NAMES = {"food":"食物","stone":"石頭","wood":"木材","ridgeback_scale":"棘脊獵獸鱗片","ridgeback_hide":"棘脊獵獸獸皮","short_sword":"短劍","spear":"長槍","padded_coat":"厚布護衣"}
FARM_CAPACITY=36
FARM_BATCHES=(1,3,9)
FARM_GROW_MINUTES=480
FARM_YIELD=4


class MapWorld(World):
    def __init__(self, characters, survival=False):
        super().__init__(characters)
        self.survival=survival
        # Player client owns the clock; legacy tests retain action-based time.
        self.realtime=False
        self.living=False
        self.daily={}
        self.settlement=None
        self.projects=[]
        self.objects = {}
        self.serial = 0
        self.bonds = {}
        self.life_events = []
        self.minds = {cid:new_mind() for cid in self.characters}
        for kind, count in (("stone",2),("food",12),("wood",12)):
            for i in range(count):
                self.add(kind,WILD,"natural",size=(.65,1.4)[i%2] if kind=="stone" else 1)
        for loc,kind,label,use in FURNITURE:
            self.add(kind,loc,"furniture",label=label,use=use)
        for c in self.characters.values():
            for item, count in c.inventory.items():
                for _ in range(count):
                    self.add(item,None,"carried",owner=c.id)
        self.sync()

    @property
    def grow_minutes(self): return dl.GROW_MINUTES if self.living else FARM_GROW_MINUTES

    def enable_living(self,new=False):
        if self.living: return
        self.living=True
        self.daily={cid:dl.new_state() for cid in self.characters}
        if new:
            self.minute=480
            for _ in range(max(0,len(self.characters)-1)): self.add("bed",BED,"furniture",label="床",use="rest")
            for cid in self.characters:
                for _ in range(5): self.add("food",None,"carried",owner=cid)
            self.sync()

    def destinations(self,actor):
        loc=self.characters[actor].location
        choices=list(LINKS[loc])
        if self.settlement is not None and loc==HOME:
            choices.append(LODGE)
            if actor!=self.settlement["home_owner"] or hunt.stripped(self,actor): choices.remove(LIVING)
        if hunt.active(self,actor): choices=[d for d in choices if d!=HOME]
        return choices

    def enable_settlement(self,owner,new=False):
        st.init(self,owner,new)

    def current_activity(self,actor):
        return dl.active(self.daily[actor],self.minute) if self.living else "awake"

    def add(self,kind,loc,state,size=1,owner=None,label=None,use=None):
        self.serial+=1
        oid=f"o{self.serial}"
        self.objects[oid]={"id":oid,"kind":kind,"label":label or ITEM_NAMES.get(kind,kind),
                           "location":loc,"state":state,"size":size,"owner":owner,"use":use}
        return oid

    def sync(self):
        from arena_grid import dimensions
        spatial=(self.settlement or {}).get('hunt',{}).get('spatial',{})
        assign_slots(self.objects,HOME,{WILD:dimensions(spatial)})
        self.ground={loc:{} for loc in LINKS}
        for c in self.characters.values():
            c.inventory={}
        for o in self.objects.values():
            kind=o["kind"]
            if o["state"] in ("natural","dropped"):
                d=self.ground[o["location"]]
            elif o["state"]=="carried":
                d=self.characters[o["owner"]].inventory
            else:
                continue
            d[kind]=d.get(kind,0)+1

    def observe(self,actor):
        c=self.characters[actor]
        own={k:v for k,v in asdict(c).items() if k!="luck"}
        obs = {"minute":self.minute,"location":c.location,"self":own,
                "nearby":[{"id":x.id,"name":x.name} for x in self.characters.values() if x.id!=actor and x.location==c.location and x.hp>0],
                "ground":dict(self.ground[c.location]),"objects":[deepcopy(o) for o in self.objects.values() if o["location"]==c.location],
                "carried_objects":[deepcopy(o) for o in self.objects.values() if o["owner"]==actor and o["state"]=="carried"],
                "relationships":deepcopy(self.bonds.get(actor,{})),
                "destinations":self.destinations(actor),"actions":["observe","move","gather","pick_up","drop","give","eat","rest","wait","inspect","use","talk","promise"] if c.hp>0 else ["observe"]}
        if self.survival and c.hp>0:
            plots=[o for o in self.objects.values() if o["kind"]=="farm_plot"]
            if self.settlement is not None: plots=[o for o in plots if o.get("farm_owner")==actor]
            capacity=sum(st.owner_at(self,p)==actor for p in st.PLOTS) if self.settlement is not None else FARM_CAPACITY
            ready=[o for o in plots if self.minute>=o["ready_minute"] and (self.settlement is None or o.get("crop") is not None)]
            obs["actions"]+=["farm","harvest","propose","seize_food"]
            obs["can_prepare_plot"]=c.location==HOME and len(plots)<capacity
            obs["plot_ready"]=c.location==HOME and bool(ready)
            obs["food_production"]={"location":HOME,"capacity":capacity,"planted":len(plots),
                "free":capacity-len(plots),"ready":len(ready),
                "next_ready_minute":min((o["ready_minute"] for o in plots if o["ready_minute"]>self.minute),default=None),
                "yield_per_plot":FARM_YIELD,"grow_minutes":self.grow_minutes,
                "farm_batches":[n for n in FARM_BATCHES if c.location==HOME and n<=capacity-len(plots) and 8*n<=c.stamina],
                "harvest_batches":[n for n in FARM_BATCHES if c.location==HOME and n<=len(ready) and 8*n<=c.stamina]}
        if self.living:
            obs["daily"]={**self.daily[actor],"activity":self.current_activity(actor),"phase":dl.phase(self.minute)}
            occupied={d["object_id"] for cid,d in self.daily.items() if cid!=actor and self.current_activity(cid)!="awake"}
            obs["sleep_beds"]=[o["id"] for o in obs["objects"] if o["kind"]=="bed" and o["id"] not in occupied]
            obs["occupied_furniture"]=list(occupied-{None})
            obs["room_routes"]={"bedroom":BED,"living_room":LIVING,"wilderness":WILD,"farm":HOME}
            if c.hp>0: obs["actions"]+=["sleep","wake"]
        if self.settlement is not None:
            obs["economy"]=st.view(self,actor)
            if manor.state(self): obs["manor"]=manor.view(self,actor)
            parcel=opp.view(self,actor)
            if parcel: obs["parcel"]=parcel
            n=night.view(self,actor)
            if n: obs["night_world"]=n
            h=hunt.view(self,actor)
            if h: obs["hunt"]=h
            inv=storage.view(self,actor)
            if inv: obs["storage"]=inv
        if self.settlement is not None: obs["incoming_interactions"]=received_events(self.minds[actor])
        obs["thought_context"]=attention(self.minds[actor],obs)
        return obs

    def acknowledge_interactions(self,actor,ids):
        acknowledge_received(self.minds[actor],ids)

    def gift_impression(self,giver,receiver,item):
        """Initial subjective appraisal only; never creates romance automatically."""
        c=self.characters[receiver]
        rel=self.bonds.setdefault(receiver,{}).setdefault(giver,{"affinity":0.0,"trust":0.0,"gifts":0,"roles":[]})
        relevant=any(item in k.lower() for k in c.interests)
        need=item=="food" and c.hunger>=20
        independence=c.personality["independence"]/100
        agree=c.personality["agreeableness"]/100
        delta=(2*agree+2*int(relevant or need)-3*independence)/(1+rel["gifts"]/3)
        rel["affinity"]=max(-100,min(100,rel["affinity"]+delta))
        rel["gifts"]+=1
        self.life_events.append({"type":"gift","minute":self.minute,"giver":giver,"receiver":receiver,"item":item,"affinity_delta":delta})

    def act(self,actor,action):
        outcome=self._act(actor,action)
        if outcome["ok"] and isinstance(action,dict) and actor in self.minds:
            target=action.get("target")
            other=self.characters[target].name if isinstance(target,str) and target in self.characters else ""
            remember(self.minds[actor],self.minute,action,outcome,other)
            if action.get("action") in ("talk","give","promise","seize_food","attack","wake_other","manor_demand","manor_punish","manor_refuse","manor_serve","parcel_return","snatch_item") and isinstance(target,str) and target in self.minds:
                remember(self.minds[target],self.minute,action,outcome,self.characters[actor].name,"received")
        if self.settlement is not None:
            opp.update(self)
            hunt.update(self)
            if hunt.state(self): world_drops.release_dead(self)
            night.update(self)
            import alpha_story
            alpha_story.on_action(self,actor,action,outcome)
        return outcome

    def _act(self,actor,action):
        def result(ok,msg,minutes=0,**kwargs):
            return {"ok":ok,"message":msg,"minutes":minutes,**kwargs}
        if not isinstance(actor,str) or actor not in self.characters or not isinstance(action,dict):
            return result(False,"Invalid actor/action")
        c=self.characters[actor]; verb=action.get("action")
        if verb=="observe": return result(True,"Observed",observation=self.observe(actor))
        if c.hp<=0: return result(False,"Character cannot act")
        if self.living and self.current_activity(actor)!="awake" and verb not in ("wake","inspect","talk","manor_refuse"):
            return result(False,"Finish or interrupt current rest first")
        if self.living and self.current_activity(actor)=="sleep" and verb=="talk": return result(False,"Character is asleep")
        if self.settlement is not None:
            extra=storage.perform(self,actor,action)
            if extra is not None:
                if extra["ok"] and not self.realtime: self.advance_time(extra["minutes"],actor,verb)
                return extra
            extra=hunt.perform(self,actor,action)
            if extra is not None: return extra
            extra=night.perform(self,actor,action)
            if extra is not None:
                if extra["ok"] and not self.realtime: self.advance_time(extra["minutes"],actor,verb)
                return extra
            extra=opp.perform(self,actor,action)
            if extra is not None: return extra
            extra=manor.perform(self,actor,action)
            if extra is not None: return extra
            extra=st.perform(self,actor,action)
            if extra is not None: return extra
        oid=action.get("object_id")
        obj=self.objects.get(oid) if isinstance(oid,str) else None
        item=action.get("item")
        target=action.get("target")
        qty=action.get("quantity",1)
        if type(qty) is not int or qty!=1: return result(False,"Only one object per action")
        mins,cost=0,0
        produced=0
        units=0
        conflict=None
        if verb=="move":
            dest=action.get("destination")
            if dest not in self.destinations(actor): return result(False,"Not an adjacent location or private residence")
            mins,cost=(30,5) if WILD in (dest,c.location) else (2,0)
        elif verb=="wake":
            if not self.living or self.current_activity(actor)=="awake": return result(False,"Already awake")
            dl.interrupt(self.daily[actor],self.minute)
            manor.cancel(self,actor)
            return result(True,"Activity interrupted")
        elif verb=="sleep":
            if not self.living or obj is None or obj["kind"]!="bed" or obj["location"]!=c.location: return result(False,"Suitable bed required")
            if any(d["object_id"]==oid and self.current_activity(cid)!="awake" for cid,d in self.daily.items() if cid!=actor): return result(False,"Furniture occupied")
            mins=480
        elif verb in ("gather","pick_up","inspect","use"):
            if obj is None or obj["location"]!=c.location: return result(False,"Object not present")
            if verb=="inspect":
                label=obj["label"]+("｜上方有個記號：「"+obj["mark"]+"」" if obj.get("mark") else "")
                return result(True,label,object_label=label)
            if verb=="use":
                if obj["state"]!="furniture" or obj["use"]!="rest": return result(False,"No active use yet")
                mins=60
                if self.living and any(d["object_id"]==oid and self.current_activity(cid)!="awake" for cid,d in self.daily.items() if cid!=actor): return result(False,"Furniture occupied")
            else:
                expected="natural" if verb=="gather" else "dropped"
                if obj["state"]!=expected: return result(False,"Wrong object interaction")
                if not storage.can_add(self,actor,storage.weight(obj)): return result(False,"Pack full")
                mins,cost=(15,4) if verb=="gather" else (5,1)
        elif verb in ("drop","give","eat"):
            if verb=="eat": item="food"
            if item not in ITEMS: return result(False,"Unknown item")
            if oid is not None:
                if obj is None or obj["owner"]!=actor or obj["kind"]!=item or obj["state"]!="carried": return result(False,"Item not carried")
            else:
                obj=next((o for o in self.objects.values() if o["owner"]==actor and o["kind"]==item and o["state"]=="carried"),None)
            if obj is None: return result(False,"Item unavailable")
            if verb=="give" and (not isinstance(target,str) or target not in self.characters or target==actor or self.characters[target].location!=c.location or self.characters[target].hp<=0):
                return result(False,"Recipient unavailable")
            if verb=="give" and not storage.can_add(self,target,storage.weight(obj)): return result(False,"Pack full")
            mins=15 if verb=="eat" else 10
        elif verb in ("talk","promise"):
            speech=action.get("text")
            if not isinstance(target,str) or target not in self.characters or target==actor or self.characters[target].location!=c.location or self.characters[target].hp<=0:
                return result(False,"Recipient unavailable")
            if not isinstance(speech,str) or not speech.strip() or len(speech)>240:
                return result(False,"Speech must be 1-240 characters")
            mins=5
        elif verb in ("farm","harvest","propose"):
            if not self.survival: return result(False,"Project system disabled")
            plots=[o for o in self.objects.values() if o["kind"]=="farm_plot"]
            if self.settlement is not None: plots=[o for o in plots if o.get("farm_owner")==actor]
            capacity=sum(st.owner_at(self,p)==actor for p in st.PLOTS) if self.settlement is not None else FARM_CAPACITY
            if verb=="propose":
                speech=action.get("text")
                if not isinstance(speech,str) or not speech.strip() or len(speech)>240: return result(False,"Proposal must be 1-240 characters")
                mins=15
            else:
                if c.location!=HOME: return result(False,"Farm is at house exterior")
                units=action.get("units",1)
                if type(units) is not int or units not in FARM_BATCHES: return result(False,"Batch must be 1, 3 or 9 plots")
                ready=sorted((o for o in plots if self.minute>=o["ready_minute"] and (self.settlement is None or o.get("crop") is not None)),key=lambda o:(o["ready_minute"],o["id"]))
                if verb=="harvest" and oid is not None:
                    if self.settlement is not None and obj is not None and obj.get("farm_owner")!=actor: return result(False,"Land belongs to another person")
                    if units!=1 or obj not in ready: return result(False,"Not enough mature plots")
                    ready=[obj]
                if verb=="farm" and units>capacity-len(plots): return result(False,"Not enough free land")
                if verb=="farm" and "tile" in action:
                    tile=action["tile"]
                    if units!=1 or not isinstance(tile,list) or len(tile)!=2 or any(type(v) is not int for v in tile) or not (7<=tile[0]<=12 and 6<=tile[1]<=11): return result(False,"Invalid farm tile")
                    if self.settlement is not None and st.owner_at(self,tile)!=actor: return result(False,"Land belongs to another person")
                    if any(o["location"]==HOME and o.get("tile")==tile for o in self.objects.values()): return result(False,"Not enough free land")
                if self.settlement is not None and verb=="farm":
                    occupied={tuple(o["tile"]) for o in self.objects.values() if o["location"]==HOME and "tile" in o}
                    available=[p for p in st.PLOTS if st.owner_at(self,p)==actor and p not in occupied]
                    if "tile" in action: available=[tuple(action["tile"])]
                    if len(available)<units: return result(False,"Not enough free land")
                if verb=="harvest" and units>len(ready): return result(False,"Not enough mature plots")
                if verb=="harvest" and not storage.can_add(self,actor,units*(3 if manor.state(self) and actor==manor.state(self)["tenant"] else 4)): return result(False,"Pack full")
                mins,cost=(60*units,8*units) if verb=="farm" else (30*units,8*units)
        elif verb=="seize_food":
            if not self.survival: return result(False,"Conflict system disabled")
            if not isinstance(target,str) or target not in self.characters or target==actor: return result(False,"Invalid target")
            opponent=self.characters[target]
            if opponent.location!=c.location or opponent.hp<=0: return result(False,"Target unavailable")
            # Abstract fictional contest; no tactics or real-world violence model.
            score=lambda x:x.effective("STR")*0.5+x.stamina*0.3+x.hp*0.2
            won=score(c)>score(opponent)
            mins,cost=10,8
        elif verb in ("rest","wait"):
            mins=60 if verb=="rest" else 30
        else: return result(False,"Unknown action")
        if c.stamina<cost: return result(False,"Insufficient stamina")
        c.stamina-=cost
        label=obj["label"] if obj else ""
        if verb=="move": c.location=dest
        elif verb in ("gather","pick_up"): obj.update(location=None,state="carried",owner=actor)
        elif verb=="drop":
            obj.pop("tile",None)
            obj.update(location=c.location,state="dropped",owner=None)
        elif verb=="give": obj["owner"]=target
        elif verb=="eat":
            del self.objects[obj["id"]]
            c.hunger=max(0,c.hunger-30)
        elif verb=="farm":
            for i in range(units):
                oid=self.add("farm_plot",HOME,"furniture",label="農田")
                self.objects[oid]["ready_minute"]=self.minute+mins+self.grow_minutes
                if "tile" in action: self.objects[oid]["tile"]=list(action["tile"])
                if self.settlement is not None:
                    self.objects[oid].update(tile=list(available[i]),farm_owner=actor,crop=None,ready_minute=0)
        elif verb=="harvest":
            rent=manor.collect_rent(self,actor,units)
            for _ in range(FARM_YIELD*units-rent): self.add("food",None,"carried",owner=actor)
            for plot in ready[:units]:
                if self.settlement is not None: plot.update(crop=None,ready_minute=0)
                else: plot["ready_minute"]=self.minute+mins+self.grow_minutes
            if self.settlement is not None: st.account(self,actor)["tax"]+=units
            produced=FARM_YIELD*units-rent
        elif verb=="talk" and self.settlement is not None:
            if self.current_activity(target)=="relax": dl.interrupt(self.daily[target],self.minute)
        elif verb=="seize_food":
            # Fixed abstract game costs; the defender can resist, and no food is created.
            c.hp=max(0,c.hp-(2 if won else 5))
            opponent.hp=max(0,opponent.hp-(5 if won else 2))
            opponent.stamina=max(0,opponent.stamina-4)
            food=next((o for o in self.objects.values() if o["owner"]==target and o["kind"]=="food" and o["state"]=="carried"),None)
            transferred=int(won and food is not None and c.hp>0 and storage.can_add(self,actor,storage.weight(food)))
            if transferred: food["owner"]=actor
            conflict={"won":won,"transferred":transferred,"target":target}
            rel=self.bonds.setdefault(target,{}).setdefault(actor,{"affinity":0.0,"trust":0.0,"gifts":0,"roles":[]})
            rel["affinity"]=max(-100,rel["affinity"]-10)
            rel["trust"]=max(-100,rel["trust"]-15)
            self.life_events.append({"type":"food_conflict","minute":self.minute+mins,"actor":actor,**conflict})
        elif verb=="propose":
            self.projects.append({"actor":actor,"minute":self.minute+mins,"text":speech,"status":"pending_review"})
        elif verb in ("rest","use","sleep"):
            if self.living:
                self.daily[actor].update(activity="sleep" if verb=="sleep" else "relax",until=self.minute+mins,object_id=oid)
            else:
                c.stamina=min(c.max_stamina,c.stamina+(10 if c.location==WILD else 20))
        if not self.realtime:
            self.advance_time(mins,actor,verb)
        elif not self.living and verb in ("rest","use") and c.hunger<40:
            c.hp=min(100,c.hp+mins/60)
        if verb=="give": self.gift_impression(actor,target,item)
        self.sync()
        message=verb+" completed" if conflict is None else ("Food seized" if conflict["transferred"] else ("No food obtained" if conflict["won"] else "Defender resisted"))
        return result(True,message,mins,object_label=label,produced=produced,units=units,conflict=conflict)

    def advance_time(self,mins,actor=None,verb=None):
        if type(mins) is not int or mins<0: raise ValueError("Invalid elapsed minutes")
        if night.state(self) and mins>0:
            # Exact boundaries and bounded substeps even in accelerated simulations.
            remaining=mins
            while remaining:
                h=self.minute%1440
                boundary=min((b-h for b in (300,1080,1200,1440) if b>h),default=1440-h)
                dt=min(remaining,5,boundary)
                self._advance_segment(dt,actor,verb)
                remaining-=dt
            return
        self._advance_segment(mins,actor,verb)

    def _advance_segment(self,mins,actor=None,verb=None):
        previous=self.minute
        self.minute+=mins
        manor.advance(self,previous)
        for x in self.characters.values():
            if self.survival and x.hp<=0: continue
            scale=16 if self.settlement is not None else 30
            raw=x.hunger+mins/scale
            if self.survival:
                # Fictional health units; damage accrues only during time at the hunger cap.
                starvation_minutes=max(0,(raw-100)*scale)
                x.hp=max(0,x.hp-starvation_minutes/60*2)
                if not self.living and x.id==actor and verb in ("rest","use") and raw<40:
                    x.hp=min(100,x.hp+mins/60)
            x.hunger=min(100,raw)
            if self.living and x.hp>0: dl.advance(x,self.daily[x.id],previous,self.minute)
        if self.settlement is not None:
            storage.advance(self)
            night.exposure(self,previous,self.minute)
            hunt.update(self)
            hunt.encounter(self)
            if hunt.state(self):
                world_drops.release_dead(self)
                hunt.update(self)
            night.update(self)
            opp.update(self)
            import alpha_story
            alpha_story.update(self)


    def dumps(self):
        return json.dumps({"version":2,"minute":self.minute,"serial":self.serial,"objects":self.objects,
                           "characters":[asdict(c) for c in self.characters.values()],
                           "bonds":self.bonds,"life_events":self.life_events,"minds":self.minds,"survival":self.survival,"projects":self.projects,"living":self.living,"daily":self.daily,"settlement":self.settlement},allow_nan=False)

    @classmethod
    def loads(cls,data):
        s=json.loads(data)
        if s.get("version")!=2: raise ValueError("This map requires a version 2 save; old saves use game_gui.py or the old client")
        if type(s["minute"]) is not int or s["minute"]<0 or type(s["serial"]) is not int or s["serial"]<0:
            raise ValueError("Invalid time or object counter")
        w=cls([Character(**c) for c in s["characters"]],survival=s.get("survival",False))
        w.projects=s.get("projects",[])
        w.living=s.get("living",False)
        if w.living:
            if set(s.get("daily",{}))!=set(w.characters): raise ValueError("Invalid daily owners")
            w.daily={cid:dl.validate(d) for cid,d in s["daily"].items()}
        if not w.characters: raise ValueError("Empty world")
        w.objects=s["objects"]; w.serial=s["serial"]
        for oid,o in w.objects.items():
            if oid!=o["id"] or not oid.startswith("o") or not oid[1:].isdigit() or int(oid[1:])>w.serial: raise ValueError("Invalid object ID")
            if o["kind"]=="farm_plot" and (type(o.get("ready_minute")) is not int or o["ready_minute"]<0): raise ValueError("Invalid crop timer")
            state=o["state"]
            if state not in ("natural","dropped","carried","furniture","stored","transit"): raise ValueError("Invalid object state")
            if state in ("carried","stored","transit"):
                if state=="stored" and o.get("stored_at") not in LINKS: raise ValueError("Invalid storage location")
                if o["owner"] not in w.characters or o["location"] is not None or o["kind"] not in ITEMS: raise ValueError("Invalid carried object")
            elif o["owner"] is not None or o["location"] not in LINKS or (state!="furniture" and o["kind"] not in ITEMS):
                raise ValueError("Invalid scene object")
        if sum(o["kind"]=="farm_plot" for o in w.objects.values())>FARM_CAPACITY: raise ValueError("Too many farm plots")
        w.minute=s["minute"]; w.bonds=s["bonds"]; w.life_events=s["life_events"]
        if "minds" in s:
            if not isinstance(s["minds"],dict) or set(s["minds"])!=set(w.characters): raise ValueError("Invalid mind owners")
            w.minds={cid:validate_mind(m) for cid,m in s["minds"].items()}
        if s.get("settlement") is not None: w.settlement=st.validate(w,s["settlement"])
        if any(o["state"] in ("stored","transit") for o in w.objects.values()) and not storage.state(w): raise ValueError("Missing storage ledger")
        w.sync()
        return w
