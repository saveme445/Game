"""Reference behavior tree with persistent actor-local blackboard and bounded position query.
No proprietary game code; all tasks consume only the shared percept.
"""
from dataclasses import dataclass,field
import lab_observer as old
import classic_tactics
import arena_grid as grid
RUNNING="running";SUCCESS="success";FAILURE="failure"
@dataclass
class Board:
    state:str="idle"
    target:tuple|None=None
    since:int=0
    transitions:int=0
    visits:dict=field(default_factory=dict)
    def enter(self,state,tick):
        if self.state!=state:self.state=state;self.since=tick;self.transitions+=1
        self.visits[state]=self.visits.get(state,0)+1
class Selector:
    def __init__(self,*children):self.children=children
    def run(self,v,b):
        for child in self.children:
            status,plan=child.run(v,b)
            if status!=FAILURE:return status,plan
        return FAILURE,None
class Sequence:
    def __init__(self,*children):self.children=children
    def run(self,v,b):
        plan=None
        for child in self.children:
            status,plan=child.run(v,b)
            if status!=SUCCESS:return status,plan
        return SUCCESS,plan
class Condition:
    def __init__(self,fn):self.fn=fn
    def run(self,v,b):return (SUCCESS if self.fn(v,b) else FAILURE),None
class Task:
    def __init__(self,name,fn):self.name=name;self.fn=fn
    def run(self,v,b):
        plan=self.fn(v,b)
        if plan is None:return FAILURE,None
        b.enter(self.name,v["tick"]);return RUNNING,plan

def stop():return {"operation":[{"action":"move_intent","direction":[0,0]}],"combat":[],"magic":[]}
def hero(v):return next((x for x in v["people"] if x["id"]==v["actor"]),None)
def position(v):return tuple(hero(v)["tile"])
def targets(v):
    a=[tuple(x["tile"]) for x in v["people"] if x["hostile"] and x["hp"]>0]
    if v.get("beast") is not None and v["beast_hp"]>0:a.append(tuple(v["beast"]))
    return a
def danger(v):
    cells=set()
    for r in v.get("attack_preview",[]):
        if r["actor"]!=v["actor"] and r["due"]-v["tick"]<=3:cells.update(map(tuple,r["cells"]))
    r=v.get("swing")
    if r and r["due"]-v["tick"]<=3:cells.update(map(tuple,r["cells"]))
    return cells
def choose_cell(v,b,retreat=False):
    p=position(v);q=b.target
    if q is None:return None
    blocked=set(map(tuple,v["terrain"]))|{tuple(x["tile"]) for x in v["people"] if x["id"]!=v["actor"]}|{q}
    size=tuple(v["arena_size"]);hazard=danger(v)
    candidates=[(p[0]+dx,p[1]+dy) for dx,dy in grid.DIRS]
    candidates=[n for n in candidates if grid.legal(n,blocked,size) and n not in hazard]
    if not candidates:return None
    # Bounded local environment query; score safety and range independently.
    n=max(candidates,key=lambda n:((grid.distance(n,q) if retreat else -grid.distance(n,q)),int(old.aligned(n,q)),min(n[0],n[1],size[0]-1-n[0],size[1]-1-n[1])))
    return [n[0]-p[0],n[1]-p[1]]
def escape(v,b):
    if position(v) not in danger(v):return None
    step=choose_cell(v,b,True)
    if not step:return classic_tactics.plan(v,v["_style"])
    a=stop();a["operation"][0]["direction"]=step
    if v["stage"].startswith("可行動") and v["stamina"]>=4:a["combat"]=[{"action":"hunt_evade","direction":step}]
    return a,"BT：緊急防禦"
def search(v,b):
    if targets(v):return None
    if v.get("range_v2"):
        import duel_field
        return duel_field.search(v)
    return stop(),"BT：搜索"
def recovery(v,b):
    if not hero(v).get("pending") and not v.get("cast") and v["stage"].startswith("可行動"):return None
    return classic_tactics.plan(v,v["_style"])
def engage(v,b):
    lanes,note=classic_tactics.plan(v,v["_style"])
    if lanes["combat"] or lanes["magic"]:return lanes,note
    return None
def relocate(v,b):
    lanes,note=classic_tactics.plan(v,v["_style"])
    return lanes,note
TREE=Selector(Task("search",search),Task("defend",escape),Task("commitment",recovery),
              Sequence(Condition(lambda v,b:b.target is not None),Task("engage",engage)),Task("position",relocate))
def plan(v,style,b):
    if not hero(v) or v["hp"]<=0:return stop(),"BT：結束"
    choices=targets(v)
    b.target=min(choices,key=lambda p:grid.distance(position(v),p)) if choices else None
    view=dict(v,_style=style)
    status,result=TREE.run(view,b)
    return result if result else (stop(),"BT：待命")
