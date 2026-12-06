"""Fictional behavior evidence; traits emerge gradually, not from one model error."""
def profile():
    return {"food_preoccupation":0.0,"repetition":0.0,"careless_execution":0.0,
            "unsupported_offers":0.0,"body_mass_index":100.0,"recent_speech":[],
            "events":0}

def evolve(world,actor,action,outcome,declaration,before):
    mind=world.minds[actor]
    p=mind.setdefault("behavior",profile())
    c=world.characters[actor]
    verb=action["action"]
    p["events"]+=1
    # Recent habits are smoothed; a single error is weak evidence.
    intent=(declaration or {}).get("intent","").lower()
    food_focus=verb=="eat" or any(t in intent for t in ("eat","food","meal","食物","吃飯"))
    p["food_preoccupation"]=round(.97*p["food_preoccupation"]+3*int(food_focus),4)
    if verb=="eat" and outcome["ok"]:
        surplus=max(0,30-before["hunger"])/30
        p["body_mass_index"]=round(min(160,p["body_mass_index"]+.15*surplus),4)
    if world.survival and before["hunger"]>=80 and outcome["minutes"]:
        p["body_mass_index"]=round(max(60,p["body_mass_index"]-.001*outcome["minutes"]),4)
    mismatch=verb=="gather" and "food" in intent and outcome["ok"] and outcome.get("object_label") in ("木材","石頭")
    p["careless_execution"]=round(.97*p["careless_execution"]+3*int(mismatch),4)
    if mismatch and p["careless_execution"]>=8:
        c.conditioning["JDG"]=max(.5,c.conditioning["JDG"]-.002)
    if verb not in ("talk","promise") or not outcome["ok"]:
        return
    speech=action["text"].strip().casefold()
    target=action["target"]
    key=[target,speech]
    repeated=key in p["recent_speech"]
    p["repetition"]=round(.9*p["repetition"]+10*int(repeated),4)
    p["recent_speech"]=(p["recent_speech"]+[key])[-8:]
    # Narrow, observable factual inconsistency; not a determination of deliberate deception.
    unsupported=before["food"]==0 and any(t in speech for t in ("i have some food","i have food","我有食物","我有一些食物"))
    p["unsupported_offers"]=round(.9*p["unsupported_offers"]+10*int(unsupported),4)
    if repeated:
        rel=world.bonds.setdefault(target,{}).setdefault(actor,{"affinity":0.0,"trust":0.0,"gifts":0,"roles":[]})
        tolerance=world.characters[target].personality["agreeableness"]/100
        rel["affinity"]=max(-100,rel["affinity"]-(1-tolerance)*.5)
    # Never reveal private inventory or private intent to witnesses.
    # Intentional dishonesty and actual competence require more evidence.
