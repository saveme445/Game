"""Bounded attention over persistent, private fictional character experiences."""
import math
import re
from copy import deepcopy
from behavior import profile

def new_mind():
    return {"focus":"","intent":"","goal":"","expected":"","past_orientation":0.5,"promise_reliability":0.5,"behavior":profile(),"memories":[],"received_ack":0}

def words(text):
    return set(re.findall(r"[a-z0-9_]+|[\u3400-\u9fff]",str(text).lower()))

def remember(mind, minute, action, result, other="", perspective="self"):
    verb=action.get("action","")
    if verb in ("observe","inspect") and result["ok"]:
        return
    salience=0.95 if verb in ("seize_food","attack","manor_punish") and result["ok"] else 0.8 if verb in ("give","talk","promise","manor_demand") and result["ok"] else (0.45 if not result["ok"] else 0.2)
    memory={"id":len(mind["memories"])+1,"minute":minute,"verb":verb,
            "other":other,"perspective":perspective,"ok":result["ok"],
            "item":result.get("object_label") or action.get("item",""),
            "destination":action.get("destination",""),
            "speech":action.get("text","") if verb in ("talk","promise","manor_demand") and result["ok"] else "",
            "outcome":result["message"],"salience":salience}
    if verb=="promise" and result["ok"]:
        memory["due_minute"]=minute+1440
    mind["memories"].append(memory)

def received_events(mind,limit=4):
    """FIFO direct interactions, independent of salience-based recall."""
    rows=[m for m in mind["memories"][mind.get("received_ack",0):] if m["perspective"]=="received"]
    return {"events":deepcopy(rows[:limit]),"remaining":max(0,len(rows)-limit)}

def acknowledge_received(mind,ids):
    expected=[m["id"] for m in received_events(mind)["events"]]
    if list(ids)!=expected[:len(ids)]: raise ValueError("Invalid received event acknowledgement")
    if ids: mind["received_ack"]=ids[-1]

def attention(mind, observation, limit=4):
    """Retrieve a few relevant experiences, not the entire life history."""
    cues=words([observation["location"],observation["self"].get("goals",[]),
                observation["self"].get("interests",{}),observation.get("nearby",[]),
                mind["focus"],mind["goal"]])
    now=observation["minute"]
    own=observation["self"]
    nostalgia=mind.get("past_orientation",0.5)
    hunger=max(0,min(1,own.get("hunger",0)/100))
    fatigue=max(0,min(1,1-own.get("stamina",100)/max(1,50+own.get("attributes",{}).get("END",50))))
    needs=[{"kind":"hunger","priority":round(1.5*hunger,3),"value":own.get("hunger",0)},
           {"kind":"fatigue","priority":round(1.3*fatigue,3),"value":own.get("stamina",100)}]
    hp=max(0,min(100,own.get("hp",100)))
    needs.append({"kind":"survival","priority":round(3*(1-hp/100)**2+2*max(0,hunger-.8),3),"value":hp})
    if "daily" in observation:
        sleep=observation["daily"]["sleep_pressure"]
        needs.append({"kind":"sleep","priority":round(1.6*sleep/100,3),"value":sleep})
        if sleep>=40: cues.update(("bed","sleep","睡","床"))
    needs.sort(key=lambda x:x["priority"],reverse=True)
    if hunger>=0.3: cues.update(("food","eat","飢","餓","食","物"))
    if fatigue>=0.3: cues.update(("rest","bed","休","息"))
    def rank(m):
        age=max(0,now-m["minute"])
        relevance=len(cues & words([m["other"],m["item"],m["destination"],m["speech"],m["verb"]]))
        lifetime=1440*(1+30*m["salience"])*(1+99*nostalgia**2)
        retention=0.05+0.95*math.exp(-age/lifetime)
        same_day=0.18 if m["minute"]//1440==now//1440 else 0
        due=m.get("due_minute")
        reliability=mind.get("promise_reliability",0.5)
        deadline=0.0 if due is None or not m["minute"]<=now<=due else (0.1+0.9*reliability)*(0.65+0.35*(1-(due-now)/1440))
        return m["salience"]*retention+0.35*math.exp(-age/720)+0.12*min(relevance,5)+same_day+deadline
    selected=sorted(mind["memories"],key=lambda m:(rank(m),m["id"]),reverse=True)[:limit]
    recalled=[{**deepcopy(m),"priority":round(rank(m),3)} for m in selected]
    return {**{k:mind[k] for k in ("focus","intent","goal","expected")},
            "recalled":recalled,"current_needs":needs,"behavior":{k:v for k,v in mind.get("behavior",profile()).items() if k!="recent_speech"}}

def update_mind(mind, declaration, recalled_ids):
    for key in ("focus","intent","goal","expected"):
        mind[key]=declaration[key]
    marked=declaration.get("important_memory",0)
    if type(marked) is int and marked in recalled_ids:
        for m in mind["memories"]:
            if m["id"]==marked:
                m["salience"]=min(1.0,m["salience"]+0.1)
                break

def validate_mind(mind):
    if not isinstance(mind,dict) or any(not isinstance(mind.get(k),str) or len(mind[k])>240 for k in ("focus","intent","goal","expected")):
        raise ValueError("Invalid mind state")
    mind=deepcopy(mind)
    mind.setdefault("past_orientation",0.5)
    mind.setdefault("promise_reliability",0.5)
    mind.setdefault("behavior",profile())
    if type(mind["promise_reliability"]) not in (int,float) or not 0<=mind["promise_reliability"]<=1: raise ValueError("Invalid promise reliability")
    if type(mind["past_orientation"]) not in (float,int) or not 0<=mind["past_orientation"]<=1: raise ValueError("Invalid past orientation")
    mind.setdefault("received_ack",0)
    memories=mind.get("memories")
    if not isinstance(memories,list): raise ValueError("Invalid memories")
    if type(mind["received_ack"]) is not int or not 0<=mind["received_ack"]<=len(memories): raise ValueError("Invalid event cursor")
    for i,m in enumerate(memories,1):
        if not isinstance(m,dict) or m.get("id")!=i or type(m.get("minute")) is not int or m["minute"]<0:
            raise ValueError("Invalid memory identity")
        if any(not isinstance(m.get(k),str) for k in ("verb","other","perspective","item","destination","speech","outcome")) or type(m.get("ok")) is not bool:
            raise ValueError("Invalid memory fields")
        if "due_minute" in m and (type(m["due_minute"]) is not int or m["due_minute"]!=m["minute"]+1440): raise ValueError("Invalid memory deadline")
        if type(m.get("salience")) not in (int,float) or not 0<=m["salience"]<=1:
            raise ValueError("Invalid memory salience")
    return deepcopy(mind)
