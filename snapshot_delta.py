"""Negotiated top-level delta, periodic keyframes; old clients keep full snapshots."""
from copy import deepcopy
class Stream:
    def __init__(self):self.previous=None;self.serial=0
    def reset(self):self.previous=None
    def encode(self,snapshot):
        self.serial+=1
        prior=self.previous;seq=self.serial
        full=prior is None or seq%30==0 or prior.get("scenario")!=snapshot.get("scenario") or prior.get("lobby")!=snapshot.get("lobby") or snapshot.get("tick",0)<prior.get("tick",0)
        self.previous=deepcopy(snapshot)
        if full:return {"wire":"full","serial":seq,"data":snapshot}
        return {"wire":"delta","serial":seq,"base":seq-1,"set":{k:v for k,v in snapshot.items() if k not in prior or prior[k]!=v},"remove":[k for k in prior if k not in snapshot]}
def apply(previous,serial,frame):
    if frame["wire"]=="full":return deepcopy(frame["data"]),frame["serial"]
    if previous is None or frame["base"]!=serial:raise ValueError("delta base mismatch")
    data=deepcopy(previous)
    for k in frame["remove"]:data.pop(k,None)
    data.update(deepcopy(frame["set"]))
    return data,frame["serial"]
