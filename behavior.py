"""Fictional behavior evidence; traits emerge gradually, not from one model error."""
def profile():
    return {"food_preoccupation":0.0,"repetition":0.0,"careless_execution":0.0,
            "unsupported_offers":0.0,"body_mass_index":100.0,"recent_speech":[],
            "events":0,"idle_habit":0.0,"eating_habit":0.0}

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
    idle=verb in ("rest","wait") and before.get("stamina",0)>=.95*c.max_stamina and before["hunger"]<60
    p["idle_habit"]=round(.97*p.get("idle_habit",0)+3*int(idle),4)
    overeating=verb=="eat" and outcome["ok"] and before["hunger"]<15
    p["eating_habit"]=round(.97*p.get("eating_habit",0)+3*int(overeating),4)
    if idle and p["idle_habit"]>=15:
        c.personality["ambition"]=max(0,c.personality["ambition"]-.05)
    if verb=="eat" and outcome["ok"]:
        surplus=max(0,30-before["hunger"])/30
        p["body_mass_index"]=round(min(160,p["body_mass_index"]+.15*surplus),4)
    if world.survival and before["hunger"]>=80 and outcome["minutes"]:
        p["body_mass_index"]=round(max(60,p["body_mass_index"]-.001*outcome["minutes"]),4)
    mismatch=verb=="gather" and "food" in intent and outcome["ok"] and outcome.get("object_label") in ("木材","石頭")
    p["careless_execution"]=round(.97*p["careless_execution"]+3*int(mismatch),4)
    if mismatch and p["careless_execution"]>=8:
        c.conditioning["JDG"]=max(.5,c.conditioning["JDG"]-.002)
        c.personality["conscientiousness"]=max(0,c.personality["conscientiousness"]-.05)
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
    if unsupported and p["unsupported_offers"]>=20 and any(t in intent for t in ("deceive","trick","mislead","欺騙","愚弄")):
        c.personality["honesty"]=max(0,c.personality["honesty"]-.1)
    if repeated:
        rel=world.bonds.setdefault(target,{}).setdefault(actor,{"affinity":0.0,"trust":0.0,"gifts":0,"roles":[]})
        tolerance=world.characters[target].personality["agreeableness"]/100
        rel["affinity"]=max(-100,rel["affinity"]-(1-tolerance)*.5)
    # Never reveal private inventory or private intent to witnesses.
    # Intentional dishonesty and actual competence require more evidence.
