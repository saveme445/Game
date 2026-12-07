"""Clickable pixel-style local RPG and autonomous observer. Tkinter, Python 3.10+."""
import json
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from game import HOME, WILD, ITEMS
from map_world import MapWorld, LINKS, LIVING, KITCHEN, BATH, BED
from agent import OllamaPlayer, decide_grounded
from observer import ObserverSession, starter_world, clock, event_sentence, SOURCES, PLACES, ITEM_NAMES

COLORS = ("#6da5ba", "#bf9864", "#b97883", "#9d8aba", "#90b87b", "#c3bb76")


class PixelGame:
    def __init__(self, root):
        self.root = root
        self.session = ObserverSession(starter_world(mapped=True,survival=True))
        self.running = False
        self.busy = False
        self.zero_turns = 0
        self.epoch = 0
        self.pending = queue.Queue()
        self.human = tk.StringVar(value="Observer")
        self.inspect = "a"
        self.view = tk.StringVar(value=HOME)
        self.destination = tk.StringVar()
        self.selected_object = None
        self.object_text = tk.StringVar(value="點選場景中的物件")
        self.model = tk.StringVar(value="qwen3:4b-instruct")
        self.speed = tk.StringVar(value="1")
        self.item = tk.StringVar(value="stone")
        self.target = tk.StringVar()
        self.labels = tk.BooleanVar(value=True)
        self.show_thought = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="已暫停｜按開始讓世界運行")
        self.time_text = tk.StringVar()
        root.title("Game — Living World | 像素世界")
        root.geometry("1180x820")
        root.minsize(900, 650)
        top = ttk.Frame(root,padding=8)
        top.pack(fill="x")
        for title, fn in (("開始",self.start),("暫停",self.pause),("單步",self.step),
                          ("存檔",self.save),("讀檔",self.load),("匯出故事",self.export_story)):
            ttk.Button(top,text=title,command=fn).pack(side="left",padx=2)
        ttk.Label(top,text="控制").pack(side="left",padx=(12,2))
        self.control_box=ttk.Combobox(top,textvariable=self.human,state="readonly",width=11)
        self.control_box.pack(side="left")
        self.control_box.bind("<<ComboboxSelected>>",self.change_mode)
        ttk.Label(top,textvariable=self.time_text).pack(side="right")
        config=ttk.Frame(root,padding=(8,0))
        config.pack(fill="x")
        ttk.Label(config,text="Ollama").pack(side="left")
        ttk.Entry(config,textvariable=self.model,width=22).pack(side="left",padx=4)
        ttk.Label(config,text="速度").pack(side="left")
        ttk.Combobox(config,textvariable=self.speed,values=("1","2","5","10"),state="readonly",width=4).pack(side="left",padx=4)
        ttk.Checkbutton(config,text="顯示測試控制來源",variable=self.labels).pack(side="left",padx=8)
        ttk.Checkbutton(config,text="顯示思緒",variable=self.show_thought).pack(side="left",padx=4)
        ttk.Label(config,textvariable=self.status).pack(side="right")
        ttk.Label(config,text="場景").pack(side="left")
        self.scene_box=ttk.Combobox(config,textvariable=self.view,values=list(LINKS),state="readonly",width=24)
        self.scene_box.pack(side="left",padx=4)
        self.scene_box.bind("<<ComboboxSelected>>",self.change_scene)
        body=ttk.Frame(root,padding=8)
        body.pack(fill="both",expand=True)
        self.map=tk.Canvas(body,bg="#26352b",highlightthickness=0,width=760,height=410)
        self.map.pack(side="left",fill="both",expand=True)
        self.map.bind("<Configure>",lambda e:self.draw())
        side=ttk.Frame(body,padding=(12,0,0,0),width=300)
        side.pack(side="right",fill="y")
        self.info=ttk.Label(side,justify="left",wraplength=270)
        self.info.pack(fill="x",pady=6)
        ttk.Label(side,text="相鄰地點").pack(anchor="w")
        self.dest_box=ttk.Combobox(side,textvariable=self.destination,state="readonly",width=24)
        self.dest_box.pack(fill="x")
        ttk.Label(side,textvariable=self.object_text,wraplength=260).pack(fill="x",pady=3)
        for label,verb in (("前往選定地點","move"),("採集選定物件","gather"),("撿拾選定物件","pick_up"),
                           ("查看物件","inspect"),("使用家具","use"),
                           ("開墾農田","farm"),("收成","harvest"),("吃食物","eat"),("休息","rest"),("等待","wait"),("放下","drop")):
            ttk.Button(side,text=label,command=lambda v=verb:self.manual(v)).pack(fill="x",pady=2)
        ttk.Label(side,text="物品").pack(anchor="w")
        ttk.Combobox(side,textvariable=self.item,values=ITEMS,state="readonly").pack(fill="x")
        ttk.Label(side,text="互動對象").pack(anchor="w")
        self.target_box=ttk.Combobox(side,textvariable=self.target,state="readonly")
        self.target_box.pack(fill="x")
        ttk.Button(side,text="贈送物品",command=lambda:self.manual("give")).pack(fill="x",pady=3)
        ttk.Button(side,text="自由交談",command=self.talk).pack(fill="x",pady=3)
        ttk.Button(side,text="一日承諾",command=lambda:self.talk("promise")).pack(fill="x",pady=3)
        ttk.Button(side,text="提出新計畫",command=self.propose).pack(fill="x",pady=3)
        ttk.Button(side,text="爭奪食物",command=lambda:self.manual("seize_food")).pack(fill="x",pady=3)
        ttk.Button(side,text="人物資料／思考網",command=self.details).pack(fill="x",pady=3)
        log_frame=ttk.LabelFrame(root,text="世界紀事 / 開發者觀察紀錄",padding=6)
        log_frame.pack(fill="both",padx=8,pady=(0,8))
        self.log=tk.Text(log_frame,height=7,wrap="word",state="disabled",bg="#202922",fg="#e7dfc8")
        scroll=ttk.Scrollbar(log_frame,command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        self.log.pack(fill="both",expand=True)
        self.refresh()
        self.write("世界已建立。Observer 模式下所有角色由模型決策；選 a–f 可接管一名角色。")
        root.after(80,self.tick)

    def write(self,text):
        self.log.configure(state="normal")
        self.log.insert("end",text+"\n")
        if int(self.log.index("end-1c").split(".")[0])>1000:
            self.log.delete("1.0","101.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    def change_mode(self,event=None):
        self.pause()
        if self.human.get()!="Observer":
            self.inspect=self.human.get()
        self.selected_object=None
        self.refresh()

    def change_scene(self,event=None):
        self.selected_object=None
        self.refresh()

    def start(self):
        self.running=True
        self.zero_turns=0
        self.status.set("運行中")

    def pause(self):
        self.running=False
        self.epoch+=1
        self.status.set("已暫停")

    def step(self):
        if self.running:
            self.pause()
        if not self.busy:
            self.request()
        else:
            self.status.set("上一回合尚未返回，請稍後單步")

    def request(self):
        human=None if self.human.get()=="Observer" else self.human.get()
        actor=self.session.next_actor(human)
        if actor is None:
            self.pause()
            self.status.set("沒有可行動角色")
            return
        try:
            player=OllamaPlayer(self.model.get())
        except ValueError as exc:
            self.pause()
            self.status.set(str(exc))
            return
        session=self.session
        snapshot=session.world.dumps()
        epoch=self.epoch
        self.request_epoch=epoch
        observation=session.world.observe(actor)
        history=list(session.history.get(actor,[]))
        self.busy=True
        self.started=time.perf_counter()
        def worker():
            try:
                decision=decide_grounded(player,observation,history)
                self.pending.put((session,snapshot,epoch,actor,decision,None))
            except Exception as exc:
                self.pending.put((session,snapshot,epoch,actor,None,str(exc)))
        threading.Thread(target=worker,daemon=True).start()

    def decision_is_current(self,session,snapshot,actor,action):
        return snapshot==session.world.dumps() and actor!=self.human.get()

    def tick(self):
        if self.busy:
            try:
                session,snapshot,epoch,actor,action,error=self.pending.get_nowait()
            except queue.Empty:
                if self.running or self.epoch==getattr(self,"request_epoch",self.epoch):
                    self.status.set(f"推理中 {time.perf_counter()-self.started:.1f}s")
            else:
                self.busy=False
                if session is self.session and epoch==self.epoch:
                    if error:
                        self.pause()
                        self.status.set("模型錯誤，已暫停")
                        self.write("Developer: "+error)
                    elif self.decision_is_current(session,snapshot,actor,action["action"]):
                        self.record(actor,action["action"],"ai",action)
                        self.status.set("運行中" if self.running else "已暫停／單步完成")
                    else:
                        self.status.set("狀態已改變，捨棄舊決策")
                self.next_time=time.monotonic()+.7/int(self.speed.get())
        if self.running and not self.busy and time.monotonic()>=getattr(self,"next_time",0):
            self.request()
        self.root.after(80,self.tick)

    def record(self,actor,action,source,declaration=None):
        e=self.session.act(actor,action,source,declaration)
        tag=f"[{SOURCES[source]}] " if self.labels.get() else ""
        self.write(clock(e["minute"])+" "+tag+event_sentence(e))
        if declaration is not None and self.show_thought.get():
            self.write("  [AI 宣告] "+declaration["focus"]+"｜"+declaration["intent"]+"｜目標："+declaration["goal"])
        self.refresh()
        self.zero_turns=self.zero_turns+1 if e["minutes"]==0 else 0
        if self.running and self.zero_turns>=12:
            self.pause()
            self.write("Developer: 連續十二次未推進時間，已暫停以免空轉。")

    def talk(self,verb="talk"):
        actor=self.human.get()
        if actor=="Observer":
            self.status.set("請先接管角色")
            return
        target=self.target.get()
        if not target:
            self.status.set("附近沒有交談對象")
            return
        speech=simpledialog.askstring("承諾" if verb=="promise" else "交談","想對對方說什麼？（最多 240 字）",parent=self.root)
        if speech:
            self.record(actor,{"action":verb,"target":target,"text":speech},"human")

    def propose(self):
        actor=self.human.get()
        if actor=="Observer":
            self.status.set("請先接管角色")
            return
        speech=simpledialog.askstring("計畫","希望研究或建立什麼？",parent=self.root)
        if speech:
            self.record(actor,{"action":"propose","text":speech},"human")

    def manual(self,verb):
        actor=self.human.get()
        if actor=="Observer":
            self.status.set("請先在控制選單接管 a–f")
            return
        a={"action":verb}
        if verb in ("farm","harvest"):
            units=simpledialog.askinteger("農地面積","選擇 1、3 或 9 單位土地",initialvalue=1,minvalue=1,maxvalue=9,parent=self.root)
            if units is None: return
            if units not in (1,3,9):
                self.status.set("請選 1、3 或 9")
                return
            a["units"]=units
        if verb=="seize_food": a["target"]=self.target.get()
        if verb=="move":
            a["destination"]=self.destination.get()
        if verb in ("gather","pick_up","inspect","use"):
            if not self.selected_object:
                self.status.set("請先點選場景中的物件")
                return
            a["object_id"]=self.selected_object
        if verb in ("drop","give"):
            a["item"]=self.item.get()
        if verb=="give":
            a["target"]=self.target.get()
        self.record(actor,a,"human")

    def select(self,actor):
        self.inspect=actor
        self.refresh()

    def refresh(self):
        w=self.session.world
        ids=list(w.characters)
        self.control_box.configure(values=["Observer"]+ids)
        if self.human.get() not in ["Observer"]+ids: self.human.set("Observer")
        if self.inspect not in ids: self.inspect=ids[0]
        c=w.characters[self.inspect]
        human=self.human.get()
        if human in ids:
            self.view.set(w.characters[human].location)
            self.scene_box.configure(state="disabled")
        else:
            self.scene_box.configure(state="readonly")
        loc=self.view.get()
        destinations=LINKS[loc]
        self.dest_box.configure(values=destinations)
        if self.destination.get() not in destinations:
            self.destination.set(destinations[0])
        obj=w.objects.get(self.selected_object)
        if obj is None or obj["location"]!=loc:
            self.selected_object=None
            self.object_text.set("點選場景中的物件")
        self.time_text.set(clock(w.minute))
        targets=[x["id"] for x in w.observe(self.human.get())["nearby"]] if self.human.get() in ids else []
        self.target_box.configure(values=targets)
        if self.target.get() not in targets: self.target.set(targets[0] if targets else "")
        inv="、".join(f"{ITEM_NAMES[k]} ×{v}" for k,v in c.inventory.items() if v) or "空"
        self.info.configure(text=f"{c.name} ({c.id})｜{PLACES[c.location]}\nHP {c.hp:.0f} / 100\n體力 {c.stamina:.0f} / {c.max_stamina}\n魔力 {c.mana:.0f} / {c.attributes['MANA_CAP']}\n飢餓 {c.hunger:.1f}\n背包：{inv}\n操作：{self.human.get()}")
        self.draw()

    def choose_object(self,oid):
        obj=self.session.world.objects.get(oid)
        if obj and obj["location"]==self.view.get():
            self.selected_object=oid
            self.object_text.set(f"{obj['label']}｜{oid}｜大小 {obj['size']:.2f}｜{obj['state']}")
            if obj["kind"]=="farm_plot": self.object_text.set(f"農田 {oid}｜距離成熟 {max(0,obj['ready_minute']-self.session.world.minute)} 分鐘")
            self.draw()

    def choose_destination(self,loc):
        if self.human.get()=="Observer":
            self.view.set(loc)
            self.change_scene()
        else:
            self.destination.set(loc)
            self.manual("move")

    def draw(self):
        cv=self.map
        cv.delete("all")
        width=max(cv.winfo_width(),300); height=max(cv.winfo_height(),250)
        scale=min(width/760,height/450)
        ox=(width-760*scale)/2; oy=(height-450*scale)/2
        def rect(x,y,w,h,color,tag=(),outline=""):
            return cv.create_rectangle(ox+x*scale,oy+y*scale,ox+(x+w)*scale,oy+(y+h)*scale,fill=color,outline=outline,tags=tag)
        def txt(x,y,s,color="#f3e5bf",size=12,tag=()):
            return cv.create_text(ox+x*scale,oy+y*scale,text=s,fill=color,font=("Microsoft JhengHei",max(8,int(size*scale))),tags=tag)
        def tree(x,y):
            rect(x+14,y+28,12,18,"#725536")
            rect(x,y+8,42,30,"#284b36")
            rect(x+8,y,26,28,"#386346")
        loc=self.view.get()
        outdoor=loc in (HOME,WILD)
        rect(5,5,750,440,"#526e46" if outdoor else "#ac9671")
        for yy in range(52,400,24):
            for xx in range(15,745,24):
                rect(xx,yy,3 if outdoor else 19,3 if outdoor else 1,"#698456" if outdoor else "#9a835e")
        if outdoor:
            rect(350,37,64,364,"#99835e")
            for x,y in ((22,58),(690,66),(24,335),(689,330)):
                tree(x,y)
        else:
            rect(5,42,750,16,"#614b39")
            rect(5,58,16,342,"#614b39")
            rect(739,58,16,342,"#614b39")
        if loc==HOME:
            tag="house"
            rect(245,65,260,113,"#b29a71",tag)
            rect(232,50,286,28,"#87513e",tag)
            rect(351,126,58,52,"#503d2b",tag)
            rect(276,90,35,32,"#e2c58c",tag)
            rect(449,90,35,32,"#e2c58c",tag)
            txt(380,187,"進入家中",tag=tag)
            cv.tag_bind(tag,"<Button-1>",lambda event:self.choose_destination(LIVING))
        objects=[o for o in self.session.world.objects.values() if o["location"]==loc]
        # Each item is drawn exactly once. Coordinates are deterministic display positions, not movement physics.
        colors={"stone":"#a3a79a","food":"#d6a85d","wood":"#9d7146","sofa":"#6e8d78","table":"#845f3f",
                "stove":"#565d60","counter":"#ad835c","toilet":"#e4e4da","sink":"#c7d7d4","bed":"#7789aa","wardrobe":"#806044","farm_plot":"#79603d"}
        farm_index=0
        for i,o in enumerate(objects):
            tag="obj_"+o["id"]
            if o["kind"]=="farm_plot":
                px=25+(farm_index%6)*32; py=65+(farm_index//6)*35
                farm_index+=1
                mature=self.session.world.minute>=o["ready_minute"]
                rect(px,py,29,32,"#80603d",tag,"#ffe49b" if o["id"]==self.selected_object else "#514832")
                for dx in (6,15,24): rect(px+dx-2,py+7,4,18,"#b8c477" if mature else "#73985c",tag)
                cv.tag_bind(tag,"<Button-1>",lambda event,oid=o["id"]:self.choose_object(oid))
                continue
            if o["state"]=="furniture":
                px,py=130+i%3*210,125+i//3*90
                ow,oh=(110,62) if o["kind"] in ("bed","sofa","table","counter") else (65,60)
            else:
                px,py=60+i%9*76,90+i//9*66
                ow,oh=24*o["size"],19*o["size"]
            col=colors.get(o["kind"],"#b5a38c")
            rect(px,py,ow,oh,col,tag,"#ffe49b" if o["id"]==self.selected_object else "#4d503e")
            if o["kind"]=="stone":
                rect(px+ow*.15,py-oh*.16,ow*.64,oh*.32,"#c1c5b8",tag)
            elif o["kind"]=="bed":
                rect(px+8,py+6,ow-16,16,"#e5d7ba",tag)
            txt(px+ow/2,py+oh+11,o["label"],size=10,tag=tag)
            cv.tag_bind(tag,"<Button-1>",lambda event,oid=o["id"]:self.choose_object(oid))
        for i,c in enumerate(self.session.world.characters.values()):
            if c.location!=loc: continue
            px=75+i%6*118; py=340
            tag="char_"+c.id
            rect(px-5,py+29,35,7,"#304a34",tag)
            rect(px+5,py,14,13,"#d5ae84",tag)
            rect(px+4,py-5,16,6,"#634d36",tag)
            rect(px,py+13,24,17,COLORS[i%len(COLORS)],tag)
            rect(px+3,py+30,7,10,"#37372f",tag)
            rect(px+14,py+30,7,10,"#37372f",tag)
            rect(px-17,py-26,62,18,"#1d3126" if c.id!=self.inspect else "#986b42",tag)
            txt(px+12,py-17,c.name,size=10,tag=tag)
            cv.tag_bind(tag,"<Button-1>",lambda event,cid=c.id:self.select(cid))
        rect(5,5,750,32,"#24372b")
        txt(380,21,PLACES[loc],size=16)
        for i,dest in enumerate(LINKS[loc]):
            tag="door_"+str(i)
            x=25+i*182
            rect(x,405,168,32,"#594b35",tag)
            txt(x+84,421,("查看 " if self.human.get()=="Observer" else "前往 ")+PLACES[dest],size=11,tag=tag)
            cv.tag_bind(tag,"<Button-1>",lambda event,d=dest:self.choose_destination(d))

    def details(self):
        view=self.session.world.observe(self.inspect)
        obs={**view["self"],"relationships":view.get("relationships",{}),"thought_context":view.get("thought_context",{}),"developer_memory_archive":self.session.world.minds[self.inspect]["memories"]}
        window=tk.Toplevel(self.root); window.title(obs["name"])
        text=tk.Text(window,width=70,height=35,wrap="word")
        text.pack(fill="both",expand=True)
        text.insert("1.0",json.dumps(obs,ensure_ascii=False,indent=2)); text.configure(state="disabled")

    def save(self):
        self.pause()
        name=filedialog.asksaveasfilename(defaultextension=".save.json",filetypes=[("Private save","*.save.json")])
        if name:
            try: Path(name).write_text(self.session.world.dumps(),encoding="utf-8")
            except OSError as exc: messagebox.showerror("Save",str(exc))

    def load(self):
        self.pause()
        name=filedialog.askopenfilename(filetypes=[("Private save","*.save.json"),("JSON","*.json")])
        if name:
            try:
                w=MapWorld.loads(Path(name).read_text(encoding="utf-8"))
                if not w.characters: raise ValueError("Empty world")
                self.session=ObserverSession(w)
                self.human.set("Observer")
                self.view.set(HOME)
                self.selected_object=None
                self.refresh()
                self.log.configure(state="normal"); self.log.delete("1.0","end"); self.log.configure(state="disabled")
                self.write("已讀取世界；新紀事從此刻開始。")
            except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc: messagebox.showerror("Load",str(exc))

    def export_story(self):
        name=filedialog.asksaveasfilename(defaultextension=".md",filetypes=[("Markdown","*.md")])
        if name:
            try: Path(name).write_text(self.session.story(),encoding="utf-8")
            except OSError as exc: messagebox.showerror("Export",str(exc))


if __name__=="__main__":
    root=tk.Tk()
    PixelGame(root)
    root.mainloop()
