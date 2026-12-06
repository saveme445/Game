"""Keyboard-controlled local RPG slice, using the existing PixelGame and MapWorld."""
import tkinter as tk
from tkinter import simpledialog, messagebox, ttk
from pixel_game import PixelGame, COLORS
from observer import PLACES
from game import HOME, WILD
from walk_scene import WIDTH, HEIGHT, layout, spawn_for, step, reachable, adjacent, seed_existing_crops, interaction_choices, still_feasible


class WalkingGame(PixelGame):
    def __init__(self, root):
        self.walk_positions={}
        self.last_npc=tk.StringVar(master=root,value="NPC：尚未行動")
        super().__init__(root)
        seed_existing_crops(self.session.world)
        self.human.set("a")
        self.inspect="a"
        self.refresh()
        root.title("Clausus — Walking village prototype")
        root.geometry("1250x880")
        self.map.bind("<KeyPress>",self.key)
        self.map.bind("<Button-1>",lambda e:self.map.focus_set())
        self.map.focus_set()
        self.write("方向鍵 / WASD 移動；E 互動；F 吃飯；R 休息；T 等待。點地圖取得鍵盤焦點。")
        bar=ttk.Frame(root,padding=(8,4))
        bar.pack(fill="x",before=self.map.master)
        ttk.Label(bar,text="WASD / 方向鍵：移動").pack(side="left",padx=6)
        for key,title,fn in (("E","互動",self.interact),("F","吃飯",lambda:self.manual("eat")),
                             ("R","休息",lambda:self.manual("rest")),("T","等待",lambda:self.manual("wait"))):
            ttk.Button(bar,text=key+" "+title,command=fn).pack(side="left",padx=3)
        self.hint=tk.StringVar(master=root,value="")
        ttk.Label(bar,textvariable=self.hint,foreground="#805e20").pack(side="left",padx=10)
        ttk.Label(root,textvariable=self.last_npc,padding=(8,3)).pack(fill="x",before=self.map.master)
        self.write("開局已有九塊農田。NPC 預設自主運行；暫停按鈕可停止 NPC。需要 Ollama。")
        self.refresh()
        self.start()

    def position(self,actor):
        w=self.session.world
        loc=w.characters[actor].location
        old=self.walk_positions.get(actor)
        if old is None or old[0]!=loc:
            tile=spawn_for(w,actor,old[0] if old else None)
            self.walk_positions[actor]=(loc,tile)
        return self.walk_positions[actor][1]

    def scene(self,loc):
        w=self.session.world
        s=layout(w,loc)
        for cid in list(s["people"]):
            if cid in self.walk_positions or cid==self.human.get():
                s["people"][cid]=self.position(cid)
        return s

    def key(self,event):
        actor=self.human.get()
        w=self.session.world
        if actor not in w.characters or w.characters[actor].hp<=0:
            return
        k=event.keysym.lower()
        dirs={"w":"up","s":"down","a":"left","d":"right",
              "up":"up","down":"down","left":"left","right":"right"}
        if k in dirs:
            loc=w.characters[actor].location
            s=self.scene(loc)
            blocked=set(s["objects"].values())|set(s["doors"].values())|{p for cid,p in s["people"].items() if cid!=actor}
            if s["field_gate"] is not None: blocked.add(s["field_gate"])
            self.walk_positions[actor]=(loc,step(self.position(actor),dirs[k],blocked))
            self.draw()
        elif k=="e": self.interact()
        elif k in ("f","r","t"): self.manual({"f":"eat","r":"rest","t":"wait"}[k])
        else: return
        return "break"

    def change_mode(self,event=None):
        running=self.running
        super().change_mode(event)
        if running: self.start()
        self.map.focus_set()

    def decision_is_current(self,session,snapshot,actor,action):
        return still_feasible(session.world,snapshot,actor,action,self.human.get())

    def select(self,actor):
        super().select(actor)
        if actor!=self.human.get() and actor in self.session.world.characters:
            self.target.set(actor)

    def record(self,actor,action,source,declaration=None):
        w=self.session.world
        previous=w.characters[actor].location
        if source=="human":
            if not reachable(self.scene(previous),self.position(actor),action,w):
                self.status.set("請先走到目標、門口或農田旁，再互動。")
                self.map.focus_set()
                return
        super().record(actor,action,source,declaration)
        if source=="ai":
            e=self.session.events[-1]
            from observer import event_sentence
            self.last_npc.set("NPC："+event_sentence(e))
        if source=="human":
            if w.characters[actor].location!=previous:
                self.walk_positions[actor]=(w.characters[actor].location,spawn_for(w,actor,previous))
                self.draw()
            self.map.focus_set()

    def interact(self):
        actor=self.human.get()
        world=self.session.world
        if actor not in world.characters or world.characters[actor].hp<=0:
            self.status.set("請先選擇存活角色。")
            return
        choices=interaction_choices(world,self.scene(world.characters[actor].location),
                                    self.position(actor),actor,self.selected_object)
        if not choices:
            self.status.set("附近沒有可互動物件，請靠近目標。")
            self.map.focus_set()
            return
        choice=choices[0]
        if choice["kind"]=="field":
            answer=messagebox.askyesnocancel("農地","是：收成｜否：開墾｜取消：返回",parent=self.root)
            if answer is not None: self.manual("harvest" if answer else "farm")
        elif choice["kind"]=="object":
            self.choose_object(choice["id"])
            self.manual(choice["verb"])
        elif choice["kind"]=="door":
            self.choose_destination(choice["id"])
        elif choice["kind"]=="person":
            self.target.set(choice["id"])
            self.talk()
        self.map.focus_set()

    def draw(self):
        cv=self.map
        cv.delete("all")
        w=self.session.world
        loc=self.view.get()
        s=self.scene(loc)
        size=min(max(cv.winfo_width(),300)/WIDTH,max(cv.winfo_height(),250)/HEIGHT)
        ox=(cv.winfo_width()-WIDTH*size)/2
        oy=(cv.winfo_height()-HEIGHT*size)/2
        def tile(p,color,tag="",outline="",inset=0):
            x,y=p
            return cv.create_rectangle(ox+(x+inset)*size,oy+(y+inset)*size,
                ox+(x+1-inset)*size,oy+(y+1-inset)*size,
                fill=color,outline=outline,tags=(tag,) if tag else ())
        def label(p,txt,tag="",color="#f7edcf"):
            x,y=p
            cv.create_text(ox+(x+.5)*size,oy+(y+.5)*size,text=txt,
                fill=color,font=("Microsoft JhengHei",max(8,int(size*.4))),tags=(tag,) if tag else ())
        outside=loc in (HOME,WILD)
        for y in range(HEIGHT):
            for x in range(WIDTH):
                tile((x,y),("#5c794d" if (x+y)%2 else "#607e50") if outside else
                     ("#aa916b" if (x+y)%2 else "#b19a75"))
        for dest,p in s["doors"].items():
            tag="door_"+dest
            tile(p,"#534433",tag,"#e2c18a")
            label(p,"門",tag)
            cv.tag_bind(tag,"<Button-1>",lambda e,d=dest:self.choose_destination(d))
        if s["field_gate"] is not None:
            tile(s["field_gate"],"#756045","field_gate","#e1ce96")
            label(s["field_gate"],"田","field_gate")
            cv.tag_bind("field_gate","<Button-1>",lambda e:self.status.set("靠近農田入口，按 E 開墾或收成"))
        colors={"stone":"#a3a79a","food":"#d3ad62","wood":"#94673d","bed":"#7991b8",
                "sofa":"#789c82","table":"#7d5838","stove":"#5b6468",
                "toilet":"#e6e4dc","sink":"#c4d5d8","wardrobe":"#805a42","counter":"#a67952"}
        glyph={"stone":"石","food":"食","wood":"木","bed":"床","sofa":"椅","table":"桌",
               "stove":"灶","toilet":"廁","sink":"水","wardrobe":"櫃","counter":"台"}
        for oid,p in s["objects"].items():
            o=w.objects[oid]; tag="obj_"+oid
            outline="#fff0a1" if oid==self.selected_object else "#434f3e"
            if o["kind"]=="farm_plot":
                ready=w.minute>=o["ready_minute"]
                tile(p,"#80603d",tag,outline)
                label(p,"熟" if ready else "苗",tag,"#dfdb83" if ready else "#9ad080")
            else:
                tile(p,colors.get(o["kind"],"#a38f79"),tag,outline,.12)
                label(p,glyph.get(o["kind"],"物"),tag)
            cv.tag_bind(tag,"<Button-1>",lambda e,oid=oid:self.choose_object(oid))
        human=self.human.get()
        for i,(cid,p) in enumerate(s["people"].items()):
            tag="char_"+cid
            tile(p,"#e9c66d" if cid==human else COLORS[i%len(COLORS)],tag,
                 "#fff6be" if cid==human else "#334836",.08)
            label(p,w.characters[cid].name[:2],tag,"#253327")
            cv.tag_bind(tag,"<Button-1>",lambda e,cid=cid:self.select(cid))
        cv.create_text(ox+size,oy+size*.5,anchor="w",text=PLACES[loc],fill="#fff2cf",
                       font=("Microsoft JhengHei",max(10,int(size*.55)),"bold"))
        if human in s["people"]:
            pos=s["people"][human]
            for p in [*s["objects"].values(),*s["doors"].values(),*s["people"].values(),s["field_gate"]]:
                if p!=pos and adjacent(pos,p):
                    x,y=p
                    cv.create_rectangle(ox+x*size,oy+y*size,ox+(x+1)*size,oy+(y+1)*size,
                                        outline="#fff2a4",width=2)
        choices=interaction_choices(w,s,s["people"].get(human),human,self.selected_object)
        if hasattr(self,"hint"):
            self.hint.set("E "+choices[0]["label"] if choices else
                          "靠近物件、人物或門口" if human in s["people"] else "觀察模式")
        if choices:
            p=choices[0]["tile"]
            x,y=p
            tx=ox+(x+.5)*size
            ty=oy+max(.5,y-.45)*size
            # The exact target of E is marked, even when several targets are adjacent.
            item=cv.create_text(tx,ty,text="[E] "+choices[0]["label"],fill="#fff6cf",
                                font=("Microsoft JhengHei",max(9,int(size*.48)),"bold"))
            bb=cv.bbox(item)
            if bb:
                bg=cv.create_rectangle(bb[0]-5,bb[1]-2,bb[2]+5,bb[3]+2,fill="#25372b",outline="#e9c66d")
                cv.tag_lower(bg,item)
        # Door names are shown permanently beneath the door tiles.
        for dest,p in s["doors"].items():
            x,y=p
            cv.create_text(ox+(x+.5)*size,oy+(y-.25)*size,text=PLACES[dest],fill="#fff2cf",
                           font=("Microsoft JhengHei",max(8,int(size*.37))))

    def load(self):
        running=self.running
        old=self.session
        super().load()
        if self.session is not old:
            self.walk_positions.clear()
            self.last_npc.set("NPC：已讀取世界")
            self.refresh()
        if running: self.start()
        self.map.focus_set()


if __name__=="__main__":
    root=tk.Tk()
    WalkingGame(root)
    root.mainloop()
