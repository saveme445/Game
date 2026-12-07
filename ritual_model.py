"""Independent spatial ritual proof of concept. No world effect or GUI yet."""
from dataclasses import dataclass,field
from math import sin,cos,pi

@dataclass
class Ritual:
    center: tuple
    radius: int
    width: int
    height: int
    spells: tuple
    node_ticks: int=5
    final_ticks: int=12
    completed: dict=field(default_factory=dict,init=False)
    pending: tuple|None=field(default=None,init=False)
    finished: bool=field(default=False,init=False)
    spent: dict=field(default_factory=lambda:{"mana":0,"stamina":0,"material":0},init=False)
    def __post_init__(self):
        if len(self.spells)!=12 or self.radius<3 or min(self.node_ticks,self.final_ticks)<1:raise ValueError("invalid ritual")
        x,y=self.center
        self.nodes=tuple((x+round(self.radius*sin(2*pi*i/12)),y-round(self.radius*cos(2*pi*i/12))) for i in range(12))
        if len(set(self.nodes))!=12 or not all(0<=a<self.width and 0<=b<self.height for a,b in (*self.nodes,self.center)):raise ValueError("circle does not fit")
    def start(self,slot,position,tick,resources,known,blocked=()):
        if self.finished or self.pending is not None or type(slot) is not int or not 0<=slot<=12:return False
        final=slot==12
        target=self.center if final else self.nodes[slot]
        if tuple(position)!=target or target in blocked or slot in self.completed:return False
        if final and (len(self.completed)!=12 or any(p in blocked for p in self.nodes)):return False
        if not final and self.spells[slot] not in known:return False
        cost={"mana":6 if final else 2,"stamina":5 if final else 2,"material":2 if final else 1}
        if any(resources.get(k,0)<v for k,v in cost.items()):return False
        for k,v in cost.items():resources[k]-=v;self.spent[k]+=v
        self.pending=(slot,tick+(self.final_ticks if final else self.node_ticks),target)
        return True
    def update(self,position,tick,blocked=(),interrupted=False):
        if self.pending is None:return False
        slot,due,target=self.pending
        if interrupted or tuple(position)!=target or target in blocked or (slot==12 and (len(self.completed)!=12 or any(p in blocked for p in self.nodes))):
            self.pending=None;return False
        if tick<due:return False
        self.pending=None
        if slot==12:self.finished=True
        else:self.completed[slot]=tick
        return True
    def destroy(self,slot):
        if self.finished:return False
        return self.completed.pop(slot,None) is not None
