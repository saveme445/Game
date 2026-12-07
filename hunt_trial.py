"""Alpha 0.10-dev.3: isolated, seeded hunting encounter and Tkinter test client.
Uses real Character records and species target policy, not the village save.
No Ollama or external dependencies. Tuning values are provisional.
"""
import random
from game import Character, scores, ATTRIBUTES, HOME, WILD
from hunt_threat import SPECIES, NAME_ZH, NAME_EN, select_target

ACTIONS = {"attack":"普通攻擊", "heavy":"重擊", "guard":"防禦", "recover":"調整呼吸", "flee":"撤退"}
COSTS = {"attack":8, "heavy":17, "guard":4, "recover":0, "flee":10}
GEAR = {"player": ("獵刀", 7, "布衣", 2), "warrior": ("長劍", 14, "皮甲", 8),
        "hunter": ("獵矛", 10, "皮衣", 4), "villager": ("木棍", 4, "布衣", 2)}

class HuntEncounter:
    def __init__(self, player_power=45, seed=42):
        if type(player_power) is not int or not 0 <= player_power <= 100:
            raise ValueError("Invalid player power")
        self.rng = random.Random(seed)
        profiles = [
            ("player","你",player_power,player_power,player_power,player_power,30),
            ("warrior","村莊戰士",85,70,25,80,85),
            ("hunter","村莊獵人",60,65,20,55,65),
            ("villager","村民",40,40,10,45,10)]
        self.party = {}
        for cid,name,strength,speed,mana,constitution,skill in profiles:
            a = scores(ATTRIBUTES)
            a.update(STR=strength,SPD=speed,MANA_OUT=mana,CON=constitution)
            self.party[cid] = Character.create(cid,name,self.rng,attributes=a,
                                               location=WILD,skills={"weapon":skill})
        self.beast_hp = 185
        self.beast_max_hp = self.beast_hp
        self.round = 0
        self.status = "active"
        self.guarding = set()
        self.loot = []
        self.fallen = []
        self.last_target = None
        self.log = ["一頭"+NAME_ZH+"出現在狩獵隊面前。"]
    @property
    def player(self):
        return self.party["player"]
    def alive(self, c):
        return c.hp > 0 and c.location == WILD
    def target(self):
        return select_target(SPECIES,self.party.values(),WILD) if self.beast_hp > 0 else None
    def available(self):
        if self.status != "active":
            return []
        return [a for a in ACTIONS if self.player.stamina >= COSTS[a]]
    def _hit(self, c, heavy):
        _,weapon,_,_ = GEAR[c.id]
        # Skills modestly affect combat, never the species' sensing score.
        skill = c.skills.get("weapon",0)
        chance = min(.96,.67+c.effective("DEX")*.003+skill*.0008-(.12 if heavy else 0))
        if self.rng.random() >= chance:
            self.log.append(c.name+"的攻擊落空。")
            return
        fatigue = .65+.35*c.stamina/c.max_stamina
        dmg = max(1,round((6+c.effective("STR")*.13+weapon+skill*.04)*fatigue*(1.55 if heavy else 1)-7))
        self.beast_hp = max(0,self.beast_hp-dmg)
        self.log.append(f"{c.name}造成 {dmg} 點傷害。")
    def _act(self, c, action):
        c.stamina -= COSTS[action]
        if action in ("attack","heavy"):
            self._hit(c,action=="heavy")
        elif action == "guard":
            self.guarding.add(c.id)
            self.log.append(c.name+"採取防禦姿態。")
        elif action == "recover":
            c.stamina = min(c.max_stamina,c.stamina+15)
            self.log.append(c.name+"調整呼吸，恢復體力。")
        else:
            chance = min(.90,.30+c.effective("SPD")*.004+c.stamina*.002)
            if self.rng.random() < chance:
                c.location = HOME
                self.log.append(c.name+"成功脫離遭遇。")
            else:
                self.log.append(c.name+"未能脫離遭遇。")
    def _beast_action(self):
        self.last_target = self.target()
        if self.last_target is None:
            return
        c = self.party[self.last_target]
        _,_,_,armor = GEAR[c.id]
        dmg = max(1,round(38+self.rng.randint(-5,5)-armor-c.effective("CON")*.08))
        if c.id in self.guarding:
            dmg = max(1,round(dmg*.45))
        c.hp = max(0,c.hp-dmg)
        self.log.append(f"{NAME_ZH}攻擊{c.name}，造成 {dmg} 點傷害。")
        if c.hp == 0:
            self.fallen.append({"id":c.id,"name":c.name,"items":[GEAR[c.id][0],GEAR[c.id][2]]})
            self.log.append(c.name+"死亡，裝備遺留在遭遇地。")
    def _finish(self):
        if self.player.hp <= 0:
            self.status = "dead"
        elif self.player.location != WILD:
            self.status = "retreated"
        elif self.beast_hp <= 0:
            self.status = "victory"
            self.loot = ["棘脊獵獸的鱗片","棘脊獵獸的獸皮"]
        return self.status != "active"
    def step(self, action):
        if not isinstance(action,str) or action not in self.available():
            return False
        self.round += 1
        self.guarding.clear()
        self.log.append(f"—— 第 {self.round} 輪 ——")
        self._act(self.player,action)
        if self._finish():
            return True
        # Test companions have transparent deterministic policies, not LLM minds.
        for cid,c in self.party.items():
            if cid == "player" or not self.alive(c):
                continue
            action = "flee" if c.hp <= 25 and c.stamina >= COSTS["flee"] else (
                "attack" if c.stamina >= COSTS["attack"] else "recover")
            self._act(c,action)
            if self._finish():
                return True
        self._beast_action()
        self._finish()
        self.guarding.clear()
        return True
    def summary(self):
        return {"status":self.status,"round":self.round,"beast_hp":self.beast_hp,
                "party":{cid:{"hp":c.hp,"stamina":c.stamina,"location":c.location}
                         for cid,c in self.party.items()},
                "loot":list(self.loot),"fallen":[{**x,"items":list(x["items"])} for x in self.fallen]}

def open_trial(parent=None):
    import tkinter as tk
    from tkinter import ttk
    root = tk.Toplevel(parent) if parent is not None else tk.Tk()
    root.title("Clausus | 棘脊獵獸狩獵測試")
    root.geometry("800x680")
    root.minsize(660,560)
    bg="#19262a"; fg="#eee5d3"; gold="#e4c58b"
    root.configure(bg=bg)
    header=tk.Frame(root,bg=bg); header.pack(fill="x",padx=14,pady=8)
    tk.Label(header,text=NAME_ZH+"  /  "+NAME_EN,bg=bg,fg=gold,font=("Microsoft JhengHei",20,"bold")).pack(anchor="w")
    tk.Label(header,text="獨立戰鬥測試｜不讀取或修改人生存檔",bg=bg,fg=fg).pack(anchor="w")
    settings=tk.Frame(root,bg=bg); settings.pack(fill="x",padx=14)
    power=tk.IntVar(value=45); seed=tk.StringVar(value="42")
    tk.Label(settings,text="主角能力",bg=bg,fg=fg).pack(side="left")
    tk.Scale(settings,from_=0,to=100,orient="horizontal",variable=power,bg=bg,fg=fg,highlightthickness=0,length=180).pack(side="left")
    tk.Label(settings,text="種子",bg=bg,fg=fg).pack(side="left",padx=(10,2))
    tk.Entry(settings,textvariable=seed,width=9).pack(side="left")
    encounter=HuntEncounter()
    stats=tk.Frame(root,bg=bg); stats.pack(fill="x",padx=14,pady=8)
    lines={}
    for cid in ("beast",*encounter.party):
        row=tk.Frame(stats,bg=bg); row.pack(fill="x",pady=2)
        label=tk.Label(row,bg=bg,fg=fg,width=28,anchor="w"); label.pack(side="left")
        bar=ttk.Progressbar(row,maximum=100); bar.pack(side="left",fill="x",expand=True)
        detail=tk.Label(row,bg=bg,fg=fg,width=18,anchor="e"); detail.pack(side="right")
        lines[cid]=(label,bar,detail)
    banner=tk.Label(root,text="",bg=bg,fg=gold,font=("Microsoft JhengHei",12,"bold"))
    banner.pack(fill="x",padx=14)
    controls=tk.Frame(root,bg=bg); controls.pack(fill="x",padx=14,pady=8)
    buttons={}
    logbox=tk.Text(root,bg="#101b20",fg=fg,wrap="word",height=10,font=("Microsoft JhengHei",11),relief="flat")
    logbox.pack(fill="both",expand=True,padx=14,pady=(0,12))
    def refresh():
        label,bar,detail=lines["beast"]
        label.config(text=NAME_ZH)
        bar["value"]=100*encounter.beast_hp/encounter.beast_max_hp
        detail.config(text=f"生命 {encounter.beast_hp}/{encounter.beast_max_hp}")
        for cid,c in encounter.party.items():
            label,bar,detail=lines[cid]
            label.config(text=c.name+"｜"+GEAR[cid][0]+"・"+GEAR[cid][2])
            bar["value"]=c.hp
            state="死亡" if c.hp<=0 else "已撤退" if c.location!=WILD else f"體力 {c.stamina:.0f}"
            detail.config(text=f"生命 {c.hp:.0f}｜{state}")
        end={"active":"選擇你的下一步行動","dead":"你已死亡","retreated":"你成功撤退；其他人的後續未在此模擬","victory":"狩獵成功｜戰利品："+"、".join(encounter.loot)}
        banner.config(text=end[encounter.status])
        for action,button in buttons.items():
            button.config(state="normal" if action in encounter.available() else "disabled")
        logbox.config(state="normal"); logbox.delete("1.0","end")
        logbox.insert("end","\n".join(encounter.log)); logbox.see("end"); logbox.config(state="disabled")
    def do(action):
        if encounter.step(action): refresh()
    def restart():
        nonlocal encounter
        try: encounter=HuntEncounter(power.get(),int(seed.get()))
        except (ValueError,tk.TclError):
            banner.config(text="請輸入有效整數種子。"); return
        refresh()
    tk.Button(settings,text="重新開始",command=restart).pack(side="left",padx=8)
    for action,name in ACTIONS.items():
        b=tk.Button(controls,text=f"{name} ({COSTS[action]})",command=lambda a=action:do(a))
        b.pack(side="left",fill="x",expand=True,padx=2)
        buttons[action]=b
    refresh()
    if parent is None: root.mainloop()
    return root

if __name__ == "__main__":
    open_trial()
