"""Clickable pixel-style local RPG and autonomous observer. Tkinter, Python 3.10+."""
import json
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from game import HOME, WILD, ITEMS, World
from agent import OllamaPlayer
from observer import ObserverSession, starter_world, clock, event_sentence, SOURCES, PLACES, ITEM_NAMES

COLORS = ("#6da5ba", "#bf9864", "#b97883", "#9d8aba", "#90b87b", "#c3bb76")


class PixelGame:
    def __init__(self, root):
        self.root = root
        self.session = ObserverSession(starter_world())
        self.running = False
        self.busy = False
        self.epoch = 0
        self.pending = queue.Queue()
        self.human = tk.StringVar(value="Observer")
        self.inspect = "a"
        self.model = tk.StringVar(value="qwen3:4b-instruct")
        self.speed = tk.StringVar(value="1")
        self.item = tk.StringVar(value="stone")
        self.target = tk.StringVar()
        self.labels = tk.BooleanVar(value=True)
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
        ttk.Label(config,textvariable=self.status).pack(side="right")
        body=ttk.Frame(root,padding=8)
        body.pack(fill="both",expand=True)
        self.map=tk.Canvas(body,bg="#26352b",highlightthickness=0,width=760,height=410)
        self.map.pack(side="left",fill="both",expand=True)
        self.map.bind("<Configure>",lambda e:self.draw())
        side=ttk.Frame(body,padding=(12,0,0,0),width=300)
        side.pack(side="right",fill="y")
        self.info=ttk.Label(side,justify="left",wraplength=270)
        self.info.pack(fill="x",pady=6)
        for label,verb in (("前往另一地點","move"),("採集","gather"),("撿拾","pick_up"),
                           ("吃食物","eat"),("休息","rest"),("等待","wait"),("放下","drop")):
            ttk.Button(side,text=label,command=lambda v=verb:self.manual(v)).pack(fill="x",pady=2)
        ttk.Label(side,text="物品").pack(anchor="w")
        ttk.Combobox(side,textvariable=self.item,values=ITEMS,state="readonly").pack(fill="x")
        ttk.Label(side,text="贈送對象").pack(anchor="w")
        self.target_box=ttk.Combobox(side,textvariable=self.target,state="readonly")
        self.target_box.pack(fill="x")
        ttk.Button(side,text="贈送物品",command=lambda:self.manual("give")).pack(fill="x",pady=3)
        ttk.Button(side,text="人物資料",command=self.details).pack(fill="x",pady=3)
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
        self.refresh()

    def start(self):
        self.running=True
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
                action=player.decide(observation,history)
                self.pending.put((session,snapshot,epoch,actor,action,None))
            except Exception as exc:
                self.pending.put((session,snapshot,epoch,actor,None,str(exc)))
        threading.Thread(target=worker,daemon=True).start()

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
                    elif snapshot==session.world.dumps() and actor!=self.human.get():
                        self.record(actor,action,"ai")
                        self.status.set("運行中" if self.running else "單步完成")
                    else:
                        self.status.set("狀態已改變，捨棄舊決策")
                self.next_time=time.monotonic()+.7/int(self.speed.get())
        if self.running and not self.busy and time.monotonic()>=getattr(self,"next_time",0):
            self.request()
        self.root.after(80,self.tick)

    def record(self,actor,action,source):
        e=self.session.act(actor,action,source)
        tag=f"[{SOURCES[source]}] " if self.labels.get() else ""
        self.write(clock(e["minute"])+" "+tag+event_sentence(e))
        self.refresh()

    def manual(self,verb):
        actor=self.human.get()
        if actor=="Observer":
            self.status.set("請先在控制選單接管 a–f")
            return
        a={"action":verb}
        if verb=="move":
            a["destination"]=self.session.world.observe(actor)["destinations"][0]
        if verb in ("gather","pick_up","drop","give"):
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
        self.time_text.set(clock(w.minute))
        targets=[x["id"] for x in w.observe(self.human.get())["nearby"]] if self.human.get() in ids else []
        self.target_box.configure(values=targets)
        if self.target.get() not in targets: self.target.set(targets[0] if targets else "")
        inv="、".join(f"{ITEM_NAMES[k]} ×{v}" for k,v in c.inventory.items() if v) or "空"
        self.info.configure(text=f"{c.name} ({c.id})｜{PLACES[c.location]}\nHP {c.hp:.0f} / 100\n體力 {c.stamina:.0f} / {c.max_stamina}\n魔力 {c.mana:.0f} / {c.attributes['MANA_CAP']}\n飢餓 {c.hunger:.1f}\n背包：{inv}\n操作：{self.human.get()}")
        self.draw()

    def draw(self):
        cv=self.map
        cv.delete("all")
        width=max(cv.winfo_width(),300); height=max(cv.winfo_height(),250)
        scale=min(width/760,height/400)
        ox=(width-760*scale)/2; oy=(height-400*scale)/2
        def rect(x,y,w,h,color,tag=()):
            return cv.create_rectangle(ox+x*scale,oy+y*scale,ox+(x+w)*scale,oy+(y+h)*scale,fill=color,outline="",tags=tag)
        def txt(x,y,s,color="#f3e5bf",size=12,tag=()):
            return cv.create_text(ox+x*scale,oy+y*scale,text=s,fill=color,font=("Microsoft JhengHei",max(8,int(size*scale))),tags=tag)
        def tree(x,y):
            rect(x+12,y+26,9,15,"#725536")
            rect(x,y+8,34,23,"#284b36")
            rect(x+7,y,20,24,"#386346")
        for k,loc in enumerate((HOME,WILD)):
            x=k*380
            rect(x+4,4,372,392,"#526e46" if k==0 else "#3f6447")
            for yy in range(42,396,24):
                for xx in range(x+12,x+368,24):
                    rect(xx,yy,3,3,"#688153" if (xx+yy)%48 else "#3c583b")
            rect(x+158,38,60,352,"#99835e")
            rect(x+4,200,372,48,"#99835e")
            for tx,ty in ((25,48),(320,52),(35,310),(320,310),(270,95)):
                tree(x+tx,ty)
            if loc==HOME:
                for hx,hy in ((75,80),(235,120)):
                    rect(x+hx,hy,75,65,"#b19b72")
                    rect(x+hx-6,hy-15,87,20,"#855443")
                    rect(x+hx+8,hy-25,59,12,"#9b6950")
                    rect(x+hx+27,hy+36,22,29,"#5a4531")
                    rect(x+hx+8,hy+12,14,16,"#e0c189")
            ground=self.session.world.ground[loc]
            for j,(item,color) in enumerate((("food","#d6a85d"),("stone","#a3a79a"),("wood","#9d7146"))):
                px=x+24+j*118
                rect(px,365,15,12,color)
                txt(px+56,371,f"{ITEM_NAMES[item]} {ground.get(item,0)}",size=10)
            rect(x+4,4,372,30,"#24372b")
            txt(x+190,19,PLACES[loc],size=15)
            for i,c in enumerate(self.session.world.characters.values()):
                if c.location!=loc: continue
                px=x+80+(i%3)*105; py=183+(i//3)*95
                tag="char_"+c.id
                rect(px-5,py+29,35,7,"#304a34",tag)
                rect(px+5,py,14,13,"#d5ae84",tag)
                rect(px+4,py-5,16,6,"#634d36",tag)
                rect(px,py+13,24,17,COLORS[i%len(COLORS)],tag)
                rect(px+3,py+30,7,10,"#37372f",tag)
                rect(px+14,py+30,7,10,"#37372f",tag)
                rect(px-17,py-26,58,18,"#1d3126" if c.id!=self.inspect else "#986b42",tag)
                txt(px+12,py-17,c.name,size=10,tag=tag)
                cv.tag_bind(tag,"<Button-1>",lambda event,cid=c.id:self.select(cid))

    def details(self):
        obs=self.session.world.observe(self.inspect)["self"]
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
                w=World.loads(Path(name).read_text(encoding="utf-8"))
                if not w.characters: raise ValueError("Empty world")
                self.session=ObserverSession(w)
                self.human.set("Observer")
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
