"""Bounded attention over persistent, private fictional character experiences."""
import math
import re
from copy import deepcopy

def new_mind():
    return {"focus":"","intent":"","goal":"","expected":"","memories":[]}

def words(text):
    return set(re.findall(r"[a-z0-9_]+|[\u3400-\u9fff]",str(text).lower()))

def remember(mind, minute, action, result, other="", perspective="self"):
    verb=action.get("action","")
    if verb in ("observe","inspect") and result["ok"]:
        return
    salience=0.8 if verb in ("give","talk") and result["ok"] else (0.45 if not result["ok"] else 0.2)
    memory={"id":len(mind["memories"])+1,"minute":minute,"verb":verb,
            "other":other,"perspective":perspective,"ok":result["ok"],
            "item":result.get("object_label") or action.get("item",""),
            "destination":action.get("destination",""),
            "speech":action.get("text","") if verb=="talk" and result["ok"] else "",
            "outcome":result["message"],"salience":salience}
    mind["memories"].append(memory)

def attention(mind, observation, limit=4):
    """Retrieve a few relevant experiences, not the entire life history."""
    cues=words([observation["location"],observation["self"].get("goals",[]),
                observation["self"].get("interests",{}),observation.get("nearby",[]),
                mind["focus"],mind["goal"]])
    now=observation["minute"]
    def rank(m):
        age=max(0,now-m["minute"])
        relevance=len(cues & words([m["other"],m["item"],m["destination"],m["speech"],m["verb"]]))
        return m["salience"]+0.35*math.exp(-age/720)+0.12*min(relevance,5)
    selected=sorted(mind["memories"],key=lambda m:(rank(m),m["id"]),reverse=True)[:limit]
    return {**{k:mind[k] for k in ("focus","intent","goal","expected")},
            "recalled":deepcopy(selected)}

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
    memories=mind.get("memories")
    if not isinstance(memories,list): raise ValueError("Invalid memories")
    for i,m in enumerate(memories,1):
        if not isinstance(m,dict) or m.get("id")!=i or type(m.get("minute")) is not int or m["minute"]<0:
            raise ValueError("Invalid memory identity")
        if any(not isinstance(m.get(k),str) for k in ("verb","other","perspective","item","destination","speech","outcome")) or type(m.get("ok")) is not bool:
            raise ValueError("Invalid memory fields")
        if type(m.get("salience")) not in (int,float) or not 0<=m["salience"]<=1:
            raise ValueError("Invalid memory salience")
    return deepcopy(mind)
