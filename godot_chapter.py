"""Authoritative chapter session. No lab spell/gear grants or hidden model calls."""
import json
from pathlib import Path
from game import HOME,WILD
from map_world import MapWorld,PLACES
from scenario_tree import start
import alpha_story,hunt,night_world,manor,walk_scene as ws,spatial_combat as sc
import lab_catalog,carry_combat as carry,basic_agent

LABELS={"move":"前往","talk":"交談","manor_serve":"接受勞役","manor_refuse":"拒絕勞役","farm":"開墾","sow":"播種","harvest":"收成","buy":"購買","sell":"出售","pay_tax":"繳納糧稅","gather":"採集","pick_up":"拾取","inspect":"查看","sleep":"睡覺","use":"使用","eat":"進食","rest":"休息","wake":"結束休息／工作","learn_night":"學習夜間知識","parcel_recover":"帶走糧袋","parcel_return":"歸還糧袋","parcel_keep":"打開糧袋"}
class Chapter:
    def __init__(self,save_dir=None,seed=42):
        self.actor="a";self.save_dir=Path(save_dir) if save_dir else None
        self.w=start(seed,480);alpha_story.enable_extended(self.w);sc.enable(self.w)
        self.w.realtime=True
        self.local={};self.ticks=0;self.seq=0;self.speed=1;self.intent=(0,0);self.deadline=0
        self.last_move=-10;self.notice="第一章：黎明之前。18:00 狩獵開始。I 查看身邊可進行的行動。"
        self.dialog=None;self.npc_ready={};self.npc_plans={};self.facing=[1,0]
        self.last_location=self.hero.location
        self.local[self.actor]=[self.hero.location,list(ws.SPAWN)]
        self.init_combat()
    @property
    def hero(self):return self.w.characters[self.actor]
    def init_combat(self):
        s=sc.state(self.w);s["responsive"]=True;s.setdefault("hostile",{})
    def combat(self):return self.hero.location==WILD and sc.active(self.w)
    def scene(self):
        w=self.w;loc=self.hero.location;scene=ws.layout(w,loc)
        for cid,pos in list(scene["people"].items()):
            old=self.local.get(cid)
            if old is None or old[0]!=loc:self.local[cid]=[loc,list(pos)]
            scene["people"][cid]=tuple(self.local[cid][1])
        if self.combat():
            sc.ensure(w,scene["people"])
            scene["people"]={cid:tuple(p) for cid,p in sc.state(w)["positions"].items()}
        return scene
    def position(self):
        if self.combat():return tuple(sc.state(self.w)["positions"].get(self.actor,self.local[self.actor][1]))
        return tuple(self.local[self.actor][1])
    def sync_location(self):
        if self.hero.location!=self.last_location:
            old=self.last_location;self.last_location=self.hero.location
            self.local[self.actor]=[self.hero.location,list(ws.spawn_for(self.w,self.actor,old))]
            self.intent=(0,0);self.dialog=None
        if self.combat():
            sc.ensure(self.w,{self.actor:self.local[self.actor][1]})
            if self.actor in sc.state(self.w)["positions"]:
                self.local[self.actor]=[WILD,list(sc.state(self.w)["positions"][self.actor])]
    def choices(self):
        w=self.w;cid=self.actor;scene=self.scene();pos=self.position();out=[]
        if self.hero.hp<=0:return out
        def add(a,label):
            if a not in [x["action"] for x in out]:out.append({"action":a,"label":label})
        if w.current_activity(cid)!="awake":
            add({"action":"wake"},LABELS["wake"]);return out
        for dest,p in scene["doors"].items():
            if dest in w.destinations(cid) and ws.adjacent(pos,p):add({"action":"move","destination":dest},"前往 "+PLACES[dest])
        from agent import grounded_choices
        for row in grounded_choices(w.observe(cid)):
            a=row["action"];v=a["action"]
            if v not in LABELS or v in ("move","wake","talk","harvest") or not ws.reachable(scene,pos,a,w):continue
            if v=="rest" and self.combat():continue
            if v=="farm" and a.get("units")!=1:continue
            o=w.objects.get(a.get("object_id"),{})
            who=w.characters.get(a.get("target"))
            label=LABELS[v]+" "+(o.get("label") or (who.name if who else "") or "")
            if a.get("item"):label+=" "+{"food":"食物","seed":"種子"}.get(a["item"],a["item"])
            add(a,label.strip())
        for oid,p in scene["objects"].items():
            o=w.objects[oid]
            if not ws.adjacent(pos,p):continue
            if o["kind"]=="farm_plot" and o.get("farm_owner")==cid and o.get("crop") and o["ready_minute"]<=w.minute:
                add({"action":"harvest","object_id":oid,"units":1},"收成 此農地")
            if o["state"]=="furniture":add({"action":"inspect","object_id":oid},"查看 "+o["label"])
        for other,p in scene["people"].items():
            if other!=cid and ws.adjacent(pos,p):
                add({"action":"talk","target":other},"交談 "+w.characters[other].name)
                if other==manor.state(w)["steward"]:
                    for v in ("manor_serve","manor_refuse"):add({"action":v,"target":other},LABELS[v])
        return out[:32]
    def perform(self,a):
        if not isinstance(a,dict):return False
        text=a.get("text");base={k:v for k,v in a.items() if k!="text"}
        if base not in [r["action"] for r in self.choices()]:
            self.notice="行動已不可用，請靠近目標。";return False
        if base["action"]=="talk":
            if not isinstance(text,str) or not text.strip() or len(text)>240:return False
        elif text is not None:return False
        e=self.w.act(self.actor,a);self.notice=e["message"]
        if e["ok"] and base["action"]=="talk":
            target=base["target"]
            if self.w.current_activity(target)=="awake":
                reply=basic_agent.reply(self.w.observe(target),self.actor,text)["reply"]
                self.w.act(target,{"action":"talk","target":self.actor,"text":reply})
                self.notice=self.w.characters[target].name+"："+reply+"（規則式對話）"
        if e["ok"]:self.sync_location()
        return e["ok"]
    def move(self):
        if self.hero.hp<=0 or self.w.current_activity(self.actor)!="awake" or self.dialog:return
        if self.intent==(0,0) or self.ticks>=self.deadline:return
        if self.combat():
            sc.move(self.w,self.actor,*self.intent)
            return
        if self.ticks-self.last_move<2:return
        self.last_move=self.ticks
        scene=self.scene();old=self.position()
        direction=next(k for k,v in ws.DIRECTIONS.items() if v==self.intent)
        target,yielding=ws.player_step(self.w,scene,self.actor,old,direction)
        if target==old:return
        if yielding:
            if len(yielding)!=1:return
            self.local[yielding[0]]=[self.hero.location,list(old)]
        self.local[self.actor]=[self.hero.location,list(target)];self.facing=list(self.intent)
    def npc_step(self):
        w=self.w
        if self.combat():return
        for cid,c in w.characters.items():
            if cid==self.actor or cid==self.dialog or c.hp<=0 or w.current_activity(cid)!="awake":continue
            if cid==manor.state(w)["steward"] and manor.steward_on_duty(w):
                order=manor.next_order(w)
                if order and order[1]["action"]=="manor_demand":w.act(*order)
                # No invisible punishment in the migrated client; spatial pursuit pending.
                continue
            if w.minute<self.npc_ready.get(cid,0):continue
            a=self.npc_plans.get(cid)
            if not a:
                a=basic_agent.decide(w.observe(cid))["action"]
                if a["action"] not in {"eat","rest","sleep","harvest","sow","buy","gather","move","wait"}:
                    self.npc_ready[cid]=w.minute+5;continue
                self.npc_plans[cid]=a
            if c.location==self.hero.location:
                scene=self.scene();p=scene["people"].get(cid)
                if p is None:continue
                if not ws.reachable(scene,p,a,w):
                    target=ws.interaction_tile(scene,a);n=ws.next_step_toward(p,target,ws.walkable_blocks(w,scene,cid))
                    if n!=p:self.local[cid]=[c.location,list(n)];continue
                    self.npc_plans.pop(cid,None);self.npc_ready[cid]=w.minute+5;continue
            old=c.location;e=w.act(cid,a);self.npc_plans.pop(cid,None)
            self.npc_ready[cid]=w.minute+max(5,e["minutes"])
            if c.location!=old:self.local[cid]=[c.location,list(ws.spawn_for(w,cid,old))]
    def step(self):
        if self.hero.hp<=0:return
        self.ticks+=1;self.sync_location();self.move()
        if self.combat():sc.tick(self.w,self.actor)
        if self.ticks%10==0:
            # Acceleration cannot jump over the boundary into real-time combat.
            minute=self.w.minute;advance=1 if self.combat() else self.speed
            if hunt.state(self.w)["phase"]=="active" and self.hero.location==WILD:
                advance=min(advance,max(1,1200-minute%1440))
            self.w.advance_time(advance)
            self.sync_location()
        if self.ticks%3==0:self.npc_step()
        if self.combat():sc.ensure(self.w)
    def save(self):
        if not self.save_dir:return False
        self.save_dir.mkdir(parents=True,exist_ok=True)
        path=self.save_dir/"chapter-slot-1.json";tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"schema":1,"world":json.loads(self.w.dumps()),"local":self.local,"ticks":self.ticks},ensure_ascii=False),encoding="utf-8")
        tmp.replace(path);self.notice="已儲存至第一章存檔 1";return True
    def load(self):
        if not self.save_dir:return False
        try:
            raw=json.loads((self.save_dir/"chapter-slot-1.json").read_text(encoding="utf-8"))
            if raw["schema"]!=1:raise ValueError("schema")
            w=MapWorld.loads(json.dumps(raw["world"]))
            local=raw["local"];ticks=raw["ticks"]
            if type(ticks) is not int or ticks<0 or self.actor not in local:raise ValueError("position")
            for cid,(loc,pos) in local.items():
                if cid not in w.characters or loc not in PLACES or len(pos)!=2 or any(type(v) is not int for v in pos) or not sc.legal(pos,set()):raise ValueError("position")
            if local[self.actor][0]!=w.characters[self.actor].location:raise ValueError("scene")
        except (OSError,ValueError,KeyError,TypeError):
            self.notice="無可用存檔或存檔格式錯誤";return False
        self.w=w;self.w.realtime=True;self.local=local;self.ticks=ticks;self.last_location=self.hero.location
        self.intent=(0,0);self.dialog=None;self.npc_ready={};self.npc_plans={};self.last_move=-10
        self.init_combat();self.notice="已讀取第一章存檔 1";return True
    def command(self,a):
        if not isinstance(a,dict):return False
        v=a.get("action");s=sc.state(self.w)
        if v=="save":return self.save()
        if v=="load":return self.load()
        if v=="speed" and type(a.get("value")) is int and a["value"] in (1,5,20):
            self.speed=a["value"];return True
        if v=="chapter_action":return self.perform(a.get("value"))
        if v=="dialog":
            target=a.get("target")
            if target is None:self.dialog=None;return True
            if {"action":"talk","target":target} in [x["action"] for x in self.choices()]:
                self.dialog=target;self.intent=(0,0);return True
            return False
        if self.hero.hp<=0:return False
        if v=="move_intent":
            d=a.get("direction")
            if not isinstance(d,list) or len(d)!=2 or any(type(n) is not int for n in d) or tuple(d) not in (*sc.DIRS,(0,0)):return False
            self.intent=tuple(d);self.deadline=self.ticks+4;return True
        if v=="pickup" and isinstance(a.get("id"),str):
            if self.combat():return carry.pickup(self.w,s,self.actor,a["id"])
            return self.perform({"action":"pick_up","object_id":a["id"]})
        if not self.combat():return False
        if v in sc.COMMANDS:return sc.submit(self.w,self.actor,v,None)
        if v=="turn" and type(a.get("amount")) is int:return sc.turn(self.w,self.actor,a["amount"])
        if v=="aim" and isinstance(a.get("direction"),list):return sc.aim(self.w,self.actor,a["direction"])
        if v=="auto_face":s.get("manual_face",{}).pop(self.actor,None);s["locks"].pop(self.actor,None);return True
        if v=="lock":return sc.toggle_lock(self.w,self.actor)
        return False
    def snapshot(self):
        w=self.w;c=self.hero;h=hunt.state(w);s=sc.state(w);scene=self.scene();combat=self.combat();self.seq+=1
        people=[]
        for cid,p in scene["people"].items():
            char=w.characters[cid]
            people.append({"id":cid,"name":char.name,"tile":list(p),"facing":s["facing"].get(cid,self.facing if cid==self.actor else [1,0]),"hp":char.hp,"hostile":combat and s["hostile"].get(cid)==self.actor,"pending":s["pending"].get(cid) if combat else None,"guard":combat and s["guard"].get(cid,0)>s["tick"],"flash":s["flash"].get(cid,{}).get("text","") if combat else ""})
        objs=[{"id":oid,"tile":list(p),"label":w.objects[oid]["label"],"kind":w.objects[oid]["kind"],"state":w.objects[oid]["state"],"owned_plot":w.objects[oid].get("farm_owner")==self.actor} for oid,p in scene["objects"].items()]
        import settlement
        economy=settlement.view(w,self.actor)
        fields={"allocated":sum(settlement.owner_at(w,p)==self.actor for p in settlement.PLOTS),"cultivated":len(economy["owned_plots"]),"coins":economy["coins"],"seed":economy["seed"],"tax":economy["tax"]}
        return {"fields":fields,"seq":self.seq,"tick":self.ticks,"lobby":False,"started":True,"scenario":"chapter","chapter":True,"location":c.location,"place":PLACES[c.location],"minute":w.minute,"phase":h["phase"],"dawn_result":h["dawn_result"],"returned":self.actor in h["returned"],"objective":alpha_story.objective(w),"notice":self.notice,"activity":w.current_activity(self.actor),"hunger":c.hunger,"speed":1 if combat else self.speed,"combat":combat,"night_form":night_world.form(w) if c.location==WILD else None,"actor":self.actor,"people":people,"objects":objs,"doors":[{"tile":list(p),"label":PLACES[d],"open":d in w.destinations(self.actor)} for d,p in scene["doors"].items()],"choices":self.choices(),"hp":c.hp,"stamina":c.stamina,"max_stamina":c.max_stamina,"mana":c.mana,"max_mana":c.attributes["MANA_CAP"],"beast":s["beast"] if combat else None,"beast_hp":h["beast_hp"],"beast_max":75,"beast_flash":s["flash"].get("beast",{}).get("text",""),"swing":s["swing"] if combat else None,"target":s["target"] if combat else None,"locked":bool(s["locks"].get(self.actor)) if combat else False,"queue":[x["verb"] for x in sc.queued(w,self.actor)] if combat else [],"stage":sc.status(w,self.actor) if combat else w.current_activity(self.actor),"move_intent":list(self.intent) if self.ticks<self.deadline else [0,0],"cast":None,"magic_queue":[],"effects":{},"magic_note":"","rotation":sc.attack_rotation(s,self.actor) if combat else 0,"rotation_risk":sc.rotation_risk(s,self.actor) if combat else 1,"terrain":[list(p) for p in sorted(sc.terrain(w))] if combat else [],"corpses":s["corpses"] if c.location==WILD else {},"drops":[o for o in objs if o["state"]=="dropped"],"carry":carry.view(w,s,self.actor),"profile":lab_catalog.profile(c),"catalog":{}}
