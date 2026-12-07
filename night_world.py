"""Seeded nightly regional transformations; no hidden lore exposed."""
import hashlib
import random
from game import WILD,HOME
from daily_life import DAY
from skill_model import practice_gain
import manor

KINDS=("lava","ice","swamp")
NAMES={"lava":"熔岩地裂","ice":"寒冰迷霧","swamp":"劇毒沼澤"}
COLORS={"lava":("#54332e","#d96b37"),"ice":("#526d82","#b8dce2"),"swamp":("#394b38","#80994b")}
DURATION=14*DAY

def state(w):
    return (w.settlement or {}).get("night_world")

def enable(w):
    if state(w) is not None: return
    # Derived once from the existing seeded world, never expose private luck.
    seed=int.from_bytes(hashlib.sha256(w.dumps().encode()).digest()[:8],"big")
    w.settlement["night_world"]={"seed":seed,"started":w.minute,"seen":{},"ending":None,"knowledge":{cid:[] for cid in w.characters}}
    for cid in ("b","e"):
        if cid in w.characters: state(w)["knowledge"][cid]=["night_signs","safe_routes"]
    update(w)

def night_index(minute):
    day,h=divmod(minute,DAY)
    return day if h>=1200 else day-1 if h<300 else None

def form(w,minute=None):
    s=state(w)
    if not s: return None
    n=night_index(w.minute if minute is None else minute)
    if n is None or n<0: return None
    # Shuffled three-night blocks: every form occurs, no reroll on reload.
    order=list(KINDS)
    random.Random(s["seed"]+n//3).shuffle(order)
    return order[n%3]

def tiles(w):
    f=form(w)
    if not f: return set()
    n=night_index(w.minute)
    rng=random.Random(state(w)["seed"]+n*997+31)
    # Reserve the entire southern escape corridor; do not seal the exit.
    return {(x,y) for x in range(1,29) for y in range(1,14) if rng.random()<.16}

def view(w,cid):
    s=state(w)
    if not s: return None
    c=w.characters[cid]; f=form(w)
    # No remote omniscience; residents know the ward and recurring danger.
    return {"protected":c.location!=WILD,"form":f if c.location==WILD else None,
            "night":f is not None,"knowledge":list(s["knowledge"][cid]),
            "warning":"The church ward protects the village. Outside changes after 20:00; return before exposure becomes dangerous.",
            "teachers":[p for p in w.characters if p!=cid and w.characters[p].hp>0 and w.characters[p].location==c.location and w.current_activity(p)=="awake" and set(s["knowledge"][p])-set(s["knowledge"][cid])]}

def exposure(w,start,end):
    s=state(w)
    if not s: return
    # Split at boundaries in MapWorld; this segment has one form.
    f=form(w,start)
    if not f: return
    hours=(end-start)/60
    for cid,c in w.characters.items():
        if c.hp<=0 or c.location!=WILD: continue
        resist=max(.2,(1-.006*c.effective("CON"))*(1-.004*c.skills.get("night_survival",0)))
        if f=="ice":
            c.stamina=max(0,c.stamina-10*hours*resist)
            if c.stamina==0: c.hp=max(0,c.hp-2*hours*resist)
        else:
            c.hp=max(0,c.hp-(5 if f=="lava" else 3.5)*hours*resist)
        if f not in s["seen"].get(cid,[]):
            s["seen"].setdefault(cid,[]).append(f)
            w.life_events.append({"type":"night_seen","actor":cid,"minute":start,"form":f})
def update(w):
    s=state(w)
    if not s: return
    m=manor.state(w); c=w.characters[m["tenant"]]
    if s["ending"] is None:
        if c.hp<=0: s["ending"]="dead"
        elif w.minute-s["started"]>=DURATION: s["ending"]="survived"
        if s["ending"]: manor.log(w,"chapter14_end","十四天篇章結束："+("你活過了十四天。" if s["ending"]=="survived" else "你的人生在異變世界中結束。"))
def perform(w,cid,a):
    v=a.get("action")
    if v not in ("learn_night","study_night"): return None
    s=state(w); c=w.characters[cid]
    def r(ok,msg,minutes=0): return {"ok":ok,"message":msg,"minutes":minutes}
    if not s: return r(False,"No night knowledge")
    if v=="learn_night":
        target=a.get("target")
        if target not in view(w,cid)["teachers"]: return r(False,"Teacher unavailable")
        k=next(k for k in s["knowledge"][target] if k not in s["knowledge"][cid])
        s["knowledge"][cid].append(k)
        w.life_events.append({"type":"knowledge","actor":cid,"teacher":target,"concept":k,"minute":w.minute})
        return r(True,"Learned "+k,15)
    if not s["knowledge"][cid] or c.stamina<3: return r(False,"Need knowledge and stamina")
    # One study per 30 game minutes; actual clock cannot be bypassed by clicking.
    last=next((e["minute"] for e in reversed(w.life_events) if e.get("type")=="night_study" and e.get("actor")==cid),-30)
    if w.minute-last<30: return r(False,"Study cooldown")
    c.stamina-=3
    draw=random.Random(s["seed"]+w.minute+sum(map(ord,cid))).random()
    c.skills["night_survival"]=min(100,c.skills.get("night_survival",0)+practice_gain(c,"night_survival",30,outcome_draw=draw))
    w.life_events.append({"type":"night_study","actor":cid,"minute":w.minute})
    return r(True,"Night survival practiced",30)
def validate(w,s):
    if set(s)!={"seed","started","seen","ending","knowledge"} or type(s["seed"]) is not int or type(s["started"]) is not int or not 0<=s["started"]<=w.minute: raise ValueError("Invalid night state")
    if s["ending"] not in (None,"dead","survived") or set(s["knowledge"])!=set(w.characters): raise ValueError("Invalid chapter state")
    for cid,ks in s["knowledge"].items():
        if not isinstance(ks,list) or len(set(ks))!=len(ks) or any(k not in ("night_signs","safe_routes") for k in ks): raise ValueError("Invalid knowledge")
    for cid,fs in s["seen"].items():
        if cid not in w.characters or not isinstance(fs,list) or len(set(fs))!=len(fs) or any(f not in KINDS for f in fs): raise ValueError("Invalid encounters")
