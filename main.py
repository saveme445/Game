"""Clausus player client — clean UI, local world, optional Ollama NPCs."""
import queue
import os
import alpha_story
import opportunities as opp
import night_world as night
import hunt
import spatial_combat as spatial
import storage
import json
from player_progress import STEPS,quest_index,advance_quest,chat_row,pair_history,chat_text
from datetime import datetime
from report_upload import upload_report
import daily_life as dl
import traceback
from client_support import Diagnostics,PhysicalKeys
import random
import threading
import time
import tkinter as tk
from pathlib import Path
from game import HOME,WILD,ROOMS,LODGE
import settlement as st
import manor
from map_world import MapWorld
from observer import ObserverSession,starter_world,PLACES,ITEM_NAMES,clock
from agent import OllamaPlayer,decide_grounded
from walk_scene import (WIDTH,HEIGHT,layout,spawn_for,step,reachable,adjacent,
                        seed_existing_crops,interaction_choices,still_feasible,walkable_blocks,next_step_toward,interaction_tile,player_step)
from player_ui_logic import relevant_event,player_feedback,dialogue_reply,crop_details

BG="#141e24"; PANEL="#202d32"; LINE="#35464a"; GOLD="#e4c58b"
INK="#eee6d6"; MUTED="#a6b5b1"; GREEN="#88b69a"; RED="#d78b80"
FONT="Microsoft JhengHei"; COLORS=("#dbb779","#729eb3","#c38c9e","#a28cb9","#8ab39b","#c99772")


class GameClient:
    def __init__(self,root,*,autostart=True,economy=True):
        self.root=root
        self.autostart=autostart
        self.economy=economy
        self.reactions=set()
        self.diagnostics=Diagnostics()
        self.save_dir=Path('saves')
        self.save_dir.mkdir(exist_ok=True)
        self.root.report_callback_exception=self.callback_error
        self.npc_positions={}
        self.npc_plans={}
        self.actor_ready={}
        self.last_clock=time.monotonic()
        self.last_walk=0
        self.last_status=""
        self.npc_activity={}
        self.crop_window=None
        self.overlay=None
        self.physical=PhysicalKeys()
        self.last_physical_move=0
        self.combat_keys=set()
        self.combat_releases={}
        self.terrain_cache=None
        self.render_samples=[]
        self.last_render_report=0
        self.root.bind('<Escape>',self.escape)
        self.session=None
        self.actor="a"
        self.position=None
        self.pending=queue.Queue()
        self.busy=False
        self.inflight={}
        self.worker_limit=tk.IntVar(root,value=1 if os.environ.get("GAME_DISTRIBUTED")=="1" else 2)
        self.chat_log=[]
        self.quest_done=[]
        self.guide_visible=tk.BooleanVar(root,value=True)
        self.generation=0
        self.running=False
        self.model=tk.StringVar(root,value=os.environ.get("GAME_MODEL","qwen3:4b-instruct"))
        self.enable_ai=tk.BooleanVar(root,value=True)
        self.clock_speed=tk.IntVar(root,value=1)
        self.model_state="等待決策"
        self.next_time=0
        self.last_human_action=0
        self.conversation=None
        self.interaction_target=None
        self.dialogue_drafts={}
        self.reply_job=None
        self.selected=None
        self.journal=[]
        self.toast_text=""
        self.recent_feedback=[]
        self.effects=[]
        self.combat_feedback=None
        self.hunt_event_cursor=0
        root.title("CLAUSUS | 克勞賽斯")
        root.geometry(f"{min(1240,root.winfo_screenwidth()-40)}x{min(850,root.winfo_screenheight()-90)}")
        root.minsize(900,620)
        root.configure(bg=BG)
        self.screen=tk.Frame(root,bg=BG)
        self.screen.pack(fill="both",expand=True)
        self.menu()
        root.after(50,self.tick)

    def callback_error(self,typ,value,tb):
        self.diagnostics.log("gui_error",error="".join(traceback.format_exception(typ,value,tb)))
        self.notice("發生操作錯誤，可使用問題回報保存紀錄。")

    def report(self):
        win=self.popup("問題回報")
        self.label(win,"問題回報",20,GOLD).pack(pady=8)
        self.label(win,"回報包含遊戲對話與 AI 紀錄。只有按送出才會傳到私人回報庫。",11,MUTED,wraplength=560).pack(pady=5)
        entry=tk.Text(win,height=5,bg=BG,fg=INK,insertbackground=GOLD,font=(FONT,14),wrap="word")
        entry.pack(fill="x",padx=12,pady=8)
        feedback=self.label(win,"",11,GOLD,wraplength=560); feedback.pack(pady=6)
        def export(send=False):
            state=None
            if self.session:
                state={"minute":self.world.minute,"actor":self.actor,"location":self.hero.location,"position":self.position,
                       "inventory":self.hero.inventory,"hp":self.hero.hp,"stamina":self.hero.stamina,"hunger":self.hero.hunger,
                       "npc_running":self.running,"model":self.model.get(),"npc_positions":self.npc_positions,
                       "clock_speed":self.clock_speed.get(),"residents":{cid:{"location":c.location,"activity":self.world.current_activity(cid),"ready_at":self.actor_ready.get(cid,0),"sleep_pressure":self.world.daily[cid]["sleep_pressure"]} for cid,c in self.world.characters.items()}}
            description=entry.get("1.0","end").strip()
            path=self.diagnostics.folder/("report_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
            try:
                self.diagnostics.export(path,self.session.story() if self.session else "",state,description)
                feedback.config(text="已匯出："+str(path.resolve()))
            except OSError as exc:
                feedback.config(text="匯出失敗："+str(exc)); return
            if not send or getattr(self,"report_uploading",False): return
            self.report_uploading=True
            send_button.config(state="disabled")
            feedback.config(text="本機 ZIP 已保留，正在送出至私人 GitHub 回報庫…")
            results=queue.Queue()
            def worker():
                try: results.put((True,upload_report(path,description)))
                except Exception as exc: results.put((False,str(exc)))
            def poll():
                try: ok,message=results.get_nowait()
                except queue.Empty:
                    self.root.after(150,poll); return
                self.report_uploading=False
                self.diagnostics.log("report_upload",success=ok,message=message)
                if feedback.winfo_exists():
                    feedback.config(text=("回報成功："+message) if ok else ("未確認送出："+message+"\n本機 ZIP 已保留："+str(path)))
                    send_button.config(state="normal")
                else: self.notice("回報成功："+message if ok else "回報未確認送出；本機 ZIP 已保留。")
            threading.Thread(target=worker,daemon=True).start()
            self.root.after(150,poll)
        self.button(win,"匯出回報 ZIP",export).pack(pady=5)
        send_button=self.button(win,"送出至 GitHub（私人）",lambda:export(True),True)
        if os.environ.get("GAME_DISTRIBUTED")!="1": send_button.pack(pady=5)
        else: self.label(win,"封閉測試：匯出 ZIP 後私下交給開發者，不需要 GitHub 帳號。",10,MUTED,wraplength=520).pack(pady=4)
        if getattr(self,"report_uploading",False): send_button.config(state="disabled")
        self.button(win,"返回",self.close_panel).pack(pady=5)
        entry.focus_set()

    def clear(self):
        self.close_panel(restore=False)
        for child in self.screen.winfo_children(): child.destroy()

    def button(self,parent,text,command,primary=False):
        return tk.Button(parent,text=text,command=command,bg=GOLD if primary else PANEL,
                         fg=BG if primary else INK,activebackground="#bda778" if primary else LINE,
                         activeforeground=BG if primary else INK,relief="flat",bd=0,
                         padx=12,pady=7,font=(FONT,13,"bold" if primary else "normal"),cursor="hand2")

    def label(self,parent,text="",size=11,color=INK,bg=PANEL,**kw):
        return tk.Label(parent,text=text,font=(FONT,max(12,size+1)),fg=color,bg=bg,**kw)

    def menu(self):
        self.running=False
        self.generation+=1
        self.reply_job=None
        self.conversation=None
        self.session=None
        self.clear()
        art=tk.Canvas(self.screen,bg="#182b35",highlightthickness=0)
        art.pack(fill="both",expand=True)
        def paint(event=None):
            art.delete("all")
            w,h=art.winfo_width(),art.winfo_height()
            art.create_rectangle(0,0,w,h,fill="#182c37",outline="")
            for i in range(24):
                q=i/23
                col="#%02x%02x%02x"%(int(23+35*q),int(42+25*q),int(55+17*q))
                art.create_rectangle(0,i*h/24,w,(i+1)*h/24,fill=col,outline="")
            art.create_oval(w*.73,h*.12,w*.82,h*.12+w*.09,fill="#dec58e",outline="")
            for points,col in [([(0,.57),(.16,.31),(.28,.48),(.43,.13),(.58,.51),(.72,.31),(1,.54)],"#40555e"),
                               ([(0,.69),(.20,.49),(.37,.62),(.58,.39),(.77,.61),(1,.44)],"#324a4e"),
                               ([(0,.78),(.26,.65),(.50,.76),(.72,.58),(1,.73)],"#243d3e")]:
                art.create_polygon(*[v for x,y in points+[(1,1),(0,1)] for v in (x*w,y*h)],fill=col,outline="")
            for j in range(38):
                x=(j*83%997)/997*w; y=h*(.77+(j*31%100)/530)
                s=8+j%5*3
                art.create_polygon(x,y-s*2,x-s,y,x+s,y,fill="#192e30",outline="")
            art.create_text(w*.5,h*.22,text="C L A U S U S",fill=GOLD,font=("Georgia",42,"bold"))
            art.create_text(w*.5,h*.31,text="克 勞 賽 斯",fill=INK,font=(FONT,26,"bold"))
            art.create_text(w*.5,h*.37,text="戰後復興  ·  你的故事由此開始",fill="#c4d0c9",font=(FONT,13))
            art.create_window(w*.5,h*.61,window=menu,width=320)
            art.create_text(w*.5,h*.95,text="村落原型  /  LOCAL WORLD",fill=MUTED,font=(FONT,10))
        menu=tk.Frame(art,bg=BG,padx=24,pady=18)
        self.button(menu,"第一章：黎明之前",self.new_alpha_game,True).pack(fill="x",pady=5)
        self.button(menu,"農奴人生（自由模式）",self.new_serf_game).pack(fill="x",pady=5)
        self.button(menu,"開始新人生",self.new_game).pack(fill="x",pady=5)
        self.button(menu,"繼續遊戲",self.load_game).pack(fill="x",pady=5)
        self.button(menu,"設定",self.settings).pack(fill="x",pady=5)
        self.button(menu,"問題回報",self.report).pack(fill="x",pady=5)
        self.button(menu,"離開",self.root.destroy).pack(fill="x",pady=5)
        art.bind("<Configure>",paint)

    def new_game(self):
        self.open_world(starter_world(mapped=True,survival=True),new=True)

    def new_alpha_game(self):
        self.new_serf_game()
        alpha_story.enable_extended(self.world)
        spatial.enable(self.world)
        self.guide_visible.set(True)
        self.refresh()
        win=self.popup("故事序章")
        self.label(win,"第一章：黎明之前",21,GOLD).pack(pady=12)
        self.button(win,"開始我的人生",self.close_panel,True).pack(side="bottom",pady=12)
        box=tk.Text(win,bg=BG,fg=INK,wrap="word",font=(FONT,13),relief="flat")
        box.pack(fill="both",expand=True,padx=18,pady=8)
        box.insert("1.0",alpha_story.EXTENDED_INTRO); box.config(state="disabled")

    def new_serf_game(self):
        w=starter_world(mapped=True,survival=True)
        w.realtime=True; w.enable_living(new=True); w.enable_settlement("a",new=True)
        manor.enable(w,"a")
        self.open_world(w)
        self.guide_visible.set(False)
        self.refresh_guide()
        m=manor.state(w)
        self.npc_positions[m["steward"]]=(HOME,(self.position[0]-1,self.position[1]))
        self.notice("你是領地農奴。管事就在你身邊；按 E 互動，可以服從或拒絕。")
        self.run_estate()
        self.draw()

    def open_world(self,world,new=False):
        self.generation+=1
        self.session=ObserverSession(world)
        spatial.enable(world)
        self.last_combat_tick=time.monotonic()
        self.combat_facing=None
        world.realtime=True
        world.enable_living(new=new)
        self.npc_positions={}
        self.npc_plans={}
        self.actor_ready={}
        self.npc_activity={}
        self.model_state="等待決策"
        self.last_clock=time.monotonic()
        self.diagnostics.log("world_open",new=new,minute=world.minute)
        self.reply_job=None
        self.conversation=None
        self.interaction_target=None
        self.dialogue_drafts={}
        self.journal=[]
        self.recent_feedback=[]
        self.effects=[]
        self.combat_feedback=None
        self.hunt_event_cursor=len(world.life_events)
        self.chat_log=[]
        self.quest_done=[]
        self.selected=None
        self.actor=world.settlement["manor"]["tenant"] if manor.state(world) else next((cid for cid,c in world.characters.items() if c.hp>0),next(iter(world.characters)))
        self.reactions=set()
        if self.economy: world.enable_settlement(self.actor,new=new)
        elif new: seed_existing_crops(world)
        self.manor_cursor=len(manor.state(world)["history"]) if manor.state(world) else 0
        self.position=spawn_for(world,self.actor)
        if spatial.state(world) and self.actor in spatial.state(world)["positions"]:
            self.position=tuple(spatial.state(world)["positions"][self.actor])
        self.running=self.enable_ai.get() and self.autostart
        self.clear()
        self.build_game()
        self.notice("自由探索：可交談、戰鬥、耕種或交易，不必解主線。")

    @property
    def world(self): return self.session.world

    @property
    def hero(self): return self.world.characters[self.actor]

    def build_game(self):
        top=tk.Frame(self.screen,bg=PANEL,padx=20,pady=10); top.pack(fill="x")
        self.label(top,"CLAUSUS",17,GOLD).pack(side="left")
        # Dedicated clock strip prevents toolbar buttons from clipping the time.
        for text,fn in (("主選單",self.menu),("回報",self.report),("設定",self.settings),("存檔",self.save_game),("讀檔",self.load_game),("日誌",self.show_journal),("背包",self.show_bag)):
            self.button(top,text,fn).pack(side="right",padx=3)
        clockbar=tk.Frame(self.screen,bg=BG,padx=20,pady=6); clockbar.pack(fill="x")
        self.time_label=self.label(clockbar,"",15,GOLD,BG); self.time_label.pack(side="left")
        self.clock_hint=self.label(clockbar,"",10,MUTED,BG); self.clock_hint.pack(side="right")
        for n in (6,3,1):
            self.button(clockbar,f"×{n}",lambda v=n:self.set_speed(v)).pack(side="right",padx=2)
        self.button(clockbar,"新手指引",self.toggle_guide,True).pack(side="right",padx=8)
        self.guide=self.label(self.screen,"",11,GOLD,BG,wraplength=850,justify="left",anchor="w",padx=20,pady=5)
        self.guide.pack(fill="x")
        body=tk.Frame(self.screen,bg=BG,padx=16); body.pack(fill="both",expand=True,pady=(4,14))
        side=tk.Frame(body,bg=PANEL,padx=16,pady=18,width=245)
        side.pack(side="right",fill="y",padx=(14,0)); side.pack_propagate(False)
        self.label(side,"我的人物",10,MUTED).pack(anchor="w")
        self.name_label=self.label(side,"",20,GOLD); self.name_label.pack(anchor="w",pady=(3,16))
        self.stats={}
        for key,title,color in (("hp","生命",RED),("stamina","體力",GREEN),("hunger","飢餓","#d8b56b"),("mana","魔力","#80a8d3"),("sleep","睡意","#b79cc9")):
            row=tk.Frame(side,bg=PANEL); row.pack(fill="x",pady=(8,3))
            self.label(row,title,11).pack(side="left")
            val=self.label(row,"",10,MUTED); val.pack(side="right")
            bar=tk.Canvas(side,height=7,bg=LINE,highlightthickness=0); bar.pack(fill="x")
            self.stats[key]=(val,bar,color)
        tk.Frame(side,bg=LINE,height=1).pack(fill="x",pady=20)
        self.label(side,"隨身物資",10,MUTED).pack(anchor="w")
        self.bag_label=self.label(side,"",13,justify="left"); self.bag_label.pack(anchor="w",pady=8)
        self.label(side,"村落生活",10,MUTED).pack(anchor="w",pady=(18,5))
        self.farm_label=self.label(side,"",11,justify="left",wraplength=205); self.farm_label.pack(anchor="w")
        self.work_progress=tk.Canvas(side,height=8,bg=LINE,highlightthickness=0)
        self.work_progress.pack(fill="x",pady=(5,0))
        self.ai_label=self.label(side,"",10,MUTED,wraplength=205,justify="left"); self.ai_label.pack(side="bottom",anchor="w")
        self.canvas=tk.Canvas(body,bg="#0d191d",highlightthickness=0)
        self.canvas.pack(side="left",fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.canvas.bind("<Button-1>",self.click)
        self.canvas.bind("<KeyPress>",self.key)
        self.canvas.bind("<KeyRelease>",self.key_release)
        self.canvas.bind("<FocusOut>",self.clear_combat_keys,add="+")
        self.terrain_cache=None
        bottom=tk.Frame(self.screen,bg=PANEL,padx=18,pady=11); bottom.pack(fill="x")
        self.hint=self.label(bottom,"",13,GOLD); self.hint.pack(anchor="w")
        self.toast=self.label(bottom,"",11,INK,wraplength=850,justify="left"); self.toast.pack(anchor="w",pady=(4,2))
        self.event_preview=self.label(bottom,"",10,MUTED,wraplength=850,justify="left"); self.event_preview.pack(anchor="w",pady=(0,4))
        chatbar=tk.Frame(bottom,bg=PANEL); chatbar.pack(fill="x",pady=(0,5))
        self.chat_preview=self.label(chatbar,"尚無對話",11,MUTED,wraplength=620,anchor="w",justify="left"); self.chat_preview.pack(side="left",fill="x",expand=True)
        self.button(chatbar,"完整聊天紀錄",self.show_chat).pack(side="right")
        row=tk.Frame(bottom,bg=PANEL); row.pack(fill="x")
        self.label(row,"WASD / 方向鍵  移動",11,MUTED).pack(side="left",padx=(0,18))
        for key,text,fn in (("E","互動",self.interact),("F","吃飯",lambda:self.act({"action":"eat"})),
                            ("R","休息",self.rest_or_wake),("T","採收",self.harvest_selected)):
            btn=self.button(row,key+"  "+text,fn,key=="E"); btn.pack(side="left",padx=3)
            if key=="R": self.rest_button=btn
        self.hunt_bar=tk.Frame(bottom,bg=PANEL)
        self.hunt_status=self.label(self.hunt_bar,"",12,GOLD,wraplength=300,justify="left")
        self.hunt_status.pack(side="left",fill="x",expand=True)
        self.hunt_buttons={}
        for v,label in (("hunt_strike","J 攻擊"),("hunt_heavy","K 重擊"),("guard","L 防禦"),("hunt_evade","空白 閃避")):
            b=self.button(self.hunt_bar,label,lambda a=v:self.combat_input(a))
            b.pack(side="left",padx=2); self.hunt_buttons[v]=b
        self.button(self.hunt_bar,"Tab 鎖定",self.toggle_combat_lock).pack(side="left",padx=2)
        self.refresh()
        self.root.after_idle(self.refresh)
        self.canvas.focus_set()

    def scene(self):
        s=layout(self.world,self.hero.location)
        for cid in list(s["people"]):
            if cid==self.actor: s["people"][cid]=self.position
            else:
                old=self.npc_positions.get(cid)
                if old is None or old[0]!=self.hero.location:
                    old=(self.hero.location,s["people"][cid]); self.npc_positions[cid]=old
                s["people"][cid]=old[1]
        if self.hero.location==WILD and spatial.active(self.world):
            spatial.ensure(self.world,s["people"])
            s["people"]={cid:tuple(p) for cid,p in spatial.state(self.world)["positions"].items()}
            if self.actor in s["people"]:self.position=s["people"][self.actor]
        return s

    def choices(self):
        return interaction_choices(self.world,self.scene(),self.position,self.actor,self.selected)

    def refresh(self,combat_frame=False):
        if not hasattr(self,"canvas") or not self.canvas.winfo_exists(): return
        c=self.hero
        self.time_label.config(text=dl.time_label(self.world.minute)+"  |  "+("村落廣場" if c.location==HOME and self.world.settlement is not None else PLACES[c.location]))
        self.clock_hint.config(text="戰鬥中｜時間 ×1" if spatial.active(self.world) and c.location==WILD else f"時間 ×{self.clock_speed.get()} · {24/self.clock_speed.get():g} 分/日")
        if not combat_frame:self.refresh_guide()
        h=hunt.view(self.world,self.actor)
        if self.conversation and self.conversation["window"].winfo_exists():
            target=self.conversation["target"]
            if not reachable(self.scene(),self.position,{"action":"talk","target":target},self.world):
                self.conversation["status"].config(text="對方已離開或無法交談；未送出的文字仍保留。")
        if h and (h["danger"] or h["pursued"]) and c.hp>0:
            if not self.hunt_bar.winfo_manager(): self.hunt_bar.pack(fill="x",pady=(5,0))
            remaining=max(0,h["dawn"]-self.world.minute)
            warning="｜察覺攻擊準備" if h["incoming"] else ""
            queued="｜攻擊蓄力中" if h["attack_due"] is not None else ""
            queue_text=""
            if spatial.active(self.world):
                q=spatial.queued(self.world,self.actor)
                queue_text="\n待執行："+(" → ".join(spatial.COMMAND_LABEL[c["verb"]] for c in q) if q else "無")
            self.hunt_status.config(text=f"{h['beast_name'] or '追捕'}｜距黎明 {remaining//60}h {remaining%60}m"+("\n"+spatial.status(self.world,self.actor)+queue_text if spatial.active(self.world) else warning+queued))
            awake=self.world.current_activity(self.actor)=="awake"
            for v,b in self.hunt_buttons.items():
                legal=spatial.available(self.world,self.actor,v) if spatial.state(self.world) else awake and (h["can_evade"] if v=="hunt_evade" else c.stamina>=2 if v=="guard" else h["danger"] and h["strike_ready"] and c.stamina>=(14 if v=="hunt_heavy" else 8))
                b.config(state="normal" if legal else "disabled")
        elif self.hunt_bar.winfo_manager(): self.hunt_bar.pack_forget()
        if combat_frame:
            for key,value,cap in (("hp",c.hp,100),("stamina",c.stamina,c.max_stamina)):
                val,bar,col=self.stats[key]
                val.config(text=f"{value:.0f} / {cap:.0f}")
                bar.delete("all")
                bar.create_rectangle(0,0,max(1,bar.winfo_width())*min(1,value/max(1,cap)),8,fill=col,outline="")
            self.draw()
            return
        activity=self.world.current_activity(self.actor)
        self.rest_button.config(text="R  中斷勞役" if activity=="labor" else "R  結束休息" if activity!="awake" else "R  休息")
        self.chat_preview.config(text=chat_text(self.chat_log[-1]) if self.chat_log else "尚無對話")
        self.name_label.config(text=c.name+(" · 無籍農奴" if hunt.stripped(self.world,self.actor) else " · 農奴" if manor.state(self.world) else ""))
        self.work_progress.delete("all")
        m=manor.state(self.world)
        if m and m["status"]=="working":
            fraction=max(0,min(1,1-(m["work_until"]-self.world.minute)/manor.WORK))
            self.work_progress.create_rectangle(0,0,self.work_progress.winfo_width()*fraction,8,fill=GOLD,outline="")
        for key,value,cap in (("hp",c.hp,100),("stamina",c.stamina,c.max_stamina),("hunger",c.hunger,100),("mana",c.mana,c.attributes["MANA_CAP"]),("sleep",self.world.daily[self.actor]["sleep_pressure"],100)):
            val,bar,col=self.stats[key]
            val.config(text=f"{value:.0f} / {cap:.0f}")
            bar.delete("all")
            bar.create_rectangle(0,0,max(1,bar.winfo_width())*min(1,value/max(1,cap)),8,fill=col,outline="")
        supplies="\n".join(f"{ITEM_NAMES[k]}    × {c.inventory.get(k,0)}" for k in ITEM_NAMES)
        if self.world.settlement is not None:
            acc=st.account(self.world,self.actor)
            supplies+=f"\n錢幣 × {acc['coins']}  種子 × {acc['seed']}\n待繳糧稅：{acc['tax']} 份"
        self.bag_label.config(text=supplies)
        p=self.world.observe(self.actor).get("food_production")
        self.farm_label.config(text=f"成熟農田：{p['ready']} 塊\n已整理：{p['planted']} / 配給 {p['capacity']} 塊" if p else "探索村落，與居民交流")
        if manor.state(self.world):
            m=manor.state(self.world)
            self.farm_label.config(text=self.farm_label.cget("text")+"\n"+self.estate_status(m))
        count=sum(x.hp>0 and x.id!=self.actor and x.location==c.location for x in self.world.characters.values())
        status=(f"{len(self.inflight)} 筆思考請求中" if self.busy else self.model_state) if self.running else "暫停"
        self.ai_label.config(text=f"本場景居民：{count} 人\nNPC：{status}"+("\n基礎模式・規則型人物" if self.model.get()=="basic" else ""))
        self.draw()

    def set_speed(self,n):
        self.clock_speed.set(n)
        self.refresh()
        if self.canvas.winfo_exists(): self.canvas.focus_set()

    def toggle_guide(self):
        self.guide_visible.set(not self.guide_visible.get())
        self.refresh_guide()
        self.canvas.focus_set()

    def refresh_guide(self):
        if alpha_story.state(self.world):
            self.guide.config(text=("第一章：黎明之前" if night.state(self.world) else alpha_story.TITLE)+"｜"+alpha_story.objective(self.world) if self.guide_visible.get() else "",wraplength=850)
            return
        if manor.state(self.world):
            self.guide.config(text="領地生活｜"+self.estate_status(manor.state(self.world)) if self.guide_visible.get() else "")
            return
        i=quest_index(self.quest_done)
        self.guide.config(text=("新手主線｜戰後的第一天    已完成，接下來自由探索。" if i==len(STEPS)
                           else f"新手主線｜戰後的第一天  {i+1}/{len(STEPS)}  ·  {STEPS[i][1]}：{STEPS[i][2]}") if self.guide_visible.get() else "")

    def render_chat(self,box,rows):
        if not box.winfo_exists(): return
        old=box.yview()
        box.config(state="normal"); box.delete("1.0","end")
        box.insert("end","\n\n".join(chat_text(r) for r in rows) or "尚無對話")
        box.config(state="disabled")
        if not old or old[1]>=.98: box.see("end")
        else: box.yview_moveto(old[0])

    def record_chat(self,row):
        if row is None: return
        self.chat_log.append(row)
        if self.conversation and self.conversation["window"].winfo_exists():
            c=self.conversation
            self.render_chat(c["box"],pair_history(self.chat_log,self.actor,c["target"]))
        if getattr(self,"chat_box",None) is not None and self.chat_box.winfo_exists():
            self.render_chat(self.chat_box,self.chat_log)
        if hasattr(self,"chat_preview") and self.chat_preview.winfo_exists():
            self.chat_preview.config(text=chat_text(row))

    def record_event(self,event):
        self.record_chat(chat_row(event,self.actor))
        self.quest_done=advance_quest(self.quest_done,event,self.actor)
        if event["ok"] and relevant_event(event,self.actor):
            verb=event["action"]["action"]
            target=event["action"].get("target")
            if event.get("damage",0)>0:
                self.effects.append((time.monotonic()+2.0,target,f"-{event['damage']}","#ff9a88"))
                if self.combat_feedback is not None and self.combat_feedback.winfo_exists():
                    self.combat_feedback.config(text=player_feedback(event),fg=RED)
            elif verb=="harvest": self.effects.append((time.monotonic()+2.0,self.actor,f"+{event['produced']} 糧食",GOLD))
            elif verb=="sow": self.effects.append((time.monotonic()+2.0,self.actor,"已播種",GREEN))
            elif verb=="parcel_return": self.effects.append((time.monotonic()+2.0,event["actor"],f"+{event['coins']} 錢幣",GOLD))
            elif verb=="parcel_keep": self.effects.append((time.monotonic()+2.0,event["actor"],f"+{event['produced']} 糧食",GOLD))
            elif verb=="parcel_recover": self.effects.append((time.monotonic()+2.0,event["actor"],"發現糧袋",GOLD))
            elif verb=="eat": self.effects.append((time.monotonic()+2.0,self.actor,"已進食",GREEN))
        if self.world.settlement is not None and event["ok"] and event["action"]["action"] in ("talk","give","promise","seize_food","attack","wake_other","manor_demand","manor_punish","manor_refuse","parcel_return"):
            target=event["action"].get("target")
            if target in self.world.characters and target!=self.actor and self.world.characters[target].hp>0:
                self.reactions.add(target)
                self.actor_ready[target]=self.world.minute
                self.npc_plans.pop(target,None)

    def show_chat(self):
        win=self.popup("完整聊天紀錄")
        self.label(win,"聊天紀錄",20,GOLD).pack(pady=10)
        self.button(win,"返回",self.close_panel).pack(side="bottom",pady=8)
        frame=tk.Frame(win,bg=PANEL); frame.pack(fill="both",expand=True,padx=12,pady=8)
        bar=tk.Scrollbar(frame); bar.pack(side="right",fill="y")
        self.chat_box=tk.Text(frame,bg=BG,fg=INK,wrap="word",font=(FONT,14),relief="flat",yscrollcommand=bar.set)
        self.chat_box.pack(side="left",fill="both",expand=True)
        bar.config(command=self.chat_box.yview)
        self.render_chat(self.chat_box,self.chat_log)

    def notice(self,text):
        self.toast_text=text
        if not self.recent_feedback or self.recent_feedback[-1]!=text:
            self.recent_feedback.append(text)
            self.recent_feedback=self.recent_feedback[-3:]
        if hasattr(self,"toast") and self.toast.winfo_exists():
            self.toast.config(text=text)
            self.event_preview.config(text="  ｜  ".join(self.recent_feedback[:-1]))
        # Never steal focus from IME composition or another open window.

    def draw(self):
        cv=self.canvas
        if not cv.winfo_exists(): return
        started=time.perf_counter()
        w,h=cv.winfo_width(),cv.winfo_height()
        if min(w,h)<10: return
        s=self.scene()
        size=min((w-20)/WIDTH,(h-20)/HEIGHT)
        ox=(w-WIDTH*size)/2; oy=(h-HEIGHT*size)/2
        self.transform=(ox,oy,size)
        outdoor=self.hero.location in (HOME,WILD)
        def lit(col): return dl.tint(col,self.world.minute) if outdoor else col
        def rect(x,y,a,b,col,outline=""):
            return cv.create_rectangle(ox+x*size,oy+y*size,ox+a*size,oy+b*size,fill=lit(col),outline=outline)
        def poly(points,col):
            cv.create_polygon(*[v for x,y in points for v in (ox+x*size,oy+y*size)],fill=lit(col),outline="")
        def txt(x,y,t,col=INK,fs=.36):
            cv.create_text(ox+x*size,oy+y*size,text=t,fill=col,font=(FONT,max(12,int(size*fs)),"bold"))
        form=night.form(self.world) if self.hero.location==WILD else None
        cache=(str(cv),w,h,self.hero.location,form,tuple(sorted(night.tiles(self.world))) if form else (),lit("#64845c"),lit("#b4a27a"),tuple(s["doors"].items()),s["field_gate"],bool(night.form(self.world)))
        if cache!=self.terrain_cache:
            cv.delete("all")
            self.terrain_cache=cache
            rect(0,0,WIDTH,HEIGHT,night.COLORS[form][0] if form else "#64845c" if outdoor else "#a58b68")
            for y in range(HEIGHT):
                for x in range(WIDTH):
                    q=(x*17+y*31)%11
                    if outdoor and q<4: rect(x+.12,y+.18,x+.25,y+.31,"#759168")
                    if not outdoor: rect(x,y+.92,x+1,y+.97,"#8c7558")
            # Decorative paths are traversable; collision remains the engine adapter's objects.
            if outdoor:
                rect(0,14.94,WIDTH,17.08,"#8c8c65")
                rect(0,15.08,WIDTH,16.94,"#b4a27a")
                rect(12,11.8,14,16,"#b4a27a")
                for x in range(WIDTH):
                    rect(x+.15,15.33+(x%3)*.43,x+.28,15.42+(x%3)*.43,"#a18f70")
            if form:
                for x,y in night.tiles(self.world):
                    rect(x+.06,y+.06,x+.94,y+.94,night.COLORS[form][1])
                txt(WIDTH/2,.6,night.NAMES[form]+"｜注意暴露時間",GOLD,.52)
            elif self.hero.location==HOME and night.form(self.world):
                txt(WIDTH/2,.6,"教會結界・村內地貌穩定",GOLD,.48)
            for dest,(x,y) in s["doors"].items():
                rect(x-.1,y-.15,x+1.1,y+1,"#3a4b4c")
                rect(x+.12,y+.05,x+.88,y+.97,"#756044")
                txt(x+.5,y-.3,"我的家" if dest==ROOMS[0] and self.world.settlement is not None else PLACES[dest],GOLD)
            if s["field_gate"]:
                x,y=s["field_gate"]; rect(x,y,x+1,y+1,"#8b714a"); txt(x+.5,y+.5,"田",GOLD)
            cv.addtag_all("terrain_cache")
        else:
            for item in cv.find_withtag("dynamic"):cv.delete(item)
        # Tag only newly rendered objects and effects at the end of this frame.
        for oid,(x,y) in s["objects"].items():
            o=self.world.objects[oid]; kind=o["kind"]
            if kind=="farm_plot":
                rect(x,y,x+1,y+1,"#594a35")
                rect(x+.04,y+.04,x+.96,y+.96,"#8d6946")
                for off in (.25,.5,.75): rect(x+.09,y+off,x+.91,y+off+.035,"#705035")
                if self.world.settlement is not None and o.get("farm_owner")==self.actor:
                    rect(x+.03,y+.03,x+.97,y+.97,"","#baaa70")
                empty=self.world.settlement is not None and o.get("crop") is None
                if empty: continue
                ripe=self.world.minute>=o["ready_minute"]
                for j in (.22,.5,.78):
                    rect(x+j-.035,y+.26,x+j+.035,y+.82,"#73944e")
                    poly([(x+j,y+.24),(x+j-.14,y+.48),(x+j+.13,y+.43)],"#e1ca70" if ripe else "#98b96b")
                    poly([(x+j,y+.55),(x+j-.13,y+.69),(x+j+.14,y+.65)],"#bfb960" if ripe else "#83a960")
            elif kind=="lost_parcel":
                poly([(x+.1,y+.85),(x+.18,y+.3),(x+.39,y+.2),(x+.36,y+.04),(x+.64,y+.04),(x+.61,y+.2),(x+.82,y+.3),(x+.9,y+.85)],"#b18a54")
                rect(x+.3,y+.18,x+.7,y+.25,"#604c37"); txt(x+.5,y-.3,"遺失糧袋",GOLD,.4)
                txt(x+.5,y+.58,"!",GOLD,.5)
            elif kind=="notice_board":
                rect(x+.17,y+.15,x+.83,y+.8,"#69513b"); rect(x+.23,y+.18,x+.77,y+.63,"#e6d2a4")
                txt(x+.5,y+.4,"!", "#55432e",.58); txt(x+.5,y-.25,"告示牌",GOLD,.4)
            elif kind in ("market","tax_office"):
                rect(x-.15,y-.1,x+1.15,y+1,"#b29358" if kind=="market" else "#697d98")
                txt(x+.5,y+.5,"商" if kind=="market" else "稅",INK,.55)
                txt(x+.5,y-.25,o["label"],GOLD,.33)
            elif kind=="stone":
                k=min(.48,.28*o["size"])
                poly([(x+.5-k,y+.75),(x+.3,y+.22),(x+.67,y+.15),(x+.5+k,y+.53),(x+.75,y+.85)],"#7e918a")
                poly([(x+.3,y+.22),(x+.67,y+.15),(x+.75,y+.4),(x+.44,y+.45)],"#b2bcb0")
            elif kind=="wood":
                rect(x+.18,y+.36,x+.85,y+.75,"#815b3c")
                rect(x+.18,y+.36,x+.37,y+.75,"#c99e65")
            elif kind=="food":
                rect(x+.28,y+.28,x+.72,y+.77,"#d6b15a")
                rect(x+.44,y+.17,x+.56,y+.31,"#466b40")
            else:
                rect(x+.08,y+.1,x+.92,y+.9,{"bed":"#7f94b2","sofa":"#709685","table":"#8c603d","stove":"#687378"}.get(kind,"#9b886c"))
                rect(x+.14,y+.15,x+.86,y+.3,"#d4c4a6")
                txt(x+.5,y+.58,o["label"][:2])
            if oid==self.selected: rect(x-.06,y-.06,x+1.06,y+1.06,"","#f7de9b")
        cs=spatial.state(self.world) if self.hero.location==WILD else None
        if cs and cs["beast"] is not None and (spatial.active(self.world) or hunt.state(self.world)["beast_hp"]<=0):
            x,y=cs["beast"]
            swing=cs["swing"]
            if swing:
                for tx,ty in spatial.beast_cells(cs):
                    cv.create_rectangle(ox+tx*size,oy+ty*size,ox+(tx+1)*size,oy+(ty+1)*size,fill="#6d3028",outline="#ff996c",width=3)
                txt(x+.5,y+.6,"!", "#ffe2a8",.7)
            dead=hunt.state(self.world)["beast_hp"]<=0
            # Original procedural placeholder; no borrowed image.
            if dead:
                poly([(x-.1,y+.65),(x+.2,y+.28),(x+1.15,y+.52),(x+1.35,y+.85),(x+.1,y+.9)],"#5a5757")
                txt(x+.5,y-.3,"獵獸屍體",MUTED,.42)
            else:
                poly([(x-.35,y+.65),(x-.1,y+.27),(x+.2,y+.12),(x+.95,y+.23),(x+1.3,y+.48),(x+1.15,y+.8),(x+.25,y+.82)],"#657779")
                for off in (.1,.35,.6,.85):
                    poly([(x+off,y+.3),(x+off+.12,y-.17),(x+off+.25,y+.31)],"#c3c8b9")
                rect(x+.03,y+.7,x+.23,y+1,"#45575a");rect(x+.83,y+.7,x+1.02,y+1,"#45575a")
                cv.create_oval(ox+(x+1.03)*size,oy+(y+.38)*size,ox+(x+1.14)*size,oy+(y+.49)*size,fill="#ffb359",outline="")
                txt(x+.5,y-.55,"棘脊獵獸", "#ffcfad",.48)
                txt(x+.5,y-1.05,("準備"+swing.get("kind","撲擊")) if swing else "追擊中" if cs["target"] else "徘徊", "#ffb58a",.4)
                if cs["locks"].get(self.actor):
                    cv.create_oval(ox+(x-.35)*size,oy+(y-.35)*size,ox+(x+1.35)*size,oy+(y+1.1)*size,outline="#f6d584",width=3)
                if swing:
                    ratio=max(0,min(1,(swing["due"]-cs["tick"])/10))
                    rect(x-.2,y-.13,x+1.2,y-.04,"#513b35")
                    rect(x-.2,y-.13,x-.2+1.4*ratio,y-.04,"#ff9262")
            for cid,p in cs["corpses"].items():
                px,py=p;rect(px+.1,py+.35,px+.9,py+.75,"#635456")
                txt(px+.5,py-.1,self.world.characters[cid].name+"・倒下",MUTED,.35)
            if "beast" in cs["flash"]:txt(x+.5,y-1.5,cs["flash"]["beast"]["text"],"#ffcfad",.58)
        for i,(cid,(x,y)) in enumerate(s["people"].items()):
            col=GOLD if cid==self.actor else COLORS[i%len(COLORS)]
            rect(x+.12,y+.83,x+.88,y+.99,"#415e42")
            rect(x+.28,y+.66,x+.43,y+.94,"#354044"); rect(x+.57,y+.66,x+.72,y+.94,"#354044")
            rect(x+.2,y+.35,x+.8,y+.72,col)
            rect(x+.31,y+.08,x+.69,y+.39,"#d7ad89")
            rect(x+.26,y+.03,x+.74,y+.15,"#514638")
            rect(x+.37,y+.22,x+.41,y+.27,"#343636"); rect(x+.59,y+.22,x+.63,y+.27,"#343636")
            txt(x+.5,y-.2,self.world.characters[cid].name,GOLD if cid==self.actor else INK,.34)
            if cs:
                facing=cs["facing"].get(cid,(1,0))
                dx,dy=facing
                cv.create_line(ox+(x+.5)*size,oy+(y+.5)*size,ox+(x+.5+.7*dx)*size,oy+(y+.5+.7*dy)*size,fill="#f7dfa3",width=2,arrow="last")
                if cid in cs["pending"]:
                    pending=cs["pending"][cid]
                    rect(x-.1,y-.1,x+1.1,y+1.1,"","#f4cd7a")
                    for px,py in spatial.attack_cells(pending["origin"],pending.get("facing",facing),pending.get("reach",1),pending.get("wide",False)):
                        cv.create_rectangle(ox+px*size,oy+py*size,ox+(px+1)*size,oy+(py+1)*size,outline="#f6d584",width=2)
                    txt(x+.5,y+1.3,("連段 "+str(pending["chain"])) if pending.get("chain") else "重擊",GOLD,.4)
                if cs["dodge"].get(cid,0)>cs["tick"]:
                    cv.create_oval(ox+(x-.15)*size,oy+(y-.15)*size,ox+(x+1.15)*size,oy+(y+1.15)*size,outline="#b9eaff",width=3)
                if cs["stagger"].get(cid,0)>cs["tick"]:rect(x-.1,y-.1,x+1.1,y+1.1,"","#fc765d")
                if cs["guard"].get(cid,0)>cs["tick"]:rect(x-.1,y-.1,x+1.1,y+1.1,"","#78d9ed")
                if cid in cs["flash"]:txt(x+.5,y-.9,cs["flash"][cid]["text"],"#ffd5bb",.55)
            rest_state=self.world.current_activity(cid)
            activity={"sleep":"睡眠中","relax":"休息中","labor":"服勞役中"}.get(rest_state,"")
            if not activity and cid!=self.actor:
                plan=self.npc_plans.get(cid)
                activity=("前往"+PLACES.get(plan["action"].get("destination"),"目標") if plan and plan["action"]["action"]=="move" else "移動中") if plan else self.npc_activity.get(cid,"") if self.actor_ready.get(cid,0)>self.world.minute else ""
            if activity: txt(x+.5,y+1.16,activity,MUTED,.29)
        now=time.monotonic()
        self.effects=[e for e in self.effects if e[0]>now]
        for expiry,cid,caption,color in self.effects:
            if cid in s["people"]:
                x,y=s["people"][cid]
                txt(x+.5,y-.75-(2-(expiry-now))*.22,caption,color,.52)
        opts=self.choices()
        rest=self.world.current_activity(self.actor)
        self.hint.config(text="J 普攻　K 重擊　L 防禦　空白 翻滾　Tab 鎖定" if spatial.active(self.world) and self.hero.location==WILD else "R · 結束睡眠或休息" if rest!="awake" else "E  ·  "+opts[0]["label"] if opts else "靠近物件、門口或村民，即可互動")
        if opts:
            x,y=opts[0]["tile"]
            rect(x-.05,y-.05,x+1.05,y+1.05,"",GOLD)
            item=cv.create_text(ox+(x+.5)*size,oy+max(.4,y-.55)*size,text="E  "+opts[0]["label"],fill=GOLD,font=(FONT,max(10,int(size*.4)),"bold"))
            bb=cv.bbox(item)
            if bb:
                backdrop=cv.create_rectangle(bb[0]-7,bb[1]-4,bb[2]+7,bb[3]+4,fill=BG,outline=GOLD)
                cv.tag_lower(backdrop,item)

        cv.addtag_withtag("dynamic","!terrain_cache")
        self.render_samples.append((time.perf_counter()-started)*1000)
        self.render_samples=self.render_samples[-120:]
        if len(self.render_samples)==120 and time.monotonic()-self.last_render_report>=15:
            samples=sorted(self.render_samples)
            self.diagnostics.log("render_profile",median_ms=round(samples[60],2),p95_ms=round(samples[113],2),sample_count=len(samples))
            self.last_render_report=time.monotonic()

    def click(self,event):
        if self.overlay is not None and self.overlay.winfo_exists(): return
        self.canvas.focus_set()
        if not hasattr(self,"transform"): return
        ox,oy,size=self.transform
        pos=(int((event.x-ox)//size),int((event.y-oy)//size))
        scene=self.scene()
        if pos==scene["field_gate"] and reachable(scene,self.position,{"action":"farm"},self.world):
            self.farm_panel(); return
        for oid,tile in scene["objects"].items():
            if tile==pos:
                self.selected=oid
                if self.world.objects[oid]["kind"]=="farm_plot" and adjacent(self.position,tile):
                    self.open_crop(oid)
                else: self.draw()
                return

    def toggle_combat_lock(self):
        if self.session and self.hero.location==WILD and spatial.active(self.world):
            self.scene();spatial.toggle_lock(self.world,self.actor)
            self.refresh();self.canvas.focus_set()
        return "break"

    def clear_combat_keys(self,event=None):
        for job in self.combat_releases.values():
            self.root.after_cancel(job)
        self.combat_releases.clear();self.combat_keys.clear()

    def key_release(self,event):
        k=event.keysym.lower()
        if k in ("j","k","l","space","tab") and k in self.combat_keys:
            if k in self.combat_releases:self.root.after_cancel(self.combat_releases[k])
            def release():
                self.combat_keys.discard(k);self.combat_releases.pop(k,None)
            self.combat_releases[k]=self.root.after_idle(release)

    def combat_mouse(self,event,verb):
        if not self.session or self.overlay is not None or self.hero.location!=WILD or not spatial.active(self.world) or not hasattr(self,"transform"):return
        self.scene()
        ox,oy,size=self.transform
        target=(int((event.x-ox)//size),int((event.y-oy)//size))
        direction=spatial.direction_to(self.position,target)
        self.combat_input(verb,direction)
        return "break"

    def combat_input(self,verb,direction=None):
        if spatial.active(self.world) and self.hero.location==WILD:
            self.scene()
            if self.world.current_activity(self.actor)!="awake":self.rest_or_wake()
            # Freeze the intended direction for each key press, unless using target lock.
            cs=spatial.state(self.world)
            face=direction if direction is not None else self.combat_facing if verb=="hunt_evade" else None if cs["locks"].get(self.actor) else cs["facing"].get(self.actor)
            ok=spatial.submit(self.world,self.actor,verb,face)
            if ok:self.refresh(combat_frame=True)
            elif len(spatial.queued(self.world,self.actor))>=spatial.QUEUE_MAX:self.notice("指令佇列已滿，等待目前動作完成。")
            if self.overlay is None:self.canvas.focus_set()
            return ok
        return self.act({"action":verb})

    def move_player(self,direction,sprint=False):
        if self.hero.location==WILD and spatial.active(self.world):
            self.scene()
            self.combat_facing={"up":(0,-1),"down":(0,1),"left":(-1,0),"right":(1,0)}[direction]
            spatial.move(self.world,self.actor,*self.combat_facing,sprint=sprint)
            self.position=tuple(spatial.state(self.world)["positions"][self.actor])
            self.draw();return
        old=self.position
        target,yielding=player_step(self.world,self.scene(),self.actor,old,direction)
        for cid in yielding:
            self.npc_positions[cid]=(self.hero.location,old)
            self.npc_plans.pop(cid,None)
        self.position=target
        self.selected=None
        self.draw()

    def reserved_actor(self):
        if self.conversation and self.conversation["window"].winfo_exists():
            return self.conversation["target"]
        if self.overlay is not None and self.overlay.winfo_exists():
            return self.interaction_target
        return None

    def key(self,event):
        k=event.keysym.lower()
        if self.overlay is not None and self.overlay.winfo_exists(): return
        # Tk key events preserve rapid press order; physical polling handles held movement only.
        if k in ("j","k","l","space","tab") and spatial.active(self.world) and self.hero.location==WILD:
            job=self.combat_releases.pop(k,None)
            if job is not None:self.root.after_cancel(job)
            if k in self.combat_keys:return "break"
            self.combat_keys.add(k)
            if k=="tab":return self.toggle_combat_lock()
            self.combat_input({"j":"hunt_strike","k":"hunt_heavy","l":"guard","space":"hunt_evade"}[k])
            return "break"
        if self.physical.available and k in self.physical.CODES: return "break"
        dirs={"w":"up","s":"down","a":"left","d":"right","up":"up","down":"down","left":"left","right":"right"}
        if k in dirs and self.hero.hp>0:
            if self.world.current_activity(self.actor)!="awake": self.rest_or_wake()
            self.move_player(dirs[k],sprint=bool(event.state&1))
        elif k=="tab":return self.toggle_combat_lock()
        elif k in ("j","k","l","space") and spatial.active(self.world) and self.hero.location==WILD:
            self.combat_input({"j":"hunt_strike","k":"hunt_heavy","l":"guard","space":"hunt_evade"}[k])
        elif k=="e": self.interact()
        elif k=="f": self.act({"action":"eat"})
        elif k=="r": self.rest_or_wake()
        elif k=="t": self.harvest_selected()
        elif k=="b": self.show_bag()
        elif k=="escape": return self.escape()
        else: return
        return "break"

    def rest_or_wake(self):
        self.act({"action":"wake" if self.world.current_activity(self.actor)!="awake" else "rest"})
        if self.overlay is None and self.canvas.winfo_exists(): self.canvas.focus_set()

    def act(self,action,*,farm_panel=False):
        farm_access=farm_panel and action["action"] in ("farm","harvest","sow") and reachable(self.scene(),self.position,{"action":"farm"},self.world)
        if not farm_access and not reachable(self.scene(),self.position,action,self.world):
            self.notice("請先靠近目標。"); return None
        previous=self.hero.location
        if self.hero.hp<=0: self.notice("人物已無法行動。"); return None
        # Short anti-repeat guard; full player work scheduling is still pending.
        if action["action"] in ("rest","use") and time.monotonic()-self.last_human_action<2:
            self.notice("正在休息，請稍候再操作。"); return None
        event=self.session.act(self.actor,action,"human")
        if event["ok"]: self.last_human_action=time.monotonic()
        self.diagnostics.log("action",event=event)
        self.record_event(event)
        if self.hero.location!=previous: self.position=spawn_for(self.world,self.actor,previous)
        self.journal.append(player_feedback(event))
        self.notice(player_feedback(event))
        self.refresh()
        if self.overlay is None: self.canvas.focus_set()
        return event

    def interact(self):
        opts=self.choices()
        if not opts: self.notice("附近沒有可互動的目標。"); return
        x=opts[0]
        if x["kind"]=="door": self.act({"action":"move","destination":x["id"]})
        elif x["kind"]=="person": self.person_panel(x["id"]) if self.world.settlement is not None else self.open_dialogue(x["id"])
        elif x["kind"]=="field": self.farm_panel()
        else:
            obj=self.world.objects[x["id"]]
            if obj["kind"]=="farm_plot":
                self.open_crop(obj["id"])
            elif obj["kind"] in ("market","tax_office"):
                self.office_panel(obj["id"])
            elif obj["kind"] in ("lost_parcel","notice_board"):
                self.parcel_panel(obj["id"])
            else: self.act({"action":x["verb"],"object_id":x["id"]})

    def harvest_selected(self):
        opts=self.choices()
        oid=next((o["id"] for o in opts if o["kind"]=="object" and self.world.objects[o["id"]]["kind"]=="farm_plot"),None)
        if oid is None: self.notice("請靠近農田，按 E 查看，再按 T 採收。"); return
        self.open_crop(oid)

    def open_crop(self,oid):
        if self.world.settlement is not None:
            return self.farm_panel(initial=tuple(self.world.objects[oid]["tile"]))
        # Viewing is free and never harvests. T works only in the crop panel.
        if self.crop_window and self.crop_window.winfo_exists(): self.crop_window.destroy()
        self.selected=oid
        win=self.popup("作物資訊")
        self.crop_window=win
        def close():
            self.close_panel()
        self.label(win,"作物資訊",20,GOLD).pack(pady=18)
        detail=self.label(win,"",14,justify="left"); detail.pack(pady=15)
        feedback=self.label(win,"",11,GOLD,wraplength=420); feedback.pack(pady=10)
        def update():
            if not win.winfo_exists(): return
            data=crop_details(self.world,oid)
            detail.config(text=f"名稱：{data['name']}\n預計產量：{data['quantity']} 份\n狀態：{data['status']}\n剩餘：{data['remaining']} 遊戲分鐘")
            button.config(state="normal" if data["ready"] and self.hero.stamina>=8 else "disabled")
            self.root.after(1000,update)
        def harvest(event=None):
            if button.cget("state")=="disabled": return "break"
            e=self.act({"action":"harvest","units":1,"object_id":oid})
            feedback.config(text=player_feedback(e) if e else "請先靠近農田。")
            data=crop_details(self.world,oid)
            if not data["ready"]: button.config(state="disabled")
            return "break"
        button=self.button(win,"T  採收",harvest,True); button.pack(pady=12)
        self.button(win,"返回",close).pack(pady=4)
        self.button(win,"查看整片農場",self.farm_panel).pack(pady=4)
        win.bind("<KeyPress-t>",harvest)

        win.focus_set()
        update()

    def close_panel(self,restore=True):
        panel=self.overlay
        if self.conversation and self.conversation["window"] is panel and panel.winfo_exists():
            draft=self.conversation["entry"].get()
            if draft.strip(): self.dialogue_drafts[self.conversation["target"]]=draft
            else: self.dialogue_drafts.pop(self.conversation["target"],None)
            self.conversation=None
        self.interaction_target=None
        self.overlay=None
        if panel is not None and panel.winfo_exists(): panel.destroy()
        if restore and self.session and hasattr(self,"canvas") and self.canvas.winfo_exists():
            self.canvas.focus_set()
        self.physical.reset()

    def escape(self,event=None):
        if self.overlay is not None and self.overlay.winfo_exists(): self.close_panel()
        elif self.session: self.settings()
        return "break"

    def popup(self,title):
        self.close_panel(restore=False)
        win=tk.Frame(self.screen,bg=PANEL,highlightbackground=GOLD,highlightthickness=1,padx=18,pady=10)
        win.place(relx=.5,rely=.5,anchor="center",relwidth=.66,relheight=.72)
        self.overlay=win
        win.lift()
        self.physical.reset()
        win.focus_set()
        return win

    def poll_keys(self,now):
        if not self.physical.available: return
        if not self.session or self.overlay is not None and self.overlay.winfo_exists():
            self.physical.reset(); return
        if not self.physical.foreground(self.root) or self.root.focus_get()!=self.canvas:
            self.physical.reset(); return
        held,pressed=self.physical.read()
        dirs={"w":"up","s":"down","a":"left","d":"right","up":"up","down":"down","left":"left","right":"right"}
        if now-self.last_physical_move>=.14 and self.hero.hp>0:
            direction=next((dirs[k] for k in dirs if k in held),None)
            if direction:
                if self.world.current_activity(self.actor)!="awake": self.rest_or_wake()
                self.move_player(direction,sprint="shift" in held); self.last_physical_move=now
        for k,fn in (("e",self.interact),("f",lambda:self.act({"action":"eat"})),("r",self.rest_or_wake),("t",self.harvest_selected),("b",self.show_bag)):
            if k in pressed:
                fn(); break

    def farm_panel(self,initial=None):
        if not reachable(self.scene(),self.position,{"action":"farm"},self.world):
            self.notice("請先走到農田旁。"); return
        win=self.popup("村落農場")
        allocated=self.world.observe(self.actor).get("food_production",{}).get("capacity",0)
        self.label(win,"我的配給農地｜"+str(allocated)+" 塊" if self.world.settlement is not None else "村落農場",19,GOLD).pack(pady=4)
        self.label(win,"金色：成熟　綠色：生長中　棕色：空地／待播種　灰色：他人土地",10,MUTED).pack(pady=3)
        feedback=self.label(win,"請選擇地塊",11,GOLD,wraplength=520); feedback.pack(side="bottom",pady=5)
        self.button(win,"返回",self.close_panel).pack(side="bottom",pady=4)
        actionbar=tk.Frame(win,bg=PANEL); actionbar.pack(side="bottom",pady=5)
        detail=self.label(win,"",11,INK,wraplength=520); detail.pack(side="bottom",pady=4)
        grid=tk.Frame(win,bg=PANEL); grid.pack(fill="both",expand=True,padx=20,pady=5)
        selected=[initial]
        def plots():
            return {tuple(o["tile"]):o for o in self.world.objects.values() if o["kind"]=="farm_plot"}
        def refresh_detail():
            p=selected[0]; obj=plots().get(p)
            if p is None:
                detail.config(text="點選地塊查看資訊"); execute.config(state="disabled"); return
            owner=st.owner_at(self.world,p) if self.world.settlement is not None else self.actor
            own=owner==self.actor
            if not own:
                detail.config(text=f"{self.world.characters[owner].name} 的配給地｜你沒有耕作權")
                execute.config(text="他人所有",state="disabled"); return
            if obj and self.world.settlement is not None and obj.get("crop") is None:
                acc=st.account(self.world,self.actor)
                detail.config(text=f"已開墾・待播種｜種子 {acc['seed']} 粒｜消耗 1 粒、3 體力")
                execute.config(text="播種",state="normal" if acc["seed"]>0 and self.hero.stamina>=3 else "disabled"); return
            if obj:
                d=crop_details(self.world,obj["id"])
                days,hours=divmod((d["remaining"]+59)//60,24)
                detail.config(text=f"{d['name']}｜{d['status']}｜產量 {d['quantity']} 份｜剩餘 {days}日 {hours}小時")
                execute.config(text="T  採收",state="normal" if d["ready"] and self.hero.stamina>=8 else "disabled")
            else:
                detail.config(text="尚未整理的配給地｜整理後需播種（不增加配給面積）" if self.world.settlement is not None else "未開墾土地｜開墾後開始種植｜體力消耗 8")
                execute.config(text="整理配給地" if self.world.settlement is not None else "開墾並種植",state="normal" if self.hero.stamina>=8 else "disabled")
        def choose(p):
            selected[0]=p
            refresh_detail()
            for tile,btn in tiles.items(): btn.config(relief="solid" if tile==p else "flat",bd=2 if tile==p else 0)
            win.focus_set()
        def perform(event=None):
            if selected[0] is None or execute.cget("state")=="disabled": return "break"
            obj=plots().get(selected[0])
            action={"action":"harvest","units":1,"object_id":obj["id"]} if obj else {"action":"farm","units":1,"tile":list(selected[0])}
            if obj and self.world.settlement is not None and obj.get("crop") is None: action={"action":"sow","object_id":obj["id"]}
            e=self.act(action,farm_panel=True)
            feedback.config(text=player_feedback(e) if e else "請靠近農田。")
            render()
            return "break"
        execute=self.button(actionbar,"選擇地塊",perform,True); execute.pack()
        tiles={}
        def render():
            for child in grid.winfo_children(): child.destroy()
            tiles.clear()
            current=plots()
            for i in range(6):
                grid.rowconfigure(i,weight=1); grid.columnconfigure(i,weight=1)
                for j in range(6):
                    p=(7+j,6+i); obj=current.get(p)
                    if obj and self.world.settlement is not None and obj.get("crop") is None:
                        ready=False; name="待播種"; col="#9b7755"
                    elif obj:
                        ready=self.world.minute>=obj["ready_minute"]
                        name="成熟" if ready else "生長中"
                        col="#cbb16b" if ready else "#618862"
                    else: ready=False; name="空地"; col="#72543b"
                    if self.world.settlement is not None:
                        owner=st.owner_at(self.world,p)
                        if owner!=self.actor: name=self.world.characters[owner].name+"\n"+name; col="#4c5153"
                        else: name=("配給 " if manor.state(self.world) else "我的 ")+name
                    btn=tk.Button(grid,text=name,bg=col,fg=BG if obj and ready else INK,relief="solid" if p==selected[0] else "flat",bd=2 if p==selected[0] else 0,
                              font=(FONT,10),command=lambda p=p:choose(p))
                    btn.grid(row=i,column=j,sticky="nsew",padx=2,pady=2)
                    tiles[p]=btn
            refresh_detail()
        def update():
            if win.winfo_exists():
                current=tuple((o["id"],o.get("crop"),o["ready_minute"]<=self.world.minute) for o in plots().values())
                if current!=last[0]: last[0]=current; render()
                else: refresh_detail()
                self.root.after(1000,update)
        last=[None]
        render(); update()
        win.bind("<KeyPress-t>",perform)

    def person_panel(self,target):
        if not reachable(self.scene(),self.position,{"action":"talk","target":target},self.world):
            self.notice("對方不在附近。"); return
        win=self.popup("人物互動")
        self.interaction_target=target
        self.npc_plans.pop(target,None)
        other=self.world.characters[target]
        self.label(win,other.name,21,GOLD).pack(pady=12)
        self.label(win,(("重傷" if other.hp<30 else "受傷" if other.hp<75 else "外觀尚可") if night.state(self.world) else f"生命 {other.hp:.0f}/100")+"  ·  "+{"awake":"清醒","sleep":"睡眠中","relax":"休息中","labor":"服勞役中"}[self.world.current_activity(target)],13).pack(pady=5)
        self.button(win,"交談",lambda:self.open_dialogue(target),True).pack(pady=5)
        n=night.view(self.world,self.actor)
        if n and target in n["teachers"]:
            self.button(win,"請教異變知識",lambda:self.learn_night(target)).pack(pady=5)
        p=opp.state(self.world)
        if p and target==p["owner"] and p["carrier"]==self.actor:
            self.button(win,"歸還糧袋（+5 錢幣）",lambda:self.return_parcel(target),True).pack(pady=5)
        m=manor.state(self.world)
        if m and target==m["steward"]: self.button(win,"領地勞役與身分",self.estate_panel).pack(pady=5)
        if self.world.current_activity(target)!="awake":
            def wake():
                self.act({"action":"wake_other","target":target})
                self.person_panel(target)
            self.button(win,"打斷休息／叫醒",wake).pack(pady=5)
        if self.hero.inventory:
            self.button(win,"贈送物品",lambda:self.gift_panel(target)).pack(pady=5)
        if night.state(self.world):
            # Separate deliberate hostile intent from ordinary conversation.
            self.button(win,"敵對行動…",lambda:self.hostile_panel(target)).pack(pady=4)
        else:
            self.button(win,"戰鬥",lambda:self.combat_panel(target)).pack(pady=5)
        self.button(win,"返回",self.close_panel).pack(pady=5)

    def hostile_panel(self,target):
        win=self.popup("敵對行動")
        self.interaction_target=target
        self.label(win,"你打算對 "+self.world.characters[target].name+" 動武？",17,GOLD).pack(pady=12)
        self.label(win,"這不是切磋或安全的對戰。動武會造成傷害與關係後果。現階段仍是暫用的近身判定。",11,MUTED,wraplength=490).pack(pady=8)
        self.button(win,"確認動武",lambda:self.combat_panel(target)).pack(pady=5)
        if storage.state(self.world):
            self.button(win,"強行搶奪隨身物品",lambda:self.act({"action":"snatch_item","target":target})).pack(pady=5)
        self.button(win,"取消",lambda:self.person_panel(target),True).pack(pady=5)

    def learn_night(self,target):
        e=self.act({"action":"learn_night","target":target})
        if e and e["ok"]: self.close_panel()

    def storage_panel(self):
        win=self.popup("物品與倉儲")
        data=storage.view(self.world,self.actor)
        if not data: return
        self.label(win,f"背包負荷 {data['load']:.1f} / {data['capacity']:.1f}",16,GOLD).pack(pady=6)
        self.label(win,"｜".join(f"{PLACES[p['location']]} {p['used']:.1f}/{p.get('capacity',data['room_capacity'])}"+("（此處）" if p["local"] else "") for p in data["locations"]),11).pack(pady=4)
        rows=[]
        lb=tk.Listbox(win,height=8,bg=BG,fg=INK,font=(FONT,13)); lb.pack(fill="both",expand=True,padx=12,pady=6)
        for o in self.world.observe(self.actor)["carried_objects"]:
            rows.append(("carried",o["id"])); lb.insert("end","背包｜"+ITEM_NAMES.get(o["kind"],o["kind"])+"  "+o["id"]+("｜上方有個記號：「"+o["mark"]+"」" if o.get("mark") else "｜無標記"))
        for o in data["local_stored"]:
            rows.append(("stored",o["id"])); lb.insert("end","此處倉儲｜"+ITEM_NAMES.get(o["kind"],o["kind"])+"  "+o["id"]+("｜上方有個記號：「"+o["mark"]+"」" if o.get("mark") else "｜無標記"))
        self.label(win,f"運送中：{len(data['in_transit'])} 件；寄送費1錢幣／件，途中可能遺失。",11,wraplength=490).pack(pady=4)
        mark_entry=tk.Entry(win,font=(FONT,13)); mark_entry.pack(fill="x",padx=12)
        mark_entry.insert(0,"△")
        def perform(v,dest=None):
            sel=lb.curselection()
            if not sel: return
            action={"action":v,"object_id":rows[sel[0]][1]}
            if dest: action["destination"]=dest
            if v=="mark_item": action["text"]=mark_entry.get()
            e=self.act(action)
            if e and e["ok"]: self.storage_panel()
        self.button(win,"刻下文字／記號",lambda:perform("mark_item")).pack(pady=3)
        self.button(win,"存放選取物品",lambda:perform("store_item")).pack(pady=3)
        self.button(win,"拿取此處物品（包括有刻印物）",lambda:perform("withdraw_item")).pack(pady=3)
        for p in data["locations"]:
            if not p["local"] and any(x["local"] for x in data["locations"]):
                self.button(win,"寄送至 "+PLACES[p["location"]],lambda dest=p["location"]:perform("ship_item",dest)).pack(pady=3)
        self.button(win,"返回",self.close_panel).pack(pady=4)

    def night_panel(self):
        win=self.popup("異變世界・生存技術")
        n=night.view(self.world,self.actor); h=hunt.view(self.world,self.actor)
        if not n: return
        self.label(win,"生存與感知",20,GOLD).pack(pady=8)
        self.label(win,"已知："+("、".join({"night_signs":"異變徵兆","safe_routes":"安全路線"}.get(k,k) for k in n["knowledge"]) or "尚無知識"),13,INK).pack(pady=8)
        self.label(win,f"生存熟練度 {self.hero.skills.get('night_survival',0):.2f}｜逃生 {self.hero.skills.get('escape',0):.2f}",12).pack(pady=5)
        def perform(v):
            e=self.act({"action":v})
            if e and e["ok"]: self.close_panel()
        if n["knowledge"]: self.button(win,"研究生存知識（30分鐘）",lambda:perform("study_night")).pack(pady=5)
        if h and (h["danger"] or h["pursued"]):
            self.label(win,"附近有魔獸活動，強度不明。" if h["danger"] else "追捕尚未結束，尋找掩護。",13,GOLD).pack(pady=6)
            self.button(win,"閃避／尋找掩護",lambda:perform("hunt_evade"),True).pack(pady=5)
            self.button(win,"防禦",lambda:perform("guard")).pack(pady=5)
            if h.get("incoming"): self.label(win,"察覺魔獸正在準備攻擊你！",13,RED).pack(pady=3)
            if h["danger"]:
                self.button(win,"普通攻擊（體力8）",lambda:perform("hunt_strike")).pack(pady=4)
                self.button(win,"重擊（體力14・容易被打斷）",lambda:perform("hunt_heavy")).pack(pady=4)
        self.button(win,"返回",self.close_panel).pack(pady=8)

    def return_parcel(self,target):
        e=self.act({"action":"parcel_return","target":target})
        if e and e["ok"]: self.close_panel()

    def parcel_panel(self,oid=None):
        p=opp.state(self.world)
        if not p: return
        win=self.popup("失物與選擇")
        owner=self.world.characters[p["owner"]].name
        self.label(win,"遺失的糧袋",20,GOLD).pack(pady=8)
        if oid==p["board_id"]:
            desc=(f"{owner}：我在荒野小路附近遺失糧袋。若有人找回並歸還，願付 {p['reward']} 枚錢幣。" if p["status"] in ("lost","carried") else "這則尋物告示已結束。")
        elif oid is not None:
            desc=f"袋口繫著布條，上面有 {owner} 的名字。裡面裝著糧食。你可以帶走、歸還或留下。"
        else:
            desc=f"你帶著 {owner} 的糧袋（{p['food']} 份糧食）。歸還可領 {p['reward']} 錢幣並增加對方信任；也能打開據為己有，但不會得到報酬。"
        self.label(win,desc,13,INK,wraplength=500,justify="left").pack(padx=14,pady=12)
        feedback=self.label(win,"",11,GOLD,wraplength=500); feedback.pack(side="bottom",pady=8)
        def perform(action):
            e=self.act(action)
            if e and e["ok"]: self.close_panel()
            else: feedback.config(text=player_feedback(e) if e else "請靠近目標。")
        if oid is not None and oid==p["object_id"] and p["status"]=="lost":
            self.button(win,"帶走糧袋",lambda:perform({"action":"parcel_recover","object_id":oid}),True).pack(pady=5)
        if p["carrier"]==self.actor:
            self.button(win,"打開糧袋，留下糧食",lambda:perform({"action":"parcel_keep"})).pack(pady=5)
            self.button(win,"放下糧袋",lambda:perform({"action":"parcel_drop"})).pack(pady=5)
        self.button(win,"返回",self.close_panel).pack(pady=6)

    def gift_panel(self,target):
        win=self.popup("贈送物品")
        self.label(win,"贈送給 "+self.world.characters[target].name,19,GOLD).pack(pady=10)
        self.label(win,"贈送會實際移轉物品，對方未必感激。",11,MUTED).pack(pady=5)
        feedback=self.label(win,"",11,GOLD,wraplength=500); feedback.pack(side="bottom",pady=5)
        self.button(win,"返回",lambda:self.person_panel(target)).pack(side="bottom",pady=5)
        buttons={}
        def update():
            for item,btn in buttons.items():
                n=self.hero.inventory.get(item,0)
                btn.config(text=f"{ITEM_NAMES[item]} ×{n}  ｜  贈送 1",state="normal" if n else "disabled")
        def give(item):
            e=self.act({"action":"give","target":target,"item":item})
            feedback.config(text=player_feedback(e) if e else "對方已離開。")
            update()
        for item in ITEM_NAMES:
            btn=self.button(win,"",lambda i=item:give(i)); btn.pack(pady=5,fill="x",padx=80); buttons[item]=btn
        update()

    def estate_status(self,m):
        if m["status"]=="working": return f"勞役中，尚需 {max(0,m['work_until']-self.world.minute)} 分鐘"
        label={"pending":"待服勞役","served":"今日勞役完成","refused":"已拒絕勞役"}[m["status"]]
        if m["punished"]: label+="・已受罰"
        return label+"｜截止 18:00"

    def estate_panel(self):
        m=manor.state(self.world)
        if not m: return
        win=self.popup("領地生活")
        self.label(win,"西國領地 · 農奴",20,GOLD).pack(pady=8)
        info=self.label(win,"",11,INK,wraplength=530,justify="left"); info.pack(pady=6)
        self.label(win,"管事在此處負責勞役安排。農地屬領主，你只有配給耕作權；收成地租自動扣除，公糧稅另到糧稅徵收所繳納。每日勞役兩小時，完成後最多領兩份口糧。",11,MUTED,wraplength=510,justify="left").pack(pady=6)
        feedback=self.label(win,"",11,GOLD,wraplength=510); feedback.pack(side="bottom",pady=5)
        self.button(win,"返回",self.close_panel).pack(side="bottom",pady=5)
        def do(verb):
            e=self.act({"action":verb,"target":m["steward"]})
            feedback.config(text=player_feedback(e) if e else "請先靠近管事。")
            update(False)
        serve=self.button(win,"服從：開始勞役（120 分鐘）",lambda:do("manor_serve"),True); serve.pack(pady=4)
        refuse=self.button(win,"拒絕勞役",lambda:do("manor_refuse")); refuse.pack(pady=4)
        self.button(win,"與管事交談",lambda:self.open_dialogue(m["steward"])).pack(pady=4)
        def update(schedule=True):
            if not win.winfo_exists(): return
            info.config(text=self.estate_status(m)+f"\n已完成 {m['served_days']} 日｜缺勤 {m['missed_days']} 日｜累計地租 {m['rent_collected']} 份")
            near=reachable(self.scene(),self.position,{"action":"manor_serve","target":m["steward"]},self.world)
            serve.config(state="normal" if near and m["status"] in ("pending","refused") and self.world.minute+manor.WORK<=manor.deadline(m) and self.hero.stamina>=manor.COST and self.hero.hp>0 else "disabled")
            refuse.config(state="normal" if near and m["status"] in ("pending","working") and self.hero.hp>0 else "disabled")
            if schedule: self.root.after(500,update)
        update()

    def run_estate(self):
        if self.session is None or not manor.state(self.world): return
        m=manor.state(self.world)
        # Report only real completed world events, not model-invented story beats.
        for e in m["history"][self.manor_cursor:]:
            self.journal.append(e["text"])
            self.notice(e["text"])
            self.diagnostics.log("manor_event",event=e)
        self.manor_cursor=len(m["history"])
        order=manor.next_order(self.world)
        if not order: return
        cid,action=order
        if cid==self.reserved_actor(): return
        if self.hero.hp<=0 or self.world.current_activity(cid)!="awake": return
        before=self.world.characters[cid].location
        if action["action"]=="move" and self.actor_ready.get(cid,0)>self.world.minute: return
        if before==self.hero.location:
            scene=self.scene()
            pos=scene["people"].get(cid)
            target=interaction_tile(scene,action)
            if pos is None or target is None: return
            if not reachable(scene,pos,action,self.world):
                nxt=next_step_toward(pos,target,walkable_blocks(self.world,scene,cid))
                if nxt!=pos: self.npc_positions[cid]=(before,nxt); self.draw()
                return
        elif action["action"]!="move": return
        self.npc_plans.pop(cid,None)
        e=self.session.act(cid,action,"system")
        if e["ok"] and action["action"]=="move":
            self.actor_ready[cid]=self.world.minute+max(2,e["minutes"])
            self.npc_positions[cid]=(self.world.characters[cid].location,spawn_for(self.world,cid,before))
        if e["ok"]:
            self.record_event(e)
            self.diagnostics.log("action",event=e)
            if relevant_event(e,self.actor):
                self.journal.append(player_feedback(e))
                self.notice(player_feedback(e))
            self.refresh()

    def combat_panel(self,target):
        win=self.popup("戰鬥")
        self.label(win,"戰鬥  ·  "+self.world.characters[target].name,20,GOLD).pack(pady=10)
        info=self.label(win,"",14,INK); info.pack(pady=10)
        feedback=self.label(win,"攻擊會造成真實傷害，居民可能反擊或逃跑。",11,MUTED,wraplength=520); feedback.pack(pady=8)
        self.combat_feedback=feedback
        def perform(verb):
            action={"action":verb,"target":target} if verb=="attack" else {"action":"guard"}
            e=self.act(action)
            feedback.config(text=player_feedback(e) if e else "對方不在攻擊範圍。")
            update(False)
        attack=self.button(win,"攻擊",lambda:perform("attack"),True); attack.pack(pady=5)
        guard=self.button(win,"防禦",lambda:perform("guard")); guard.pack(pady=5)
        self.button(win,"離開戰鬥",self.close_panel).pack(pady=5)
        def update(schedule=True):
            if not win.winfo_exists(): return
            other=self.world.characters[target]
            condition="倒下" if other.hp<=0 else "重傷" if other.hp<30 else "受傷" if other.hp<75 else "外觀尚可"
            info.config(text=f"你：生命 {self.hero.hp:.0f}  體力 {self.hero.stamina:.0f}\n{other.name}："+(condition if night.state(self.world) else f"生命 {other.hp:.0f}"))
            in_range=reachable(self.scene(),self.position,{"action":"attack","target":target},self.world)
            ready=self.world.minute>=self.world.settlement["attack_at"].get(self.actor,0)
            attack.config(state="normal" if self.hero.hp>0 and other.hp>0 and in_range and ready and self.hero.stamina>=8 else "disabled")
            guard.config(state="normal" if self.hero.hp>0 and self.hero.stamina>=2 else "disabled")
            if schedule: self.root.after(250,update)
        update()

    def office_panel(self,oid):
        obj=self.world.objects[oid]
        market=obj["kind"]=="market"
        win=self.popup(obj["label"])
        self.label(win,obj["label"],20,GOLD).pack(pady=10)
        info=self.label(win,"",12,INK,justify="left"); info.pack(pady=8)
        feedback=self.label(win,"",11,GOLD,wraplength=520); feedback.pack(side="bottom",pady=6)
        self.button(win,"返回",self.close_panel).pack(side="bottom",pady=4)
        def update():
            a=st.account(self.world,self.actor); s=self.world.settlement
            info.config(text=f"錢幣 {a['coins']}｜種子 {a['seed']}｜糧食 {self.hero.inventory.get('food',0)}\n待繳糧稅 {a['tax']} 份" + (f"\n商店庫存：種子 {s['market']['seed']}、糧食 {s['market']['food']}" if market else ""))
        def do(verb,item=None):
            action={"action":verb,"object_id":oid}
            if item: action["item"]=item
            e=self.act(action)
            feedback.config(text=player_feedback(e) if e else "請靠近商店或徵收所。")
            update()
        if market:
            for item,name in (("seed","種子"),("food","糧食")):
                row=tk.Frame(win,bg=PANEL); row.pack(pady=6)
                self.button(row,f"買 {name}  -{st.BUY[item]} 錢幣",lambda i=item:do("buy",i),True).pack(side="left",padx=4)
                self.button(row,f"賣 {name}  +{st.SELL[item]} 錢幣",lambda i=item:do("sell",i)).pack(side="left",padx=4)
        else:
            self.label(win,"每採收四份糧食，應納一份糧稅。"+("（領主地租另已扣除。）" if manor.state(self.world) else ""),11,MUTED).pack(pady=8)
            self.button(win,"繳納糧稅",lambda:do("pay_tax"),True).pack(pady=6)
        update()

    def show_bag(self):
        win=self.popup("背包")
        self.label(win,"隨身背包",20,GOLD).pack(pady=18)
        for key,name in ITEM_NAMES.items():
            self.label(win,f"{name}     × {self.hero.inventory.get(key,0)}",15).pack(pady=12)
        if self.world.settlement is not None:
            acc=st.account(self.world,self.actor)
            self.label(win,f"錢幣 {acc['coins']}｜種子 {acc['seed']}｜待繳糧稅 {acc['tax']}",13).pack(pady=8)
        p=opp.state(self.world)
        if p and p["carrier"]==self.actor:
            self.button(win,"查看持有的糧袋",self.parcel_panel,True).pack(pady=4)
        if storage.state(self.world): self.button(win,"背包容量／倉儲與寄送",self.storage_panel,True).pack(pady=4)
        if night.state(self.world): self.button(win,"異變知識與生存技術",self.night_panel,True).pack(pady=4)
        self.button(win,"吃一份食物",lambda:(self.act({"action":"eat"}),self.close_panel()),True).pack(pady=15)
        self.button(win,"返回",self.close_panel).pack(pady=4)

    def show_journal(self):
        win=self.popup("我的日誌")
        self.label(win,"我的日誌",19,GOLD).pack(pady=12)
        box=tk.Text(win,bg=BG,fg=INK,wrap="word",font=(FONT,13),relief="flat")
        box.pack(fill="both",expand=True,padx=15,pady=10)
        lines=list(self.journal[-100:])
        m=manor.state(self.world)
        if m: lines=["領地故事（跨存檔）"]+[f"{dl.time_label(e['minute'])}｜{e['text']}" for e in m["history"]]+["近期個人事件"]+lines
        box.insert("end","\n\n".join(lines) or "還沒有個人事件。")
        box.config(state="disabled")
        self.button(win,"匯出完整開發紀事",self.export_story).pack(pady=8)
        self.button(win,"返回",self.close_panel).pack(pady=4)

    def open_dialogue(self,target):
        if self.conversation and self.conversation["window"].winfo_exists():
            if self.conversation["target"]==target:
                self.conversation["entry"].focus_set(); return
            self.close_panel()
        if not reachable(self.scene(),self.position,{"action":"talk","target":target},self.world):
            self.notice("對方不在附近，無法開始交談。"); return
        win=self.popup(self.world.characters[target].name)
        self.interaction_target=target
        self.npc_plans.pop(target,None)
        self.label(win,self.world.characters[target].name,21,GOLD).pack(pady=15)
        box=tk.Text(win,bg=BG,fg=INK,wrap="word",font=(FONT,14),relief="flat",state="disabled")
        status=self.label(win,"想說什麼？",10,MUTED)
        entry=tk.Entry(win,bg=BG,fg=INK,insertbackground=GOLD,font=(FONT,14),relief="flat")
        entry.configure(takefocus=True)
        conversation={"window":win,"target":target,"box":box,"status":status,"entry":entry}
        self.conversation=conversation
        entry.insert(0,self.dialogue_drafts.get(target,""))
        def close():
            self.close_panel()
        def send(event=None):
            if self.reply_job is not None or conversation.get("waiting"):
                status.config(text="上一則訊息仍在等待回覆。"); return
            speech=entry.get().strip()[:240]
            if not speech:
                status.config(text="請先輸入想說的話。"); entry.focus_set(); return
            e=self.act({"action":"talk","target":target,"text":speech})
            if not e or not e["ok"]: status.config(text="對方目前無法交談。"); return
            entry.delete(0,"end")
            self.dialogue_drafts.pop(target,None)
            conversation["waiting"]=True
            status.config(text="已送出，等待 NPC 思考…" if not self.busy else "已送出，正在等待目前的 AI 請求結束…")
            self.reply_job=(self.generation,conversation,speech)
            self.npc_plans.pop(target,None)
            self.diagnostics.log("dialogue_queued",target=target,text=speech)
            entry.focus_set()
        row=tk.Frame(win,bg=PANEL); row.pack(side="bottom",pady=5)
        self.button(row,"送出訊息",send,True).pack(side="left",padx=6)
        self.button(row,"結束交談",close).pack(side="left",padx=6)
        if self.world.settlement is not None and not night.state(self.world): self.button(row,"戰鬥",lambda:self.combat_panel(target)).pack(side="left",padx=6)
        m=manor.state(self.world)
        if m and target==m["steward"]: self.button(row,"勞役",self.estate_panel).pack(side="left",padx=6)
        entry.pack(side="bottom",fill="x",padx=14,pady=8,ipady=8)
        status.pack(side="bottom",pady=4)
        box.configure(height=6)
        box.pack(fill="both",expand=True,padx=14,pady=5)
        self.render_chat(box,pair_history(self.chat_log,self.actor,target))
        entry.bind("<Button-1>",lambda event:entry.focus_set(),add="+")
        # Enter belongs to Chinese IME candidate confirmation; send via the explicit button.
        status.config(text="輸入中文或英文，完成選字後按送出訊息。")
        self.diagnostics.log("dialogue_open",target=target)
        # Only an actual submitted message interrupts a queued plan.
        entry.focus_set()
        self.root.after_idle(lambda: entry.focus_set() if entry.winfo_exists() else None)

    def settings(self):
        win=self.popup("設定")
        self.label(win,"遊戲設定",20,GOLD).pack(pady=20)
        tk.Checkbutton(win,text="NPC 自主運行",variable=self.enable_ai,bg=PANEL,fg=INK,selectcolor=BG,activebackground=PANEL,
                       activeforeground=INK,font=(FONT,14)).pack(pady=10)
        self.label(win,"遊戲時間速度",11,MUTED).pack(pady=4)
        speeds=tk.Frame(win,bg=PANEL); speeds.pack(pady=4)
        for n in (1,3,6):
            tk.Radiobutton(speeds,text=f"×{n}（一天 {24//n} 分鐘）",variable=self.clock_speed,value=n,bg=PANEL,fg=INK,selectcolor=BG,activebackground=PANEL,activeforeground=INK,font=(FONT,10)).pack(side="left",padx=4)
        self.label(win,"同時思考的 NPC 請求數（較低負載可選 1）",10,MUTED).pack(pady=4)
        workers=tk.Frame(win,bg=PANEL); workers.pack(pady=2)
        for n in (1,2):
            tk.Radiobutton(workers,text=str(n),variable=self.worker_limit,value=n,bg=PANEL,fg=INK,selectcolor=BG,activebackground=PANEL,activeforeground=INK).pack(side="left",padx=8)
        self.label(win,"本地 Ollama 模型（basic 為無模型基礎模式）",11,MUTED).pack(pady=6)
        tk.Entry(win,textvariable=self.model,bg=BG,fg=INK,insertbackground=GOLD,font=(FONT,14)).pack(padx=25,fill="x",ipady=5)
        def apply():
            self.running=bool(self.session and self.enable_ai.get())
            self.close_panel()
            self.refresh()
        self.button(win,"套用",apply,True).pack(pady=12)
        self.button(win,"返回",self.close_panel).pack(pady=4)

    def save_game(self):
        if not self.session: return
        win=self.popup("存檔")
        self.label(win,"儲存世界",20,GOLD).pack(pady=12)
        feedback=self.label(win,"選擇存檔欄位（會覆蓋該欄位）。",11,MUTED,wraplength=520)
        feedback.pack(pady=8)
        def save(slot):
            path=self.save_dir/f"slot_{slot}.save.json"
            tmp=path.with_suffix(".tmp")
            try:
                data=json.loads(self.world.dumps())
                data["player_client"]={"chat":self.chat_log,"quest":self.quest_done,"guide":self.guide_visible.get()}
                tmp.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
                tmp.replace(path)
                feedback.config(text=f"存檔 {slot} 已儲存。")
                self.notice(f"存檔 {slot} 已儲存。")
            except OSError as exc: feedback.config(text="存檔失敗："+str(exc))
        for i in range(1,4):
            self.button(win,f"存檔 {i}",lambda slot=i:save(slot),True).pack(fill="x",padx=80,pady=6)
        self.button(win,"返回",self.close_panel).pack(pady=8)

    def load_game(self):
        win=self.popup("讀檔")
        self.label(win,"繼續遊戲",20,GOLD).pack(pady=12)
        feedback=self.label(win,"選擇本機存檔。舊存檔可放入 saves 資料夾。",11,MUTED,wraplength=520)
        feedback.pack(pady=8)
        def load(path):
            try:
                raw=path.read_text(encoding="utf-8")
                self.open_world(MapWorld.loads(raw))
                meta=json.loads(raw).get("player_client",{})
                self.chat_log=[r for r in meta.get("chat",[]) if isinstance(r,dict) and set(("minute","speaker_id","target_id","speaker","text"))<=r.keys() and type(r["minute"]) is int and all(isinstance(r[k],str) for k in ("speaker_id","target_id","speaker","text"))]
                self.quest_done=[s[0] for s in STEPS if s[0] in meta.get("quest",[])]
                self.guide_visible.set(bool(meta.get("guide",True)))
                self.refresh()
            except (OSError,ValueError,KeyError,TypeError) as exc: feedback.config(text="讀檔失敗："+str(exc))
        files=sorted(self.save_dir.glob("*.save.json"))
        if not files: self.label(win,"尚無存檔",12).pack(pady=12)
        for path in files[:6]:
            self.button(win,path.name,lambda p=path:load(p)).pack(fill="x",padx=60,pady=5)
        self.button(win,"返回",self.close_panel).pack(pady=8)

    def export_story(self):
        path=self.diagnostics.folder/("chronicle_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".md")
        try:
            path.write_text(self.session.story(),encoding="utf-8")
            self.close_panel()
            self.notice("紀事已匯出："+str(path))
        except OSError as exc: self.notice("匯出失敗："+str(exc))

    def request(self):
        if len(self.inflight)>=self.worker_limit.get() or self.session is None: return
        session=self.session
        generation=self.generation
        job=self.reply_job
        if job:
            _,conversation,speech=job
            if conversation["target"] in self.inflight: return
            self.reply_job=None
            actor=conversation["target"]
            if self.world.current_activity(actor)=="sleep":
                self.finish_dialogue(conversation,None,"對方睡著了，請先叫醒。"); return
            if self.world.characters[actor].hp<=0 or self.world.characters[actor].location!=self.hero.location:
                self.finish_dialogue(conversation,None,"對方已無法交談。"); return
        elif self.running:
            reserved=self.reserved_actor()
            actor=None
            from thought_network import received_events
            priority=[cid for cid in self.world.characters if cid!=self.actor and (cid in self.reactions or (self.world.settlement is not None and received_events(self.world.minds[cid])["events"]))]
            for _ in self.world.characters:
                cid=priority.pop(0) if priority else session.next_actor(self.actor)
                if cid is not None and manor.steward_on_duty(self.world) and cid==manor.state(self.world)["steward"]: continue
                if cid is not None and spatial.active(self.world) and self.world.characters[cid].location==WILD:continue
                if cid is not None and cid!=reserved and cid not in self.inflight and cid not in self.npc_plans and self.actor_ready.get(cid,0)<=self.world.minute and self.world.current_activity(cid)=="awake":
                    actor=cid; break
            if actor is None: return
        else: return
        obs=self.world.observe(actor)
        history=list(session.history.get(actor,[]))
        snapshot=self.world.dumps()
        incoming_ids=[e["id"] for e in obs.get("incoming_interactions",{}).get("events",[])]
        model=self.model.get()
        speaker=self.hero.name
        recent=[{"speaker":r["speaker"],"text":r["text"]} for r in pair_history(self.chat_log,self.actor,actor)] if job else []
        self.reactions.discard(actor)
        self.inflight[actor]=generation
        self.busy=True
        if job and conversation["status"].winfo_exists(): conversation["status"].config(text="對方正在思考…")
        self.diagnostics.log("request_start",actor=actor,dialogue=bool(job),model=model,minute=self.world.minute,location=self.world.characters[actor].location,sleep_pressure=obs.get("daily",{}).get("sleep_pressure"),destinations=obs["destinations"])
        def worker():
            try:
                if model=="basic":
                    import basic_agent
                    result=basic_agent.reply(obs,speaker,speech) if job else basic_agent.decide(obs,history)
                else:
                    player=OllamaPlayer(model)
                    result=dialogue_reply(player,obs,speaker,speech,recent,detailed=True) if job else decide_grounded(player,obs,history)
                error=None
            except Exception as exc: result=None; error=type(exc).__name__+": "+str(exc)
            self.pending.put((generation,session,actor,snapshot,job,result,error,incoming_ids))
        threading.Thread(target=worker,daemon=True).start()

    def ack_interactions(self,actor,ids):
        if ids:
            self.world.acknowledge_interactions(actor,ids)
            self.diagnostics.log("interaction_handled",actor=actor,memory_ids=ids)

    def finish_dialogue(self,conversation,reply,error=None):
        conversation["waiting"]=False
        self.diagnostics.log("dialogue_result",target=conversation["target"],reply=reply,error=error)
        if conversation["status"].winfo_exists():
            conversation["status"].config(text=error or ("對方已回應" if reply else "對方選擇沉默。"))
        if reply is None and error is None:
            target=conversation["target"]
            self.record_chat({"minute":self.world.minute,"speaker_id":target,"target_id":self.actor,"speaker":self.world.characters[target].name,"text":"……。"})

    def advance_local(self,now):
        if self.session is None: return
        # One real second = one game minute, independent of model throughput.
        elapsed=int(now-self.last_clock)
        if elapsed>0:
            # Do not jump hours after sleep or window suspension.
            old=self.hero.location
            h=hunt.view(self.world,self.actor)
            speed=1 if spatial.active(self.world) and self.hero.location==WILD else self.clock_speed.get()
            self.world.advance_time(dl.elapsed_minutes(elapsed,speed))
            for ev in self.world.life_events[self.hunt_event_cursor:]:
                kind=ev.get("type")
                if ev.get("actor")==self.actor and kind=="beast_encounter":
                    msg=f"棘脊獵獸攻擊你：傷害 {ev['damage']}" if ev["damage"] else "你避開了棘脊獵獸的攻擊。"
                    self.journal.append(msg); self.notice(msg)
                elif ev.get("actor")==self.actor and kind=="beast_strike":
                    msg=f"你的攻擊命中棘脊獵獸：傷害 {ev['damage']}"
                    self.journal.append(msg); self.notice(msg)
                elif ev.get("actor")==self.actor and kind=="strike_interrupted":
                    self.journal.append("你的重擊被打斷。"); self.notice("重擊被打斷。")
                elif kind=="beast_defeated" and self.hero.location==WILD:
                    self.journal.append("棘脊獵獸倒下，荒野留下可拾取的素材。"); self.notice(self.journal[-1])
            self.hunt_event_cursor=len(self.world.life_events)
            after=hunt.view(self.world,self.actor)
            if h and after and not h.get("dawn_result") and after.get("dawn_result"):
                self.close_panel()
                msg="你撐過了黎明！返回村落，繼續你的人生。" if after["dawn_result"]=="survived" else "你未能撐過黎明。"
                self.journal.append(msg); self.notice(msg)
            if old!=self.hero.location:
                self.position=spawn_for(self.world,self.actor,old)
                self.close_panel()
                self.notice("狩獵開始，你被驅逐到荒野。黎明前無法返回。")
            self.last_clock+=elapsed
            self.refresh()
        if spatial.active(self.world):
            if self.hero.location==WILD:self.scene()
            else:spatial.ensure(self.world)
            if now-self.last_combat_tick>=spatial.TICK_SECONDS:
                # Bound catch-up: never punish a player with a burst of invisible attacks after a stall.
                elapsed_ticks=min(2,int((now-self.last_combat_tick+1e-8)/spatial.TICK_SECONDS))
                self.last_combat_tick=now if now-self.last_combat_tick>.3 else self.last_combat_tick+elapsed_ticks*spatial.TICK_SECONDS
                for _ in range(elapsed_ticks):spatial.tick(self.world,self.actor)
                if self.hero.location==WILD:
                    self.refresh(combat_frame=True)
        else:self.last_combat_tick=now
        if now-self.last_walk<.22: return
        self.last_walk=now
        self.run_estate()
        if not self.running: return
        reserved=self.reserved_actor()
        for cid,plan in list(self.npc_plans.items()):
            c=self.world.characters[cid]
            if c.hp<=0 or cid==reserved or (spatial.active(self.world) and c.location==WILD) or (manor.steward_on_duty(self.world) and cid==manor.state(self.world)["steward"]):
                self.npc_plans.pop(cid,None); continue
            action=plan["action"]
            if c.location==self.hero.location:
                s=self.scene()
                target=interaction_tile(s,action)
                if target is not None and not reachable(s,s["people"][cid],action,self.world):
                    start=s["people"][cid]
                    targets=[target]
                    if action["action"] in ("farm","harvest"):
                        targets.extend(p for oid,p in s["objects"].items() if self.world.objects[oid]["kind"]=="farm_plot")
                    blocked=walkable_blocks(self.world,s,cid)
                    nxt=next((p for t in sorted(targets,key=lambda t:abs(t[0]-start[0])+abs(t[1]-start[1])) if (p:=next_step_toward(start,t,blocked))!=start),start)
                    if nxt!=start:
                        self.npc_positions[cid]=(c.location,nxt)
                        self.draw()
                        continue
                    self.npc_plans.pop(cid,None)
                    self.diagnostics.log("npc_path_blocked",actor=cid,action=action)
                    self.actor_ready[cid]=self.world.minute+5
                    history=self.session.history.setdefault(cid,[])
                    history.append({"action":action,"ok":False,"message":"Path temporarily blocked; choose another activity."})
                    del history[:-6]
                    continue
            self.npc_plans.pop(cid,None)
            if not still_feasible(self.world,plan["snapshot"],cid,action,self.actor):
                self.diagnostics.log("plan_invalidated",actor=cid,action=action,location=c.location,minute=self.world.minute)
                continue
            before=c.location
            e=self.session.act(cid,action,"ai",plan["declaration"])
            if e["ok"]: self.ack_interactions(cid,plan.get("incoming_ids",[]))
            self.actor_ready[cid]=self.world.minute+max(2,e["minutes"])
            self.npc_activity[cid]={"sleep":"睡覺","rest":"休息","wait":"等待","farm":"耕作","harvest":"收成","talk":"交談","use":"休息","eat":"吃飯","gather":"採集"}.get(action["action"],"")
            if c.location!=before:
                self.npc_positions[cid]=(c.location,spawn_for(self.world,cid,before))
            self.diagnostics.log("action",event=e)
            self.record_event(e)
            if relevant_event(e,self.actor):
                self.journal.append(player_feedback(e)); self.notice(player_feedback(e))
            self.refresh()

    def tick(self):
        try:
            now=time.monotonic()
            self.poll_keys(now)
            self.advance_local(now)
            self.poll_model()
        except Exception as exc:
            self.running=False
            self.diagnostics.log("tick_error",error=traceback.format_exc())
            self.notice("居民行動發生錯誤，請匯出問題回報。")
        finally:
            self.root.after(50,self.tick)

    def poll_model(self):
        while self.inflight:
            try: generation,session,actor,snapshot,job,result,error,incoming_ids=self.pending.get_nowait()
            except queue.Empty: break
            else:
                self.inflight.pop(actor,None)
                self.busy=bool(self.inflight)
                self.diagnostics.log("request_result",actor=actor,dialogue=bool(job),error=error,result=result)
                if generation==self.generation and session is self.session:
                    if job:
                        conversation=job[1]
                        if error: self.finish_dialogue(conversation,None,"NPC 回應失敗，可再送出訊息或匯出問題回報。")
                        elif result and result.get("reply"):
                            reply=result["reply"]
                            e=self.session.act(actor,{"action":"talk","target":self.actor,"text":reply},"ai")
                            self.record_event(e)
                            self.finish_dialogue(conversation,reply if e["ok"] else None,None if e["ok"] else "對方已無法交談。")
                            self.diagnostics.log("action",event=e)
                            if e["ok"]:
                                self.ack_interactions(actor,incoming_ids)
                                self.journal.append(player_feedback(e))
                        else:
                            self.diagnostics.log("character_silence",actor=actor,reason=result.get("reason","") if result else "")
                            self.finish_dialogue(conversation,None)
                            self.ack_interactions(actor,incoming_ids)
                    elif error:
                        self.model_state="模型回應失敗，稍後重試"
                        # Routine model failures are diagnostics, not gameplay toast spam.
                        self.actor_ready[actor]=self.world.minute+30
                    elif self.running and actor not in self.reactions and not (manor.steward_on_duty(self.world) and actor==manor.state(self.world)["steward"]) and still_feasible(self.world,snapshot,actor,result["action"],self.actor):
                        self.model_state="自主生活中"
                        reserved=self.reserved_actor()
                        if actor!=reserved:
                            self.npc_plans[actor]={"action":result["action"],"declaration":result,"snapshot":snapshot,"incoming_ids":incoming_ids}
                    elif self.running:
                        self.diagnostics.log("decision_invalidated",actor=actor,result=result,minute=self.world.minute)
                    self.refresh()
                self.next_time=time.monotonic()+1.0
        if self.session is not None and (self.reply_job is not None or self.running) and (self.reply_job is not None or time.monotonic()>=self.next_time):
            for _ in range(self.worker_limit.get()-len(self.inflight)):
                self.request()


if __name__=="__main__":
    root=tk.Tk()
    GameClient(root)
    root.mainloop()
