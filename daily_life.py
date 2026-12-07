"""Daily needs and activity duration in shared game minutes."""
import math
DAY=1440
GROW_MINUTES=5*DAY
def phase(minute):
    h=minute%DAY//60
    return "黎明" if 5<=h<7 else "白天" if 7<=h<18 else "黃昏" if 18<=h<20 else "夜晚"
def new_state():
    return {"sleep_pressure":10.0,"activity":"awake","until":0,"object_id":None}
def active(state,minute):
    return state["activity"] if state["until"]>minute else "awake"
def interrupt(state,minute):
    state.update(activity="awake",until=minute,object_id=None)
def validate(s):
    if not isinstance(s,dict) or set(s)!=set(new_state()): raise ValueError("Invalid daily state")
    if type(s["sleep_pressure"]) not in (int,float) or not math.isfinite(s["sleep_pressure"]) or not 0<=s["sleep_pressure"]<=100: raise ValueError("Invalid sleep pressure")
    if s["activity"] not in ("awake","sleep","relax","labor") or type(s["until"]) is not int or s["until"]<0: raise ValueError("Invalid activity")
    if s["object_id"] is not None and not isinstance(s["object_id"],str): raise ValueError("Invalid furniture")
    return dict(s)
def advance(c,state,start,end):
    dt=end-start
    kind=active(state,start)
    duration=max(0,min(end,state["until"])-start) if kind!="awake" else 0
    slept=duration if kind=="sleep" else 0
    relaxed=duration if kind=="relax" else 0
    state["sleep_pressure"]=max(0,min(100,state["sleep_pressure"]-slept/4.8))
    state["sleep_pressure"]=min(100,state["sleep_pressure"]+(dt-slept)/9.6)
    c.stamina=min(c.max_stamina,max(0,c.stamina+slept/12+relaxed/3-(dt-slept-relaxed)*max(0,state["sleep_pressure"]-80)/1200))
    c.boredom=max(0,min(100,c.boredom+(dt-slept-relaxed)/36-relaxed/3))
    c.stress=max(0,min(100,c.stress+(dt-slept)*max(0,state["sleep_pressure"]-80)/4800-relaxed/6-slept/24))
    if c.hunger<40: c.hp=min(100,c.hp+slept/240+relaxed/60)
    if state["until"]<=end: interrupt(state,end)


def time_label(minute):
    return f"第 {minute//DAY+1} 天  {minute//60%24:02}:{minute%60:02}  ·  {phase(minute)}"

def lighting(minute):
    """Smooth day/night color multipliers for the outdoor map."""
    h=minute%DAY/60
    # Full daylight 07:00–18:00; transition rather than instant palette change.
    daylight=max(0,min(1,(h-5)/2,(20-h)/2))
    return (.38+.62*daylight,.46+.54*daylight,.66+.34*daylight)

def tint(color,minute):
    if not color or not color.startswith("#") or len(color)!=7: return color
    return "#"+"".join(f"{round(int(color[i:i+2],16)*f):02x}" for i,f in zip((1,3,5),lighting(minute)))

def elapsed_minutes(seconds,speed):
    if speed not in (1,3,6,60): raise ValueError("Invalid clock speed")
    return min(5,max(0,int(seconds)))*speed
