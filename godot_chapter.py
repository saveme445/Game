"""Authoritative chapter session. No lab spell/gear grants or hidden model calls."""
import json
from pathlib import Path
from game import HOME,WILD
from map_world import MapWorld,PLACES
from scenario_tree import start
import alpha_story,hunt,night_world,manor,walk_scene as ws,spatial_combat as sc
import lab_catalog,carry_combat as carry,basic_agent,equipment_model as gear
from chapter_ai import NPCJobs
import magic_knowledge as knowledge
import magic_physics as physics
import parallel_magic as magic
from agent import grounded_choices
NPC_ALLOWED={"eat","rest","sleep","harvest","sow","buy","sell","gather","pick_up","move","wait","talk","give","promise","learn_night","attack"}

LABELS={"move":"前往","talk":"交談","manor_serve":"接受勞役","manor_refuse":"拒絕勞役","farm":"開墾","sow":"播種","harvest":"收成","buy":"購買","sell":"出售","pay_tax":"繳納糧稅","gather":"採集","pick_up":"拾取","inspect":"查看","sleep":"睡覺","use":"使用","eat":"進食","rest":"休息","wake":"結束休息／工作","learn_night":"學習夜間知識","parcel_recover":"帶走糧袋","parcel_return":"歸還糧袋","parcel_keep":"打開糧袋"}
class Chapter:
    def __init__(self,save_dir=None,seed=42,jobs=None):
        self.actor="a";self.save_dir=Path(save_dir) if save_dir else None
        self.jobs=jobs or NPCJobs();self.jobs.invalidate()
        self.dialog_history=[];self.last_reply="";self.ai_error=""
        self.w=start(seed,480);alpha_story.enable_extended(self.w);sc.enable(self.w)
        self.w.realtime=True
        self.local={};self.ticks=0;self.seq=0;self.speed=1;self.intent=(0,0);self.deadline=0;self.sprint=False
        self.last_move=-10;self.notice="第一章：黎明之前。18:00 狩獵開始。I 查看身邊可進行的行動。"
        self.dialog=None;self.npc_ready={};self.npc_plans={};self.facing=[1,0]
        self.scene_corpses={};self.pursuit_started=False
        self.last_location=self.hero.location
        self.local[self.actor]=[self.hero.location,list(ws.SPAWN)]
        self.init_combat()
        knowledge.seed_sources(self.w)
        # Provisional starting gear on the existing trained warrior; not a player grant.
        warrior=hunt.state(self.w)["warrior"]
        if warrior:
            for slot,kind in (("weapon","short_sword"),("armor","padded_coat")):
                oid=self.w.add(kind,None,"carried",owner=warrior)
                gear.equip(self.w,self.spatial(),warrior,slot,oid)
            self.w.sync()
    @property
    def hero(self):return self.w.characters[self.actor]
    def init_combat(self):
        s=sc.state(self.w);s["responsive"]=True;s["chapter_scene"]=True;s["scene_location"]=self.hero.location;s.setdefault("hostile",{})
    def combat(self):
        s=sc.state(self.w)
        return (sc.beast_present(self.w) and hunt.state(self.w)["beast_hp"]>0) or any(cid in s["positions"] and other in s["positions"] and self.actor in (cid,other) for cid,other in s["hostile"].items())
    def spatial(self):return sc.state(self.w)
    def scene(self):
        w=self.w;loc=self.hero.location;scene=ws.layout(w,loc)
        for cid,pos in list(scene["people"].items()):
            old=self.local.get(cid)
            if old is None or old[0]!=loc:self.local[cid]=[loc,list(pos)]
            scene["people"][cid]=tuple(self.local[cid][1])
        sc.ensure(w,scene["people"])
        scene["people"]={cid:tuple(p) for cid,p in self.spatial()["positions"].items()}
        for cid,p in scene["people"].items():self.local[cid]=[loc,list(p)]
        return scene
    def position(self):
        return tuple(self.spatial()["positions"].get(self.actor,self.local[self.actor][1]))
    def sync_location(self):
        if self.hero.location!=self.last_location:
            old=self.last_location;self.last_location=self.hero.location
            s=self.spatial()
            self.scene_corpses[old]=s["corpses"]
            s["corpses"]=self.scene_corpses.get(self.hero.location,{})
            for key in ("positions","pending","ready","move_ready","guard","flash",*sc.EXTRA):
                s[key].clear()
            for cid in list(magic.init(s)["casting"]):magic.interrupted(s,cid)
            magic.init(s)["queue"].clear()
            s.get("frozen_until",{}).clear()
            s["swing"]=None;s["target"]=None;s["scene_location"]=self.hero.location
            self.local[self.actor]=[self.hero.location,list(ws.spawn_for(self.w,self.actor,old))]
            self.intent=(0,0);self.dialog=None
        self.scene()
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
        if not self.combat():out.extend(knowledge.choices(w,self.spatial(),cid))
        if cid in knowledge.state(self.spatial())["active"]:
            return [{"action":{"action":"cancel_study"},"label":"停止研讀"}]
        return out[:40]
    def perform(self,a):
        if not isinstance(a,dict):return False
        text=a.get("text");base={k:v for k,v in a.items() if k!="text"}
        if base not in [r["action"] for r in self.choices()]:
            self.notice="行動已不可用，請靠近目標。";return False
        if base["action"]=="talk":
            if not isinstance(text,str) or not text.strip() or len(text)>240:return False
        elif text is not None:return False
        if base["action"]=="study_spell":
            ok=knowledge.begin(self.w,self.spatial(),self.actor,base)
            self.notice="開始研讀；留在手稿旁，直到研讀完成" if ok else "現在無法研讀"
            self.intent=(0,0)
            return ok
        if base["action"]=="cancel_study":
            knowledge.cancel(self.spatial(),self.actor);self.notice="研讀中斷";return True
        e=self.w.act(self.actor,a);self.notice=e["message"]
        if e["ok"] and base["action"]=="talk":
            target=base["target"]
            if self.w.current_activity(target)=="awake":
                self.dialog_history.append({"speaker":self.hero.name,"text":text})
                obs=self.w.observe(target)
                ctx={"location":self.hero.location,"speaker":self.hero.name,"text":text,"recent":self.dialog_history[-8:]}
                if self.jobs.submit("dialog",target,obs,ctx):
                    self.last_reply="對方正在思考…";self.notice=self.last_reply
                else:self.fallback_reply(target,text)
        if e["ok"]:self.sync_location()
        return e["ok"]
    def fallback_reply(self,target,text):
        reply=basic_agent.reply(self.w.observe(target),self.actor,text)["reply"]
        self.deliver_reply(target,reply,"規則式對話")
    def deliver_reply(self,target,reply,mode):
        if not isinstance(reply,str) or not reply.strip():return
        reply=reply.strip()[:240]
        e=self.w.act(target,{"action":"talk","target":self.actor,"text":reply})
        if e["ok"]:
            self.dialog_history.append({"speaker":self.w.characters[target].name,"text":reply})
            self.last_reply=self.w.characters[target].name+"："+reply+"（"+mode+"）"
            self.notice=self.last_reply
    def feasible_npc(self,cid,a):
        if not isinstance(a,dict) or a.get("action") not in NPC_ALLOWED:return False
        proposal={k:v for k,v in a.items() if k!="text"}
        if a["action"] in ("talk","promise") and (not isinstance(a.get("text"),str) or not a["text"].strip() or len(a["text"])>240):return False
        return any(x["action"]==proposal for x in grounded_choices(self.w.observe(cid)))
    def poll_ai(self):
        for kind,cid,ctx,result,error in self.jobs.poll():
            c=self.w.characters.get(cid)
            if c is None or c.hp<=0 or c.location!=ctx["location"] or self.w.current_activity(cid)!="awake":continue
            if kind=="dialog":
                if self.dialog!=cid or self.hero.hp<=0 or self.hero.location!=c.location:continue
                scene=self.scene()
                if not ws.adjacent(self.position(),scene["people"].get(cid)):continue
                if error or not isinstance(result,dict):
                    self.ai_error=error or "InvalidReply";self.fallback_reply(cid,ctx["text"])
                elif result.get("speak") and isinstance(result.get("text"),str):self.deliver_reply(cid,result["text"],"Ollama")
                elif isinstance(result.get("reply"),str) and result["reply"]:self.deliver_reply(cid,result["reply"],"Ollama")
                else:self.last_reply="對方選擇沉默";self.notice=self.last_reply
            elif cid!=self.dialog and not self.combat():
                a=result.get("action") if isinstance(result,dict) else None
                if error:
                    self.ai_error=error
                    a=basic_agent.decide(self.w.observe(cid))["action"]
                if self.feasible_npc(cid,a):self.npc_plans[cid]=a
                else:self.npc_ready[cid]=self.w.minute+5
    def move(self):
        if self.hero.hp<=0 or self.w.current_activity(self.actor)!="awake" or self.dialog:return
        if self.intent==(0,0) or self.ticks>=self.deadline:return
        sc.move(self.w,self.actor,*self.intent,sprint=self.sprint)
        self.scene()
    def npc_step(self):
        w=self.w
        if self.combat():return
        for cid,c in w.characters.items():
            if cid==self.actor or cid==self.dialog or c.hp<=0 or w.current_activity(cid)!="awake":continue
            if cid in self.spatial()["positions"] and sc.busy(self.spatial(),cid):continue
            if cid==manor.state(w)["steward"] and manor.steward_on_duty(w):
                order=manor.next_order(w)
                if order and order[1]["action"]=="manor_demand":w.act(*order)
                elif order and order[1]["action"]=="manor_punish" and c.location==self.hero.location:
                    self.spatial()["hostile"][cid]=self.actor
                continue
            if w.minute<self.npc_ready.get(cid,0):continue
            a=self.npc_plans.get(cid)
            if not a:
                if self.jobs.enabled:
                    self.jobs.submit("decision",cid,w.observe(cid),{"location":c.location})
                    continue
                a=basic_agent.decide(w.observe(cid))["action"]
                if a["action"] not in {"eat","rest","sleep","harvest","sow","buy","gather","move","wait"}:
                    self.npc_ready[cid]=w.minute+5;continue
                self.npc_plans[cid]=a
            if self.jobs.enabled and not self.feasible_npc(cid,a):
                self.npc_plans.pop(cid,None);self.npc_ready[cid]=w.minute+5;continue
            if c.location==self.hero.location:
                scene=self.scene();p=scene["people"].get(cid)
                if p is None:continue
                if not ws.reachable(scene,p,a,w):
                    target=ws.interaction_tile(scene,a);n=ws.next_step_toward(p,target,ws.walkable_blocks(w,scene,cid))
                    if n!=p:
                        sc.move(w,cid,n[0]-p[0],n[1]-p[1]);continue
                    self.npc_plans.pop(cid,None);self.npc_ready[cid]=w.minute+5;continue
            if a["action"]=="attack":
                target=a.get("target");s=self.spatial()
                if cid in s["positions"] and target in s["positions"]:s["hostile"][cid]=target
                self.npc_plans.pop(cid,None);self.npc_ready[cid]=w.minute+5;continue
            old=c.location;e=w.act(cid,a);self.npc_plans.pop(cid,None)
            self.npc_ready[cid]=w.minute+max(5,e["minutes"])
            if c.location!=old:self.local[cid]=[c.location,list(ws.spawn_for(w,cid,old))]
    def step(self):
        if self.hero.hp<=0:
            hunt.update(self.w);night_world.update(self.w);return
        self.ticks+=1;self.sync_location();self.poll_ai();self.move()
        sc.tick(self.w,self.actor)
        study_notice=knowledge.tick(self.w,self.spatial(),self.actor,self.combat())
        if study_notice:self.notice=study_notice
        if self.hero.hp<=0:
            hunt.update(self.w);night_world.update(self.w);return
        if self.ticks%10==0:
            # Acceleration cannot jump over the boundary into real-time combat.
            minute=self.w.minute;advance=1 if self.combat() else self.speed
            h=hunt.state(self.w)
            boundaries=(h["start"],h["start"]+30,h["start"]+120,h["end"])
            advance=min([advance]+[b-minute for b in boundaries if b>minute])
            self.w.advance_time(advance)
            self.sync_location()
            h=hunt.state(self.w)
            if h["phase"]=="active" and h["start"]+30<=self.w.minute<h["start"]+120 and not self.pursuit_started:
                self.pursuit_started=True
                steward=manor.state(self.w)["steward"]
                pursuer=self.w.characters[steward]
                if pursuer.hp>0 and self.hero.hp>0:
                    from daily_life import interrupt
                    interrupt(self.w.daily[steward],self.w.minute)
                    pursuer.location=WILD
                    self.local[steward]=[WILD,[3,16]]
                    self.spatial()["hostile"][steward]=self.actor
                    self.notice="管事追進荒野。你可以逃離或反擊。"
                    self.scene()
        if self.ticks%3==0:self.npc_step()
        sc.ensure(self.w)
    def save(self):
        if not self.save_dir:return False
        self.save_dir.mkdir(parents=True,exist_ok=True)
        path=self.save_dir/"chapter-slot-1.json";tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"schema":1,"world":json.loads(self.w.dumps()),"local":self.local,"ticks":self.ticks,"scene_corpses":self.scene_corpses,"pursuit_started":self.pursuit_started},ensure_ascii=False),encoding="utf-8")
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
        self.jobs.invalidate();self.dialog_history=[];self.last_reply=""
        self.w=w;self.w.realtime=True;self.local=local;self.ticks=ticks;self.last_location=self.hero.location
        self.scene_corpses=raw.get("scene_corpses",{});self.pursuit_started=raw.get("pursuit_started",False)
        self.intent=(0,0);self.sprint=False;self.dialog=None;self.npc_ready={};self.npc_plans={};self.last_move=-10
        self.init_combat();self.notice="已讀取第一章存檔 1";return True
    def command(self,a):
        if not isinstance(a,dict):return False
        v=a.get("action");s=sc.state(self.w)
        if v=="save":return self.save()
        if v=="equip":
            if self.hero.hp<=0 or sc.busy(s,self.actor) or self.w.current_activity(self.actor)!="awake":return False
            if self.actor in knowledge.state(s)["active"]:return False
            ok=gear.equip(self.w,s,self.actor,a.get("slot"),a.get("id"))
            self.notice="裝備已更新" if ok else "裝備無效或不在身上"
            return ok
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
            if tuple(d)!=(0,0) and knowledge.cancel(s,self.actor):self.notice="移動中斷研讀"
            self.intent=tuple(d);self.deadline=self.ticks+4;self.sprint=a.get("sprint") is True;return True
        if v=="pickup" and isinstance(a.get("id"),str):
            if self.combat():return carry.pickup(self.w,s,self.actor,a["id"])
            return self.perform({"action":"pick_up","object_id":a["id"]})
        if v=="magic_fusion":
            ok=magic.fusion_submit(self.w,s,self.actor,a.get("spell"))
            if ok:knowledge.cancel(s,self.actor)
            else:self.notice="融合術式需要基礎知識、足夠魔力及專注"
            return ok
        if v=="magic_link":
            ok=magic.link_submit(self.w,s,self.actor,a.get("spells"))
            if ok:knowledge.cancel(s,self.actor)
            else:self.notice="雙輸出陣列需要兩種魔法、魔法陣知識及足夠專注與魔力"
            return ok
        if v=="magic_combo":
            ok=magic.combo_submit(self.w,s,self.actor,a.get("spells"))
            if ok:knowledge.cancel(s,self.actor)
            else:self.notice="連攜需要兩種已掌握的魔法、足夠魔力與空佇列"
            return ok
        if v=="magic" and isinstance(a.get("spell"),str):
            if not magic.submit(self.w,s,self.actor,a["spell"]):
                self.notice="未習得該魔法，或目前無法詠唱";return False
            knowledge.cancel(s,self.actor);return True
        if v in sc.COMMANDS:
            knowledge.cancel(s,self.actor)
            face=None if s["locks"].get(self.actor) else s["facing"].get(self.actor)
            return sc.submit(self.w,self.actor,v,face)
        if v=="turn" and type(a.get("amount")) is int:return sc.turn(self.w,self.actor,a["amount"])
        if v=="aim" and isinstance(a.get("direction"),list):return sc.aim(self.w,self.actor,a["direction"])
        if v=="auto_face":s.get("manual_face",{}).pop(self.actor,None);s["locks"].pop(self.actor,None);return True
        if v=="lock":return sc.toggle_lock(self.w,self.actor)
        return False
    def snapshot(self):
        w=self.w;c=self.hero;h=hunt.state(w);s=sc.state(w);scene=self.scene();combat=self.combat();self.seq+=1
        beast_visible=sc.beast_present(w)
        m=magic.init(s);k=knowledge.view(s,self.actor)
        skills=[dict(item,known=(item.get("id") not in magic.SPELLS or item.get("id") in k["known"]) and item.get("id") not in ("sequence","rhythm")) for item in lab_catalog.SKILLS]
        people=[]
        for cid,p in scene["people"].items():
            char=w.characters[cid]
            people.append({"id":cid,"name":char.name,"tile":list(p),"facing":s["facing"].get(cid,self.facing if cid==self.actor else [1,0]),"hp":char.hp,"hostile":s["hostile"].get(cid)==self.actor,"pending":s["pending"].get(cid),"guard":s["guard"].get(cid,0)>s["tick"],"flash":s["flash"].get(cid,{}).get("text","")})
        objs=[{"id":oid,"tile":list(p),"label":w.objects[oid]["label"],"kind":w.objects[oid]["kind"],"state":w.objects[oid]["state"],"owned_plot":w.objects[oid].get("farm_owner")==self.actor} for oid,p in scene["objects"].items()]
        import settlement
        economy=settlement.view(w,self.actor)
        fields={"allocated":sum(settlement.owner_at(w,p)==self.actor for p in settlement.PLOTS),"cultivated":len(economy["owned_plots"]),"coins":economy["coins"],"seed":economy["seed"],"tax":economy["tax"]}
        return {"solid":[list(p) for p in sorted(sc.terrain(w))],"move_ready":s["move_ready"].get(self.actor,0),"combat_tick":s["tick"],"food":c.inventory.get("food",0),"ai_mode":self.jobs.model,"ai_pending":len(self.jobs.pending),"ai_error":self.ai_error,"dialogue_reply":self.last_reply,"gear":gear.view(w,s,self.actor),"fields":fields,"seq":self.seq,"tick":self.ticks,"lobby":False,"started":True,"scenario":"chapter","chapter":True,"location":c.location,"place":PLACES[c.location],"minute":w.minute,"phase":h["phase"],"dawn_result":h["dawn_result"],"returned":self.actor in h["returned"],"objective":alpha_story.objective(w),"notice":self.notice,"activity":w.current_activity(self.actor),"hunger":c.hunger,"speed":1 if combat else self.speed,"combat":combat,"night_form":night_world.form(w) if c.location==WILD else None,"actor":self.actor,"people":people,"objects":objs,"doors":[{"tile":list(p),"label":PLACES[d],"open":d in w.destinations(self.actor)} for d,p in scene["doors"].items()],"choices":self.choices(),"hp":c.hp,"stamina":c.stamina,"max_stamina":c.max_stamina,"mana":c.mana,"max_mana":c.attributes["MANA_CAP"],"beast":s["beast"] if beast_visible else None,"beast_hp":h["beast_hp"],"beast_max":75,"beast_flash":s["flash"].get("beast",{}).get("text",""),"swing":s["swing"] if beast_visible else None,"target":s["target"] if combat else None,"locked":bool(s["locks"].get(self.actor)) if combat else False,"queue":[x["verb"] for x in sc.queued(w,self.actor)],"stage":sc.status(w,self.actor) if w.current_activity(self.actor)=="awake" else w.current_activity(self.actor),"move_intent":list(self.intent) if self.ticks<self.deadline else [0,0],"cast":m["casting"].get(self.actor),"magic_queue":m["queue"].get(self.actor,[]),"combo_options":magic.combo_view(s,self.actor),"fusion_options":magic.fusion.options(s,self.actor),"fusion_fields":magic.fusion.view(s),"effects":m["effects"].get(self.actor,{}),"magic_note":m["notice"].get(self.actor,""),"knowledge":k,"skills":skills,"physical_fields":physics.view(s),"typed_magic_fields":magic.composition.view(s),"rotation":sc.attack_rotation(s,self.actor),"rotation_risk":sc.rotation_risk(s,self.actor),"terrain":[list(p) for p in sorted(sc.terrain(w))] if combat else [],"corpses":s["corpses"],"drops":[o for o in objs if o["state"]=="dropped"],"carry":carry.view(w,s,self.actor),"profile":lab_catalog.profile(c),"catalog":{}}
