"""Local-only authoritative Python bridge for the Godot combat laboratory.
No user save, no model, no arbitrary execution. NDJSON over loopback.
"""
import argparse,json,socket,time
from pathlib import Path
import alpha_story,hunt,spatial_combat as sc,parallel_magic as magic
from scenario_tree import start
from game import WILD
import night_world
import lab_catalog
import carry_combat as carry
import special_commitment as special
import equipment_model as gear
import lab_builds
import arena_monsters

class Lab:
    def __init__(self,lobby=False,smoke_fixture=False,model="basic",seed=42):
        self.seed=seed
        self.tactical_audit=[]
        self.tactical_context=None
        self._tactical_catalog_key=None
        self._tactical_catalog=[]
        self.tactical_policy="utility"
        self.duel_self="spellblade";self.duel_opponent="archer";self.duel_opponent_policy="utility";self.duel_player_policy="baseline"
        from combat_bt import Board
        self.bt_board=Board()
        self.combat_role="auto"
        self.duel=None;self.pov=False
        from chapter_ai import NPCJobs
        self.research_jobs=NPCJobs(model)
        self.research={"status":"idle","reason":"選擇基礎術式","candidates":[]}
        self.discovery=None
        self.w=start(seed,480);alpha_story.enable_extended(self.w);sc.enable(self.w)
        self.w.advance_time(720);self.w.realtime=True
        self.actor="a";sc.ensure(self.w)
        s=sc.state(self.w);h=hunt.state(self.w)
        # Explicit developer fixture, not a spell grant to the story character.
        c=self.w.characters[self.actor];c.attributes["FOC"]=85;c.attributes["MANA_CTL"]=80;c.attributes["MANA_CAP"]=70;c.mana=70
        magic.init(s)["known"][self.actor]=list(magic.SPELLS)
        self.note="測試場：測試魔法，非正式主角能力"
        self.seq=0
        self.started=False
        self.lobby_mode=lobby
        self.smoke_fixture=smoke_fixture
        self.in_lobby=lobby
        self.scenario="none"
        self.kit="unarmed";self.talent="none";self.custom_attributes={}
        self.monster="ridgeback";self.observer_plan={};self.decision_log=[]
        self.observer_moves=0;self.observer_casts=0;self.observer_retreats=0
        self.observer="off"
        self.observer_paused=False
        self.observer_note=""
        self.observer_actions=0
        self.parallel_ticks=0
        self.move_intent=(0,0)
        self.move_sprint=False
        self.move_deadline=0
        self.move_attack_ticks=0
        self.pack_revision=0
        self.pack_notice=""
        s["responsive"]=True
        s["hostile"]={}
        if lobby:carry.setup(self.w,s,self.actor)
    def enter(self,scenario):
        if scenario=="apex_finisher":
            if not self.enter("raid_world_shield"):return False
            __import__("apex_finisher").configure(self);return True
        if scenario=="apex_showcase":
            if not self.enter("raid_world_shield"):return False
            __import__("apex_showcase").configure(self);return True
        if scenario=="ritual_challenge":
            if not self.enter("raid_world_shield"):return False
            __import__("ritual_challenge").configure(self);return True
        if scenario in ("open_survival","open_survival_ai","open_survival_species","open_survival_species_ai"):
            role=self.combat_role;attrs=dict(self.custom_attributes)
            if not self.enter("pvp_huge"):return False
            __import__("open_survival").configure(self,self.seed,scenario.endswith("_ai"),role,attrs)
            if "species" in scenario:__import__("species_stats").wilderness(self);self.scenario=scenario
            return True
        if isinstance(scenario,str) and scenario.startswith("raid_world_"):
            if scenario.removeprefix("raid_world_") not in __import__("world_raid").ROSTERS:return False
            if not self.enter("raid_twenty"):return False
            __import__("world_raid").configure(self,scenario.removeprefix("raid_world_"));self.scenario=scenario;return True
        if scenario=="raid_endurance":
            if not self.enter("raid_twenty"):return False
            __import__("endurance_raid").configure(self);self.scenario=scenario;return True
        if scenario=="raid_breakthrough":
            if not self.enter("raid_twenty"):return False
            __import__("breakthrough_raid").configure(self);self.scenario=scenario;return True
        if scenario=="raid_twenty":
            if not self.enter("raid_boss"):return False
            __import__("eclipse_raid").configure(self,self.seed);self.scenario=scenario;return True
        if scenario in ("raid_chorus","raid_solo"):
            if not self.enter("raid_boss"):return False
            __import__("ritual_chorus").configure(self,scenario=="raid_solo");self.scenario=scenario;return True
        if scenario=="raid_long":
            if not self.enter("raid_boss"):return False
            __import__("raid_arena").enable_long(self);self.scenario="raid_long";return True
        if scenario=="raid_boss":
            if not self.enter("pvp_huge"):return False
            __import__("raid_arena").configure(self,self.seed);self.scenario="raid_boss";return True
        if scenario=="mixed_huge":
            if not self.enter("pvp_huge"):return False
            __import__("mixed_arena").configure(self,self.seed);return True
        duel_mode=scenario in ("pvp","pvp_large","pvp_huge")
        duel_opening="huge" if scenario=="pvp_huge" else "long" if scenario=="pvp_large" else "near"
        huge=scenario in ("huge","observe_huge")
        if duel_mode:scenario="rival"
        large=scenario in ("large","observe_large","huge","observe_huge")
        if large:scenario="observe" if scenario in ("observe_large","observe_huge") else "solo"
        observer="mixed" if scenario=="observe" else "blade" if scenario=="observe_rival" else "off"
        if observer!="off":scenario="solo" if observer=="mixed" else "rival"
        if scenario not in ("solo","group","rival"):return False
        seq=self.seq
        # Preserve entry inventory organization when entering, not on explicit reset.
        layout=carry.view(self.w,sc.state(self.w),self.actor)
        worn=dict(gear.slots(sc.state(self.w),self.actor))
        prior=self.research;discovery=self.discovery;model=self.research_jobs.model
        kit=self.kit;talent=self.talent;attrs=dict(self.custom_attributes);monster=self.monster;policy=self.tactical_policy;role=self.combat_role
        duel_settings=(self.duel_self,self.duel_opponent,self.duel_opponent_policy,self.duel_player_policy)
        self.research_jobs.invalidate()
        self.__init__(lobby=self.lobby_mode,smoke_fixture=self.smoke_fixture,model=model,seed=self.seed);self.seq=seq;self.tactical_policy=policy;self.combat_role=role
        self.duel_self,self.duel_opponent,self.duel_opponent_policy,self.duel_player_policy=duel_settings
        self.research=prior;self.discovery=discovery
        self.kit=kit;self.talent=talent;self.custom_attributes=attrs;self.monster=monster
        if attrs:lab_builds.apply(self.w.characters[self.actor],attrs)
        if kit!="unarmed":lab_builds.kit(self.w,sc.state(self.w),self.actor,kit)
        sc.state(self.w)["lab_talent"]=talent
        sc.state(self.w)["lab_custom_stats"]=bool(attrs)
        if self.research.get("status")=="reviewing":self.research["status"]="ready"
        for item in layout["items"]:
            carry.transfer(self.w,sc.state(self.w),self.actor,item["id"],item["container"])
        for slot,oid in worn.items():
            if slot=="weapon" and kit!="unarmed":continue
            gear.equip(self.w,sc.state(self.w),self.actor,slot,oid)
        self.in_lobby=False;self.scenario=scenario;self.started=True;self.observer=observer
        w=self.w;s=sc.state(w)
        from game import HOME
        # Isolated controlled fixtures; do not alter actual first-chapter species rules.
        s["arena_terrain"]=[[x,y] for x,y in ((5,4),(6,4),(21,4),(22,4),(5,12),(6,12),(23,12),(24,12),(18,14),(19,14))]
        for cid,c in w.characters.items():
            if cid!=self.actor:c.location=HOME
        s["lab_training"]=True
        if self.combat_role!="auto" or attrs:__import__("combat_stats").enable(w.characters[self.actor])
        s["lab_price_v2"]=True
        s["lab_flow"]=True
        s["arena_monster"]=self.monster;s["beast_armor"]=arena_monsters.profile(s)["armor"];s["beast_facing"]=[-1,0]
        hunt.state(w)["beast_hp"]=arena_monsters.profile(s)["hp"]
        s["positions"]={self.actor:[8,9]}
        s["beast"]=[13,9];s["facing"][self.actor]=[1,0]
        if scenario=="group":
            for cid,pos in (("b",[10,12]),("f",[18,10])):
                if cid in w.characters:
                    w.characters[cid].location=WILD;s["positions"][cid]=pos
        if scenario=="rival":
            hunt.state(w)["beast_hp"]=0
            w.characters["b"].location=WILD;s["positions"]["b"]=[13,9]
            s["hostile"]["b"]=self.actor
        if self.combat_role=="sniper" and self.kit=="bow":s["sniper_actors"]=[self.actor]
        if self.combat_role=="sniper":w.characters[self.actor].skills["elevation_sense"]=60
        if self.combat_role=="scout":
            s["scout_actors"]=[self.actor];w.characters[self.actor].skills.update(tracking=75,stealth=60)
        if self.combat_role in ("archer","sniper"):magic.init(s)["known"][self.actor]=[]
        if large:
            s["range_v2"]=True
            import arena_grid
            s["arena_size"]=list(arena_grid.HUGE if huge else arena_grid.LARGE)
            s["arena_terrain"]=arena_grid.obstacles(tuple(s["arena_size"]))
            import battle_terrain
            battle_terrain.setup(s)
            import ranged_support
            ranged_support.init(s,self.actor)
            s["duel_field"]=True;s["trap_charges"]={self.actor:3};s["traps"]=[]
            cx,cy=s["arena_size"][0]//2,s["arena_size"][1]//2
            s["positions"]={self.actor:[cx-5,cy]};s["beast"]=[cx+75,cy] if self.kit=="bow" else [cx,cy]
        sc.ensure(w)
        if duel_mode:
            import pvp_duel
            pvp_duel.configure(self,build_a=self.duel_self,build_b=self.duel_opponent,policy_a=self.duel_player_policy,policy_b=self.duel_opponent_policy,opening=duel_opening)
        return True
    def command(self,a):
        if not isinstance(a,dict):return False
        s=sc.state(self.w);v=a.get("action")
        if v=="reset":
            old_seq=self.seq
            model=self.research_jobs.model;self.research_jobs.invalidate()
            self.__init__(lobby=self.lobby_mode,smoke_fixture=self.smoke_fixture,model=model,seed=self.seed);self.seq=old_seq
            return True
        if v=="enter" and self.in_lobby:return self.enter(a.get("scenario"))
        if v in ("lab_policy","duel_policy_a","duel_policy_b","duel_opponent","duel_self") and self.in_lobby:
            from pvp_duel import BUILDS
            key=a.get("id")
            if not isinstance(key,str):return False
            if v in ("duel_opponent","duel_self"):
                if key not in BUILDS:return False
                setattr(self,v,key)
            else:
                if key not in ("baseline","classic","bt","utility","tuned:advanced","tuned:disciplined"):return False
                setattr(self,{"lab_policy":"tactical_policy","duel_policy_a":"duel_player_policy","duel_policy_b":"duel_opponent_policy"}[v],key)
            return True
        if v=="lab_monster" and self.in_lobby:
            key=a.get("id")
            if not isinstance(key,str) or key not in arena_monsters.PROFILES:return False
            self.monster=key;self.pack_revision+=1;return True
        if v=="lab_attributes" and self.in_lobby:
            values=a.get("values")
            if not lab_builds.apply(self.w.characters[self.actor],values):return False
            self.custom_attributes.update({k:int(x) for k,x in values.items()});return True
        if v=="lab_preset" and self.in_lobby:
            key=a.get("id")
            if not isinstance(key,str) or key not in lab_builds.PRESETS:return False
            self.combat_role=key
            if key in ("archer","sniper"):
                lab_builds.kit(self.w,s,self.actor,"bow");self.kit="bow"
            if key=="lancer":lab_builds.kit(self.w,s,self.actor,"spear");self.kit="spear"
            values=lab_builds.PRESETS[key]
            lab_builds.apply(self.w.characters[self.actor],values);self.custom_attributes.update(values);return True
        if v=="lab_kit" and self.in_lobby:
            kind=a.get("id")
            if not isinstance(kind,str) or not lab_builds.kit(self.w,s,self.actor,kind):return False
            self.kit=kind;self.pack_revision+=1;return True
        if v=="lab_talent" and self.in_lobby:
            key=a.get("id")
            if not isinstance(key,str) or key not in lab_builds.TALENTS:return False
            self.talent=key;s["lab_talent"]=key;return True
        if v=="equip" and self.in_lobby:
            ok=gear.equip(self.w,s,self.actor,a.get("slot"),a.get("id"))
            self.pack_revision+=1;self.pack_notice="裝備已更新" if ok else "無法裝備"
            return ok
        if v=="pack" and self.in_lobby and isinstance(a.get("id"),str) and (a.get("container") is None or isinstance(a.get("container"),str)):
            ok=carry.transfer(self.w,s,self.actor,a["id"],a.get("container"))
            self.pack_revision+=1;self.pack_notice="已移動物品" if ok else "無法移動：夾層容量不足或物品無效"
            return ok
        if v=="research_preview":
            import magic_research as research
            self.research_jobs.invalidate();self.discovery=None
            self.research=research.compile_nodes(a.get("nodes"),magic.init(s)["known"].get(self.actor,[]))
            self.discovery=research.default_selection(self.research)
            if self.discovery and a.get("ai") is True and self.research_jobs.enabled:
                if self.research_jobs.submit("research",self.actor,self.research,{}):self.research["status"]="reviewing"
                else:self.research["reason"]="模型忙碌；保留規則核准"
            return bool(self.discovery)
        if self.in_lobby:return False
        if v=="observer_pov" and self.duel:
            ids=[k for k in self.duel["builds"] if k in s["positions"]]
            if not ids:return False
            if not self.pov:self.pov=True;self.actor=ids[0]
            elif self.actor in ids and ids.index(self.actor)+1<len(ids):self.actor=ids[ids.index(self.actor)+1]
            else:self.pov=False;self.actor=ids[0]
            self.combat_role=self.duel["builds"][self.actor];self.kit=__import__("pvp_duel").BUILDS.get(self.combat_role,"unarmed")
            self._tactical_catalog_key=None;return True
        if v=="observer_pause" and self.observer!="off":
            self.observer_paused=not self.observer_paused;return True
        if v=="observer_takeover" and (s.get("twenty",{}).get("challenge") or s.get("twenty",{}).get("apex")):return False
        if v=="observer_takeover" and s.get("twenty",{}).get("world_raid"):
            d=s["twenty"]
            if d.get("manual_actor"):
                d.pop("manual_actor",None);self.observer="duel";self.pov=False;self.move_intent=(0,0);return True
            if "a" not in s["positions"] or self.w.characters["a"].hp<=0 or d["outcome"]!="ongoing":return False
            self.actor="a";d["manual_actor"]="a";self.observer="off";self.observer_paused=False;self.pov=False;self.move_intent=(0,0);self._tactical_catalog_key=None;return True
        if v=="observer_takeover" and self.duel:return False
        if v=="observer_takeover" and self.observer!="off":
            self.observer="off";self.observer_paused=False;self.move_intent=(0,0);return True
        if self.observer!="off":return False
        if v=="smoke_death_probe" and self.smoke_fixture and self.scenario=="solo" and self.w.characters[self.actor].hp>0:
            # Only the explicitly enabled automated fixture can reduce HP. Actual damage still kills.
            self.w.characters[self.actor].hp=1
            self.move_intent=(0,0)
            return True
        if v=="start":
            self.started=True;return True
        accepted=self.apply(a)
        if accepted:self.started=True
        return accepted
    def apply(self,a):
        s=sc.state(self.w);v=a.get("action")
        if v in ("move","move_intent"):
            d=a.get("direction")
            if not isinstance(d,list) or len(d)!=2 or any(type(x) is not int for x in d) or tuple(d) not in (*sc.DIRS,(0,0)):return False
            self.move_intent=tuple(d);self.move_sprint=a.get("sprint") is True
            self.move_deadline=s["tick"]+4
            if tuple(d)!=(0,0) and not s["locks"].get(self.actor) and not s.get("manual_face",{}).get(self.actor):sc.set_facing(self.w,self.actor,d)
            return tuple(d)!=(0,0)
        if v=="finisher" and s.get("twenty",{}).get("apex",{}).get("finisher") and self.actor=="a":
            return __import__("apex_finisher").action(self,a.get("skill"))
        if v=="apex_spell" and s.get("twenty",{}).get("apex") and self.actor=="a":
            return __import__("apex_showcase").submit(self,a.get("spell"),a.get("target"))
        if v=="camp_rest" and s.get("survival"):return __import__("open_survival").rest(self)
        if v=="pickup" and isinstance(a.get("id"),str):return carry.pickup(self.w,s,self.actor,a["id"])
        if v=="special_press" and isinstance(a.get("key"),str):return special.press(self.w,s,self.actor,a["key"])
        if v=="auto_face":
            s.get("manual_face",{}).pop(self.actor,None);s["locks"].pop(self.actor,None);return True
        if v=="turn" and type(a.get("amount")) is int:return sc.turn(self.w,self.actor,a["amount"])
        if v=="aim" and isinstance(a.get("direction"),list):return sc.aim(self.w,self.actor,a["direction"])
        if v=="special" and self.scenario!="none" and isinstance(a.get("mode"),str):return special.begin(self.w,s,self.actor,a["mode"])
        if v in ("hunt_strike","hunt_heavy","quick_cut") and __import__("ranged_combat").equipped(self.w,s,self.actor):
            v={"hunt_strike":"bow_shot","hunt_heavy":"sniper_shot" if self.actor in s.get("sniper_actors",[]) else "bow_power","quick_cut":"bow_quick"}[v]
        if v in ("conceal","place_snare"):
            import duel_field
            return (duel_field.conceal if v=="conceal" else duel_field.place)(self.w,s,self.actor)
        if v=="binding_sigil":
            import ranged_support
            return ranged_support.place(self.w,s,self.actor)
        if v=="guard" and s.get("twenty",{}).get("manual_actor")==self.actor and self.actor in s["twenty"]["shield"]:
            p=s["positions"].get(self.actor)
            if p is None:return False
            f=s["facing"].get(self.actor,[1,0]);return __import__("endurance_raid").brace(self.w,s,self.actor,[p[0]+f[0],p[1]+f[1]])
        if v in sc.COMMANDS:
            if self.actor in s.get("special_attempt",{}):
                key={"hunt_strike":"J","hunt_heavy":"K","guard":"L","hunt_evade":"Space"}.get(v,"invalid")
                return special.press(self.w,s,self.actor,key)
            face=None if s["locks"].get(self.actor) else s["facing"].get(self.actor)
            if v=="hunt_evade" and isinstance(a.get("direction"),list) and tuple(a["direction"]) in sc.DIRS:face=a["direction"]
            return sc.submit(self.w,self.actor,v,face)
        if v=="scout_blink":
            target=a.get("target")
            if target is None:
                visible=self.snapshot(render=True);p=s["positions"][self.actor]
                targets=[(r["id"],r["tile"]) for r in visible["people"] if r.get("hostile") and r["hp"]>0]
                if visible.get("beast") is not None and visible["beast_hp"]>0:targets.append(("beast",visible["beast"]))
                if targets:target=min(targets,key=lambda r:sc.distance(p,r[1]))[0]
            return __import__("scout_combat").blink(self.w,s,self.actor,target)
        if v=="shadow_step":
            ok=sc.shadow_step(self.w,s,self.actor)
            if ok:self.move_intent=(0,0)
            return ok
        if v=="research_cast":
            if not self.discovery or self.research.get("status")=="reviewing":return False
            return magic.research_submit(self.w,s,self.actor,self.discovery["nodes"],self.discovery["id"])
        if v=="magic_mode":
            import cast_modes
            return cast_modes.submit(self.w,s,self.actor,a.get("spell"),a.get("mode"),a.get("size"))
        if v=="magic_fusion":return magic.fusion_submit(self.w,s,self.actor,a.get("spell"))
        if v=="magic_link":return magic.link_submit(self.w,s,self.actor,a.get("spells"))
        if v=="magic_combo":return magic.combo_submit(self.w,s,self.actor,a.get("spells"))
        if v=="magic":return magic.submit(self.w,s,self.actor,a.get("spell")) if isinstance(a.get("spell"),str) else False
        if v=="lock":sc.toggle_lock(self.w,self.actor);return True
        return False
    def step(self):
        import magic_research as research
        for kind,cid,context,result,error in self.research_jobs.poll():
            if kind=="research":
                approved=research.select(self.research,result) if not error else None
                if approved:self.discovery=approved;self.research["reason"]="AI命名與敘述；引擎已驗證效果"
                else:self.research["reason"]="模型無有效回覆；保留規則結果"
                self.research["status"]="ready"
        if self.started and not self.observer_paused:
            s=sc.state(self.w)
            if self.duel:
                import pvp_duel
                if s.get("twenty",{}).get("apex"):__import__("apex_showcase").step(self)
                elif s.get("twenty",{}).get("challenge"):__import__("ritual_challenge").step(self)
                elif s.get("twenty",{}).get("endurance"):__import__("endurance_raid").step(self)
                elif s.get("twenty"):__import__("eclipse_raid").step(self)
                elif s.get("survival"):__import__("open_survival").step(self)
                elif s.get("raid"):__import__("raid_arena").step(self)
                elif s.get("mixed"):__import__("mixed_arena").step(self)
                else:pvp_duel.step(self)
                return
            if self.observer!="off":
                import lab_observer
                view=self.snapshot()
                if s.get("terrain_v2"):
                    import battle_terrain
                    if s.get("duel_field"):
                        import duel_field
                        view=duel_field.percept(self.w,s,self.actor,view)
                    view=battle_terrain.perceive(self.w,s,self.actor,view)
                import combat_stats
                view["hp"]=100*view["hp"]/view.get("max_hp",100)
                import lab_tactical
                self.tactical_context=lab_tactical.context(view)
                self.observer_plan,self.observer_note=lab_observer.plan(view,self.observer)
                if self.tactical_policy=="bt":
                    import combat_bt
                    self.observer_plan,self.observer_note=combat_bt.plan(view,self.observer,self.bt_board)
                if self.tactical_policy=="classic":
                    import classic_tactics
                    self.observer_plan,self.observer_note=classic_tactics.plan(view,self.observer)
                if self.tactical_policy=="utility" or self.tactical_policy.startswith("tuned:"):
                    from tactical_profiles import name
                    view["tuning"]=name(self.tactical_policy)
                    self.observer_plan,self.observer_note,self.tactical_audit=lab_tactical.select(view,self.observer,self.observer_plan,self.observer_note)
                    import role_tactics
                    self.observer_plan,self.observer_note=role_tactics.apply(view,self.observer_plan,self.observer_note,self.observer)
                if s.get("terrain_v2") and not view.get("beast") and not any(x["hostile"] for x in view["people"]):
                    import duel_field
                    self.observer_plan,self.observer_note=duel_field.search(view)
                if s.get("duel_field"):
                    import duel_field
                    self.observer_plan,self.observer_note=duel_field.augment(view,self.observer_plan,self.observer_note)
                if self.tactical_policy in ("utility","classic","bt") or self.tactical_policy.startswith("tuned:"):
                    import ranged_support
                    self.observer_plan,self.observer_note=ranged_support.augment(view,self.observer_plan,self.observer_note)
                if self.tactical_policy in ("tuned:advanced","tuned:disciplined") or view.get("special"):
                    import advanced_tactics
                    self.observer_plan,self.observer_note=advanced_tactics.plan(view,self.observer_plan,self.observer_note,self.observer)
                if view.get("scout"):
                    self.observer_plan,self.observer_note=__import__("scout_combat").plan(view,self.observer_plan,self.observer_note)
                self.decision_log=[]
                for lane in ("operation","magic","combat"):
                    for action in self.observer_plan[lane]:
                        if self.combat_role=="lancer" and action["action"]=="move_intent" and action["direction"]!=[0,0]:action["sprint"]=True
                        accepted=self.apply(action)
                        self.decision_log.append({"lane":lane,"command":action,"accepted":accepted or action=={"action":"move_intent","direction":[0,0]}})
                        if accepted and action["action"] not in ("aim","move_intent"):
                            self.observer_actions+=1
                            if action["action"] in ("magic","magic_fusion","magic_mode"):self.observer_casts+=1
            if self.move_intent!=(0,0) and s["tick"]<self.move_deadline:
                during=self.actor in s["pending"]
                if sc.move(self.w,self.actor,*self.move_intent,sprint=self.move_sprint):
                    if during:self.move_attack_ticks+=1
                    if self.observer!="off":
                        self.observer_moves+=1
                        if "拉開" in self.observer_note or "避開" in self.observer_note:self.observer_retreats+=1
            sc.tick(self.w,self.actor)
            if s.get("duel_field"):
                import duel_field
                duel_field.tick(self.w,s)
            if self.scenario!="none":special.tick(self.w,s)
            if self.actor in s["pending"] and self.actor in magic.init(s)["casting"]:self.parallel_ticks+=1
    def snapshot(self,render=False):
        w=self.w;s=sc.state(w);h=hunt.state(w);m=magic.init(s);c=w.characters[self.actor];self.seq+=1
        import combat_presentation as fx
        key=(tuple(sorted(m["known"].get(self.actor,[]))),bool(s.get("lab_price_v2")),bool(s.get("long_magic")))
        if key!=self._tactical_catalog_key:
            choices=[]
            for k,spec in magic.SPELLS.items():
                if not magic.knows(s,self.actor,k):continue
                v=magic.variant(s,self.actor,k)
                reach=(v["metrics"].get("range",v["range"]) if v else spec.get("range",4))
                choices.append(dict(id=k,action="magic",mana=magic.cost(s,self.actor,k),ticks=spec["ticks"]*(3 if s.get("long_magic") else 1),focus=spec["focus"],hands=spec["hands"],range=reach,stamina=magic.stamina_price(s,spec),mode=v["mode"] if v else "primitive"))
            choices += [dict(id=x["id"],action="magic_fusion",mana=x["mana"],ticks=x["ticks"],focus=x["focus"],hands=x["hands"],stamina=magic.stamina_price(s,x)) for x in magic.fusion.options(s,self.actor)]
            self._tactical_catalog_key=key;self._tactical_catalog=choices
        choices=self._tactical_catalog
        result={"ai_settings":{"lab_policy":self.tactical_policy,"duel_policy_a":self.duel_player_policy,"duel_policy_b":self.duel_opponent_policy,"duel_opponent":self.duel_opponent,"duel_self":self.duel_self},"support_zones":s.get("support_zones",[]),"support_charges":s.get("support_charges",{}).get(self.actor,0),"support_active":any(x["actor"]==self.actor for x in s.get("support_zones",[])),"shot_stats":s.get("shot_stats",{}).get(self.actor,{}),"traps":s.get("traps",[]),"range_v2":bool(s.get("range_v2")),"sniper":self.actor in s.get("sniper_actors",[]),"duel":self.duel,"ammo":len(__import__("ranged_combat").ammo(w,self.actor)),"projectiles":s.get("projectiles",[]),"arena_size":list(sc.dimensions(s)),"combat_role":self.combat_role,"flow":bool(s.get("lab_flow")),"riposte":s.get("riposte_until",{}).get(self.actor,0)>s["tick"],"tactical_spells":choices,"tactical_audit":self.tactical_audit,"tactical_context":self.tactical_context,"physical_focus":magic.physical_focus(s,self.actor),"beast_speed":arena_monsters.profile(s)["speed"],"monster_choices":[{"id":k,"name":v["name"]} for k,v in arena_monsters.PROFILES.items()],"monster_choice":self.monster,"beast_name":arena_monsters.profile(s)["name"],"beast_facing":s.get("beast_facing",[-1,0]),"beast_armor":s.get("beast_armor",0),"beast_open":s.get("beast_open",0)>s["tick"],"shadow_available":sc.shadow_destination(w,s,self.actor) is not None,"observer_plan":self.observer_plan,"build":lab_builds.view(c,self),"focus_capacity":magic.effective_capacity(w,s,self.actor),"observer_moves":self.observer_moves,"observer_casts":self.observer_casts,"observer_retreats":self.observer_retreats,"attack_preview":fx.previews(w,s),"observer":self.observer,"observer_paused":self.observer_paused,"observer_note":self.observer_note,"observer_actions":self.observer_actions,"visual_events":fx.view(s),"cast_visual":fx.casting(s,self.actor),"gear":gear.view(w,s,self.actor),"seq":self.seq,"tick":s["tick"],"started":self.started,"lobby":self.in_lobby,"scenario":self.scenario,"catalog":lab_catalog.catalog(w,self.actor) if self.in_lobby else {},"profile":lab_catalog.profile(c) if self.in_lobby else {},"carry":carry.view(w,s,self.actor),"pack_revision":self.pack_revision,"pack_notice":self.pack_notice,"rotation":sc.attack_rotation(s,self.actor),"rotation_risk":sc.rotation_risk(s,self.actor),"commit_status":special.status(w,s,self.actor),"special_ready":self.scenario!="none" and special.eligible(w,s,self.actor),"special":s.get("special_attempt",{}).get(self.actor),"parallel_ticks":self.parallel_ticks,"move_attack_ticks":self.move_attack_ticks,"actor":self.actor,"people":[{"id":cid,"name":w.characters[cid].name,"tile":p,"facing":s["facing"].get(cid,[1,0]),"hp":w.characters[cid].hp,"max_hp":w.characters[cid].max_hp,"hostile":s["hostile"].get(cid)==self.actor,"intent":("反擊／追擊" if s["hostile"].get(cid) in s["positions"] else "迎戰" if w.characters[cid].skills.get("blade",0)>=40 else "避難"),"pending":s["pending"].get(cid),"weapon_kind":(gear.object_for(w,s,cid,"weapon") or {}).get("kind","unarmed"),"commitment":s.get("special_attempt",{}).get(cid),"guard":s["guard"].get(cid,0)>s["tick"],"trail":s["trail"].get(cid),"flash":s["flash"].get(cid,{}).get("text","")} for cid,p in s["positions"].items()],
        "hp":c.hp,"max_hp":c.max_hp,"scout":self.actor in s.get("scout_actors",[]),"blink_ready":s["tick"]>=s.get("scout_ready",{}).get(self.actor,0),"stamina":c.stamina,"max_stamina":c.max_stamina,"mana":c.mana,"max_mana":c.attributes["MANA_CAP"],"beast":s["beast"],"beast_hp":h["beast_hp"],"beast_max":arena_monsters.profile(s)["hp"],"beast_flash":s["flash"].get("beast",{}).get("text",""),"swing":s["swing"],"target":s["target"],"locked":bool(s["locks"].get(self.actor)),"queue":[x["verb"] for x in sc.queued(w,self.actor)],"stage":sc.status(w,self.actor),"move_intent":list(self.move_intent) if s["tick"]<self.move_deadline else [0,0],"cast":m["casting"].get(self.actor),"magic_queue":m["queue"].get(self.actor,[]),"combo_options":magic.combo_view(s,self.actor),"fusion_options":magic.fusion.options(s,self.actor),"research":self.research,"discovery":self.discovery,"research_nodes":__import__("magic_research").catalog(m["known"].get(self.actor,[])),"training":s.get("practice_counts",{}).get(self.actor,{}),"technique_levels":{k:v for k,v in c.skills.items() if k.startswith("technique_")},"fusion_fields":magic.fusion.view(s),"effects":m["effects"].get(self.actor,{}),"magic_note":m["notice"].get(self.actor,""),"physical_fields":__import__("magic_physics").view(s),"typed_magic_fields":magic.composition.view(s),"terrain":[list(p) for p in sorted(sc.terrain(w))],"corpses":s["corpses"],"drops":[{"id":o["id"],"tile":o["tile"],"label":o["label"]} for o in w.objects.values() if o["location"]==WILD and o["state"]=="dropped" and "tile" in o],"note":self.note}
        if s.get("survival"):
            result["survival"]=__import__("open_survival").view(s);result["survival"]["hunger"]=w.characters["a"].hunger
        if s.get("raid"):
            result["raid_ritual"]=__import__("raid_arena").ritual_view(s)
            result["attack_preview"]+=__import__("raid_arena").previews(s)
        if s.get("twenty"):
            import eclipse_raid
            result["twenty"]=eclipse_raid.view(w,s);result["attack_preview"]+=eclipse_raid.previews(s)
        if s.get("twenty",{}).get("endurance"):
            result["endurance"]=__import__("endurance_raid").view(w,s)
            if s["twenty"].get("challenge"):result["challenge"]=__import__("ritual_challenge").view(w,s)
            if s["twenty"].get("apex"):result["apex"]=__import__("apex_showcase").view(w,s)
        if s.get("beast_magic_enabled"):
            import beast_magic
            result["attack_preview"]+=beast_magic.previews(s)
            for row in result["people"]:row["beast_magic"]=beast_magic.view(s,row["id"])
        if s.get("teams"):
            for row in result["people"]:
                row["team"]=s["teams"].get(row["id"]);row["species"]=s.get("multi_species",{}).get(row["id"]);row["hostile"]=row["team"]!=s["teams"].get(self.actor)
        if s.get("terrain_v2") and self.actor in s["positions"]:
            import battle_terrain
            if (self.observer=="off" or (render and self.pov)) and not s.get("twenty",{}).get("world_raid"):
                result["perspective"]=self.actor
                import duel_field
                if s.get("duel_field"):result=duel_field.percept(w,s,self.actor,result)
                result=battle_terrain.perceive(w,s,self.actor,result)
            if (render or self.observer=="off") and not s.get("twenty",{}).get("endurance"):
                p=s["positions"][self.actor];data=battle_terrain.view(s,p)
                data["fog"]=[[x,y] for x,y,z,k in data["cells"] if not battle_terrain.actor_visible(w,s,self.actor,(x,y))] if self.observer=="off" or self.pov else []
                result["terrain_view"]=data
        return result

def _serve(port,ready_file=None,smoke_fixture=False,save_dir=None,model="basic",replay=False,report=None,replay_file=None,replay_render=False):
    from chapter_ai import NPCJobs
    jobs=NPCJobs(model)
    lab=Lab(lobby=True,smoke_fixture=smoke_fixture,model=model)
    chapter=None
    playback=None
    if replay_file:
        from combat_replay import Replay
        playback=Replay(replay_file)
        playback.paused=replay_render
    with socket.socket() as server:
        server.bind(("127.0.0.1",port));server.listen(1)
        actual_port=server.getsockname()[1]
        if ready_file:
            path=Path(ready_file);tmp=path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"port":actual_port}),encoding="utf-8")
            tmp.replace(path)
        print(f"CLAUSUS_BRIDGE_READY port={actual_port}",flush=True)
        server.settimeout(45)
        conn,_=server.accept()
        print("CLAUSUS_CLIENT_CONNECTED",flush=True)
        with conn:
            conn.settimeout(.015);conn.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1);buf=b"";next_tick=time.monotonic()
            replay_send=True
            sent_first=False
            from snapshot_delta import Stream
            stream=Stream();delta_enabled=False
            while True:
                try:
                    chunk=conn.recv(8192)
                    if not chunk:return
                    buf+=chunk
                    if len(buf)>65536:return
                    while b"\n" in buf:
                        line,buf=buf.split(b"\n",1)
                        try:
                            command=json.loads(line)
                            if isinstance(command,dict) and command.get("action")=="wire_delta":
                                delta_enabled=True;stream.reset();continue
                            if isinstance(command,dict) and command.get("action")=="wire_full":
                                stream.reset();continue
                            if playback is not None:
                                if isinstance(command,dict):
                                    playback.command(command)
                                    if command.get("action")=="replay_seek":stream.reset()
                                continue
                            if replay and isinstance(command,dict) and command.get("action")=="replay_step":
                                if chapter is not None:
                                    for _ in range(2):chapter.step()
                                    replay_send=True
                                continue
                            if isinstance(command,dict) and command.get("action")=="enter" and command.get("scenario")=="chapter" and chapter is None and lab.in_lobby:
                                from godot_chapter import Chapter
                                chapter=Chapter(save_dir=save_dir,jobs=jobs)
                                replay_send=True
                            elif chapter is not None:
                                if isinstance(command,dict) and command.get("action")=="reset":
                                    jobs.invalidate();chapter=None
                                    lab=Lab(lobby=True,smoke_fixture=smoke_fixture,model=model)
                                else:chapter.command(command)
                            else:lab.command(command)
                        except (ValueError,TypeError):pass
                except socket.timeout:pass
                now=time.monotonic()
                if (replay and replay_send) or (not replay and now>=next_tick):
                    session=playback if playback is not None else chapter if chapter is not None else lab
                    started_at=time.perf_counter_ns()
                    if not replay and (playback is None or sent_first):session.step()
                    replay_send=False
                    snap=session.snapshot(render=True) if session is lab else session.snapshot()
                    payload=(json.dumps(stream.encode(snap) if delta_enabled else snap,ensure_ascii=True,separators=(",",":"))+"\n").encode()
                    if report is not None:
                        try:report.observe(snap,(time.perf_counter_ns()-started_at)/1e6,len(payload))
                        except (OSError,ValueError):print("CLAUSUS_REPORT_NOT_SENT",flush=True)
                    try:
                        # A short read-poll interval is not a safe send deadline on Windows.
                        conn.settimeout(2.0)
                        conn.sendall(payload)
                        if not sent_first:
                            print(f"CLAUSUS_FIRST_SNAPSHOT bytes={len(payload)}",flush=True)
                            sent_first=True
                    except OSError as exc:
                        print(f"CLAUSUS_SEND_FAILED {type(exc).__name__}: {exc}",flush=True)
                        return
                    finally:conn.settimeout(.015)
                    next_tick=now+.1/(playback.speed if playback is not None else 1)
def serve(port,ready_file=None,smoke_fixture=False,save_dir=None,model="basic",replay=False,report_file=None,report_endpoint=None,replay_file=None,replay_render=False):
    from playtest_report import Report
    report=Report(report_file,report_endpoint) if (report_file or report_endpoint) and not smoke_fixture and not replay and not replay_file else None
    try:return _serve(port,ready_file,smoke_fixture,save_dir,model,replay,report,replay_file,replay_render)
    finally:
        if report is not None:
            try:report.flush()
            except (OSError,ValueError):print("CLAUSUS_REPORT_NOT_SENT",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=18765);p.add_argument("--ready-file");p.add_argument("--smoke-fixture",action="store_true");p.add_argument("--save-dir");p.add_argument("--model",default="basic");p.add_argument("--chapter-replay",action="store_true");p.add_argument("--report-file");p.add_argument("--report-endpoint");p.add_argument("--replay-file");p.add_argument("--replay-render",action="store_true");args=p.parse_args();serve(args.port,args.ready_file,args.smoke_fixture,args.save_dir,args.model,args.chapter_replay,args.report_file,args.report_endpoint,args.replay_file,args.replay_render)
