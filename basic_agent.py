"""Explicitly non-LLM fallback for low-end Windows playtests."""
from agent import grounded_choices
from village_context import context

def reply(obs,speaker,text):
    m=obs.get("manor") or {}
    own=obs["self"]; activity=obs.get("daily",{}).get("activity")
    if activity=="sleep": line="……"
    elif any(x in text for x in ("滾","幹","白癡","笨蛋")): line="你何必這樣說話？"
    elif m.get("role")=="steward" and any(x in text for x in ("勞役","工作","拒絕","領主","稅")):
        line="今日十八點前服兩小時勞役；地租與糧稅另計。要不要做，由你決定。"
    elif any(x in text for x in ("餓","食物","糧","幫")):
        line="村中有農田與種子商店，荒野也有採集物。"
    elif any(x in text for x in ("誰","名字","你好","哈囉")): line="我是 "+own["name"]+"。你好。"
    elif any(x in text for x in ("睡","累","休息")): line="累了就去找床鋪；休息也能恢復體力。"
    else: line="我沒太聽懂，你可以說清楚一些嗎？"
    return {"reply":line,"reason":"Basic rule-based mode, not generative AI"}

def decide(obs,history=()):
    choices=grounded_choices(obs)
    own=obs["self"]; daily=obs.get("daily",{}); econ=obs.get("economy",{})
    def pick(verb,predicate=lambda a:True):
        return next((c["action"].copy() for c in choices if c["action"]["action"]==verb and predicate(c["action"])),None)
    a=None
    h=obs.get("hunt",{})
    if h.get("incoming") or h.get("pursued"): a=pick("hunt_evade") or pick("guard")
    if not a and own["hunger"]>=30:
        local_food={o["id"] for o in obs.get("storage",{}).get("local_stored",[]) if o["kind"]=="food"}
        a=pick("eat") or pick("withdraw_item",lambda a:a["object_id"] in local_food) or pick("buy",lambda a:a.get("item")=="food")
    if not a and daily.get("sleep_pressure",0)>=65:
        a=pick("sleep")
        if not a:
            dest=econ.get("sleep_destination")
            if dest:
                from village_context import route
                p=route(obs["location"],dest)
                if p: a=pick("move",lambda a:a["destination"]==p[0])
    if not a and own["stamina"]<20: a=pick("rest")
    if not a and own["inventory"].get("food",0)<4:
        a=pick("harvest") or pick("sow") or pick("buy",lambda a:a.get("item")=="food")
    if not a:
        a=next((c["action"].copy() for c in choices if c["action"]["action"] not in ("talk","promise","propose","drop","seize_food","give","store_item","ship_item","mark_item","snatch_item")),None)
    if not a: a=pick("wait") or choices[0]["action"].copy()
    if a["action"] in ("talk","promise","propose"): a["text"]="我先想想。"
    return {"action":a,"focus":"basic","intent":a["action"],"goal":"daily life","expected":"valid action","important_memory":0}
