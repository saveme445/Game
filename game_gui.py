"""Phase 3 local desktop test client. Python 3.10+, Tkinter."""
import json
import random
import shlex
import threading
import queue
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from game import Character, World, HOME, WILD, ITEMS
from agent import OllamaPlayer
from magic_model import faith_components, miracle_probability, miracle_peak, seal_amplification, seal_integrity


def new_world():
    rng = random.Random()
    return World([Character.create("a", "Alden", rng, interests={"exploration": 70, "walking": 30}), Character.create("b", "Beren", rng, interests={"stone collecting": 80, "walking": 20}, goals=["Build a stone collection"])])


def parse_command(text, destination):
    """Human-friendly commands translate to the same engine actions as JSON."""
    text = text.strip()
    if text.startswith("{"):
        action = json.loads(text)
        if not isinstance(action, dict):
            raise ValueError("Expected a JSON object")
        return action
    parts = shlex.split(text)
    if not parts:
        raise ValueError("Enter a command")
    verb = parts[0].lower()
    if verb in ("observe", "eat", "rest", "wait") and len(parts) == 1:
        return {"action": verb}
    if verb == "move" and len(parts) in (1, 2):
        dest = destination if len(parts) == 1 else {"home": HOME, "wilderness": WILD, "wild": WILD}.get(parts[1].lower(), parts[1])
        return {"action": "move", "destination": dest}
    if verb in ("gather", "pick_up", "drop") and len(parts) == 2:
        return {"action": verb, "item": parts[1].lower()}
    if verb == "give" and len(parts) == 3:
        return {"action": verb, "item": parts[1].lower(), "target": parts[2]}
    raise ValueError("Try move home, gather stone, give food b, rest, or JSON.")


class GameApp:
    def __init__(self, root):
        self.root, self.world = root, new_world()
        root.title("Game - Text RPG | Local test")
        root.geometry("1050x760")
        root.minsize(780, 600)
        self.actor = tk.StringVar(value="a")
        self.item = tk.StringVar(value="food")
        self.target = tk.StringVar()
        self.command = tk.StringVar()
        self.agent_model = tk.StringVar(value="qwen3:4b-instruct")
        self.agent_auto = tk.BooleanVar(value=False)
        self.agent_busy = False
        self.agent_queue = queue.Queue()
        self.agent_history = {}
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=12, pady=12)
        play = ttk.Frame(tabs, padding=12)
        lab = ttk.Frame(tabs, padding=12)
        tabs.add(play, text="Game")
        tabs.add(lab, text="Magic Lab (design test)")
        top = ttk.Frame(play)
        top.pack(fill="x")
        ttk.Label(top, text="Local test character:").pack(side="left")
        self.actor_box = ttk.Combobox(top, textvariable=self.actor, state="readonly", width=12)
        self.actor_box.pack(side="left", padx=6)
        self.actor_box.bind("<<ComboboxSelected>>", lambda event: self.refresh())
        for name, fn in (("New", self.reset), ("Save", self.save), ("Load", self.load)):
            ttk.Button(top, text=name, command=fn).pack(side="right", padx=3)
        self.summary = ttk.Label(play, font=("Segoe UI", 12), justify="left")
        self.summary.pack(fill="x", pady=12)
        toolbar = ttk.LabelFrame(play, text="Actions", padding=8)
        toolbar.pack(fill="x")
        for j, verb in enumerate(("observe", "move", "eat", "rest", "wait")):
            ttk.Button(toolbar, text=verb.title(), command=lambda v=verb: self.action(v)).grid(row=0,column=j,padx=3,pady=4,sticky="ew")
        ttk.Label(toolbar, text="Item").grid(row=1,column=0,sticky="w")
        ttk.Combobox(toolbar,textvariable=self.item,values=ITEMS,state="readonly",width=10).grid(row=1,column=1,sticky="ew")
        for j, verb in enumerate(("gather", "pick_up", "drop")):
            ttk.Button(toolbar,text=verb.replace("_"," ").title(),command=lambda v=verb:self.action(v)).grid(row=1,column=j+2,padx=3,pady=4,sticky="ew")
        ttk.Label(toolbar,text="Recipient ID").grid(row=2,column=0,sticky="w")
        self.target_box=ttk.Combobox(toolbar,textvariable=self.target,state="readonly",width=10)
        self.target_box.grid(row=2,column=1,sticky="ew")
        ttk.Button(toolbar,text="Give",command=lambda:self.action("give")).grid(row=2,column=2,padx=3,pady=4,sticky="ew")
        ttk.Button(toolbar,text="Character details",command=self.details).grid(row=2,column=3,columnspan=2,padx=3,sticky="ew")
        for col in range(5): toolbar.columnconfigure(col,weight=1)
        line=ttk.Frame(play)
        line.pack(fill="x",pady=8)
        ttk.Label(line,text="Command:").pack(side="left")
        entry=ttk.Entry(line,textvariable=self.command)
        entry.pack(side="left",fill="x",expand=True,padx=6)
        entry.bind("<Return>",lambda event:self.submit())
        ttk.Button(line,text="Send",command=self.submit).pack(side="right")
        ttk.Label(play,text="Examples: move wilderness | gather stone | give food b | rest | JSON").pack(anchor="w")
        agent_bar=ttk.LabelFrame(play,text="Local developer controller (not public gameplay)",padding=6)
        agent_bar.pack(fill="x",pady=4)
        ttk.Label(agent_bar,text="Ollama model:").pack(side="left")
        ttk.Entry(agent_bar,textvariable=self.agent_model,width=20).pack(side="left",padx=4)
        self.agent_button=ttk.Button(agent_bar,text="Other character turn",command=self.agent_turn)
        self.agent_button.pack(side="left",padx=4)
        ttk.Checkbutton(agent_bar,text="After my action",variable=self.agent_auto).pack(side="left")
        self.agent_status=ttk.Label(agent_bar,text="Ready")
        self.agent_status.pack(side="left",padx=4)
        self.log=tk.Text(play,height=10,wrap="word",state="disabled",font=("Consolas",10))
        self.log.pack(fill="both",expand=True,pady=8)
        self.build_lab(lab)
        self.refresh()
        self.write("World ready. Optional local model: start Ollama, then select Other character turn.")

    def write(self, message):
        self.log.configure(state="normal")
        self.log.insert("end",str(message)+"\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def refresh(self):
        ids=list(self.world.characters)
        self.actor_box.configure(values=ids)
        if self.actor.get() not in ids: self.actor.set(ids[0])
        o=self.world.observe(self.actor.get())
        c=o["self"]
        nearby=o["nearby"]
        targets=[x["id"] for x in nearby]
        self.target_box.configure(values=targets)
        if self.target.get() not in targets: self.target.set(targets[0] if targets else "")
        minute=o["minute"]
        inv=lambda d:", ".join(f"{k} x{v}" for k,v in d.items() if v) or "(empty)"
        self.summary.configure(text=(
            f"Day {minute//1440+1}  {minute//60%24:02}:{minute%60:02}   |   {o['location']}\n"
            f"{c['name']}   HP {c['hp']:.0f}   Stamina {c['stamina']:.1f}   Hunger {c['hunger']:.1f}   Mana {c['mana']:.1f}\n"
            f"Nearby: {', '.join(x['name']+' ('+x['id']+')' for x in nearby) or '(none)'}\n"
            f"Ground: {inv(o['ground'])}\nInventory: {inv(c['inventory'])}"))

    def execute(self, action):
        actor=self.actor.get()
        result=self.world.act(actor,action)
        self.write(f"[{actor}] {action.get('action')}: {result['message']} (+{result['minutes']} min)")
        self.refresh()
        if result["ok"] and result["minutes"] > 0 and self.agent_auto.get():
            self.agent_turn()

    def agent_turn(self):
        if self.agent_busy:
            return
        candidates = [cid for cid in self.world.characters if cid != self.actor.get()]
        if not candidates:
            self.write("No other character available.")
            return
        actor = candidates[0]
        world = self.world
        obs = world.observe(actor)
        snapshot = world.dumps()  # local stale-state guard; never sent to model
        history = list(self.agent_history.get(actor, []))
        try:
            player = OllamaPlayer(self.agent_model.get())
        except ValueError as exc:
            self.agent_status.configure(text=str(exc))
            return
        self.agent_busy = True
        self.agent_button.configure(state="disabled")
        self.agent_started=time.perf_counter()
        self.agent_status.configure(text="Thinking...")
        def work():
            try:
                action = player.decide(obs, history)
                self.agent_queue.put((world, snapshot, actor, action, None, player.metrics))
            except Exception as exc:
                self.agent_queue.put((world, snapshot, actor, None, str(exc), player.metrics))
        threading.Thread(target=work, daemon=True).start()
        self.root.after(100, self.poll_agent)

    def poll_agent(self):
        try:
            world, snapshot, actor, action, error, metrics = self.agent_queue.get_nowait()
        except queue.Empty:
            self.agent_status.configure(text=f"Thinking {time.perf_counter()-self.agent_started:.1f}s")
            self.root.after(100, self.poll_agent)
            return
        self.agent_busy = False
        self.agent_button.configure(state="normal")
        if metrics:
            timing = ", ".join(f"{label}={metrics[key]:.2f}s" for label,key in
                               (("load","load_duration"),("prompt","prompt_eval_duration"),
                                ("generate","eval_duration"),("wall","wall_seconds")) if key in metrics)
            self.write("Developer: " + timing + ", tokens=" + str(metrics.get("prompt_eval_count","?")) +
                       "/" + str(metrics.get("eval_count","?")))
        if error:
            self.agent_status.configure(text="Unavailable")
            self.write("Developer: local model request failed: " + error)
            return
        if self.world is not world or self.world.dumps() != snapshot or self.actor.get() == actor:
            self.agent_status.configure(text="State changed")
            self.write("Developer: stale decision discarded; request another turn.")
            return
        result = self.world.act(actor, action)
        history = self.agent_history.setdefault(actor, [])
        history.append({"action": action, "ok": result["ok"], "message": result["message"]})
        del history[:-6]
        self.agent_status.configure(text="Ready")
        # Developer console is not a multiplayer public event feed.
        self.write(f"[{actor}] {action.get('action')}: {result['message']} (+{result['minutes']} min)")
        self.refresh()

    def action(self, verb):
        a={"action":verb}
        if verb=="move": a["destination"]=self.world.observe(self.actor.get())["destinations"][0]
        if verb in ("gather","pick_up","drop","give"): a["item"]=self.item.get()
        if verb=="give": a["target"]=self.target.get()
        self.execute(a)

    def submit(self):
        try:
            a=parse_command(self.command.get(),self.world.observe(self.actor.get())["destinations"][0])
            self.execute(a)
            self.command.set("")
        except ValueError as exc:
            self.write(f"Invalid command: {exc}")

    def details(self):
        o=self.world.observe(self.actor.get())["self"]
        window=tk.Toplevel(self.root)
        window.title(o["name"]+" - Character details")
        window.geometry("600x650")
        frame=ttk.Frame(window)
        frame.pack(fill="both",expand=True)
        scroll=ttk.Scrollbar(frame)
        scroll.pack(side="right",fill="y")
        text=tk.Text(frame,wrap="none",yscrollcommand=scroll.set)
        text.pack(fill="both",expand=True)
        scroll.configure(command=text.yview)
        text.insert("1.0",json.dumps(o,ensure_ascii=False,indent=2))
        text.configure(state="disabled")

    def reset(self):
        if messagebox.askyesno("New world","Discard current unsaved world?"):
            self.world=new_world()
            self.agent_history.clear()
            self.refresh()
            self.write("New world created.")

    def save(self):
        filename=filedialog.asksaveasfilename(defaultextension=".save.json",filetypes=[("Private save","*.save.json")])
        if filename:
            try:
                Path(filename).write_text(self.world.dumps(),encoding="utf-8")
                self.write("Private save written. Do not publish it.")
            except (OSError,ValueError) as exc: messagebox.showerror("Save failed",str(exc))

    def load(self):
        filename=filedialog.askopenfilename(filetypes=[("Private save","*.save.json"),("JSON","*.json")])
        if filename:
            try:
                candidate=World.loads(Path(filename).read_text(encoding="utf-8"))
                if not candidate.characters: raise ValueError("Save has no characters")
                self.world=candidate
                self.agent_history.clear()
                self.refresh()
                self.write("World loaded.")
            except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc: messagebox.showerror("Load failed",str(exc))

    def build_lab(self, lab):
        ttk.Label(lab,text="Developer-only calculator. No live magic or character state changes.",wraplength=700).pack(anchor="w",pady=(0,10))
        frame=ttk.Frame(lab)
        frame.pack(fill="x")
        defaults=[("Luck",5),("Divine faith",100),("Tested faith",100),("Item bonus",0),("Use frequency",50),("Proficiency",50),("Resolve",50),("Interest",50)]
        self.lab_vars=[]
        for j,(label,default) in enumerate(defaults):
            v=tk.StringVar(value=str(default))
            self.lab_vars.append(v)
            row=j//2; col=(j%2)*2
            ttk.Label(frame,text=label+" (0-100)").grid(row=row,column=col,sticky="w",padx=4,pady=4)
            ttk.Spinbox(frame,from_=0,to=100,textvariable=v,width=9).grid(row=row,column=col+1,sticky="w",padx=4)
        self.price=tk.StringVar(value="3")
        self.hp=tk.StringVar(value="100")
        ttk.Label(frame,text="Seal price ratio (1-5)").grid(row=4,column=0,sticky="w",padx=4,pady=4)
        ttk.Spinbox(frame,from_=1,to=5,increment=.25,textvariable=self.price,width=9).grid(row=4,column=1,sticky="w")
        ttk.Label(frame,text="Maximum HP").grid(row=4,column=2,sticky="w",padx=4)
        ttk.Entry(frame,textvariable=self.hp,width=9).grid(row=4,column=3,sticky="w")
        ttk.Button(lab,text="Calculate",command=self.calculate).pack(anchor="w",pady=10)
        self.lab_result=ttk.Label(lab,font=("Segoe UI",12),justify="left",wraplength=700)
        self.lab_result.pack(anchor="w",pady=8)
        self.calculate()

    def calculate(self):
        try:
            l,f,a,d,u,p,c,i=[float(v.get())/100 for v in self.lab_vars]
            overall,q=miracle_probability(l,f,a,d)
            faith_bonus, adversity_multiplier=faith_components(f,a)
            peak=miracle_peak(l,u,p,c,i)
            amp=seal_amplification(self.price.get())
            hp=seal_integrity(self.hp.get(),self.price.get())
            self.lab_result.configure(text=f"Extreme miracle R>50 (overall): {overall:.3%}\nLow-luck conditional area: {q:.3%}\nFaith base potential: {faith_bonus:.2%}\nAdversity multiplier: {adversity_multiplier:.6f}x\nCombined divine potential: {faith_bonus*adversity_multiplier:.2%}\nConditional mode: {peak:.2f}x\n\nSeal multiplier: {amp:.3f}x\nMaximum HP after illustrative persistent cost: {hp:.2f}\nDivinity / Seal opposing effects: 3x (once)")
        except ValueError as exc: self.lab_result.configure(text=f"Invalid input: {exc}")


def main():
    root=tk.Tk()
    GameApp(root)
    root.mainloop()


if __name__=="__main__":
    main()
