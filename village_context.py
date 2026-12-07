"""Known local geography and goal-sensitive affordance ranking.
Suggestions are not actions, and never use private luck or other actors' inventory.
"""
from collections import deque
from game import HOME,WILD,ROOMS,LODGE

LIVING,KITCHEN,BATH,BED=ROOMS
ROUTES={HOME:(WILD,LIVING),WILD:(HOME,),LIVING:(HOME,KITCHEN,BATH,BED),
        KITCHEN:(LIVING,),BATH:(LIVING,),BED:(LIVING,),LODGE:(HOME,)}
NAMES={HOME:"house exterior and farm",WILD:"wilderness: wood, stones, wild food and exploration",
       LIVING:"living room: sofa",KITCHEN:"kitchen",BATH:"bathroom",BED:"bedroom: beds",LODGE:"residents lodging: beds"}

def route(start,destination):
    if start not in ROUTES or destination not in ROUTES: return []
    queue=deque([(start,[])])
    seen={start}
    while queue:
        p,path=queue.popleft()
        if p==destination: return path
        for n in ROUTES[p]+((LODGE,) if p==HOME else ()):
            if n not in seen:
                seen.add(n); queue.append((n,path+[n]))
    return []

def context(obs):
    c=obs["self"]; loc=obs["location"]; daily=obs.get("daily",{})
    food=c["inventory"].get("food",0)
    sleep=daily.get("sleep_pressure",0)
    goals=" ".join([*c.get("goals",[]),*c.get("interests",{})]).lower()
    interests=c.get("interests",{})
    wishes=[]
    def wish(dest,why,weight):
        path=route(loc,dest)
        wishes.append({"place":dest,"reason":why,"weight":round(weight,2),
                       "next_step":path[0] if path else None})
    sleep_dest=obs.get("economy",{}).get("sleep_destination",BED)
    if sleep>=45:
        wish(sleep_dest,"bed sleep to relieve sleep pressure",sleep/100*2)
    if any(k in goals for k in ("wood","stone","explor","walking","gathering")):
        # Familiar village geography, not knowledge of current distant stocks.
        wish(WILD,"pursue own interests in walking, resources or exploration",
             max((v for k,v in interests.items() if any(x in k.lower() for x in ("wood","stone","explor","walking","gathering"))),default=30)/100)
    if "rest" in goals:
        wish(LODGE if sleep_dest==LODGE else LIVING,"rest indoors or spend leisure time",.55)
    if food<=1:
        wish(HOME,"check the shared farm when food reserves are low",.8)
        wish(WILD,"look for wild food; availability unknown until arrival",.65)
    return {"known_destinations":[{"id":p,"description":NAMES[p]} for p in obs["destinations"]],
            "possible_purposes":sorted(wishes,key=lambda x:-x["weight"]),
            "own_food_portions":food,"sleep_pressure":round(sleep,1),
            "note":"These are possibilities, not commands. Choose according to personality and current goals."}

def ranked_choices(obs,choices):
    if "daily" not in obs: return choices
    ctx=context(obs); own=obs["self"]; sleep=ctx["sleep_pressure"]; food=ctx["own_food_portions"]
    words=" ".join([*own.get("interests",{}),*own.get("goals",[])]).lower()
    def score(entry):
        a=entry["action"]; v=a["action"]
        if v=="eat": return own["hunger"]/35 if own["hunger"]>=15 else -.3
        if v=="sleep": return sleep/25
        if v in ("attack","guard") and obs.get("economy",{}).get("threat"): return 2.5
        if v=="sow": return .9 if food<15 else .25
        if v=="pay_tax": return .75
        if v=="move": return max((p["weight"] for p in ctx["possible_purposes"] if p["next_step"]==a["destination"]),default=.1)
        if v=="gather":
            k=entry.get("object_kind","")
            return .9 if k and k in words else .3 if k=="food" and food<=2 else .05
        if v=="farm": return -.6 if food>=3 else .2
        if v=="harvest": return .1 if food>=3 else .6
        if v in ("rest","use"): return max(0,1-own["stamina"]/max(1,50+own["attributes"].get("END",50)))+.3*("rest" in words)-sleep/100
        if v in ("talk","give","promise"): return .35 if "help" in words else .15
        return 0
    # Keep all affordances. Ranking reduces first-option bias towards clearing farms.
    return sorted(choices,key=score,reverse=True)
