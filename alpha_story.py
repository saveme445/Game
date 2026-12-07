"""Optional authored opening; actual engine actions determine the ending."""
from game import HOME,WILD,ROOMS
import manor
import opportunities as opp

TITLE="第一章：一塊麵包的代價"
INTRO=("十八年前，漫長戰爭終於暫時結束。你出生在艾斯特利亞王國西國的一座領地，"
       "那時許多人失去家園，重建卻需要人手。父母被編入領地，靠耕種換取口糧與居所。\n\n"
       "十八歲的今天，你第一次獨自承擔家中的義務。六份糧食、六粒種子、四枚錢幣，"
       "以及不屬於你的土地，是你目前的一切。村裡的管事 Daren 正等著徵用你的時間。\n\n"
       "你需要找到下一份口糧，並決定如何面對領主的命令。服從、交涉、拒絕、逃避，"
       "甚至反抗，都不會被主線直接禁止。今天的目標不是拯救世界，而是活下去，自己決定下一步。\n\n村口告示牌上有人尋找遺失的糧袋，願付報酬。你可以去看看，也可以完全不理會。")
ENDINGS={
    "obedient":"你帶著口糧回到小屋。今天的勞役已完成，但明日仍有命令。你明白，活下去與自由並不是同一件事。",
    "resistant":"你帶著自己取得的糧食回到小屋。你沒有順從所有命令，代價與後果仍在。明日，你還可以選擇不同的路。",
    "outside":"你踏入荒野，帶著今日取得的糧食。暫時離開領地廣場不等於獲得自由；往後的生存仍取決於你的選擇。",
    "dead":"你的第一段人生在領地終結。這不是必須重複的固定劇情；其他選擇可能改變結局。",
}

def state(w):
    m=manor.state(w)
    return m.get("alpha_story") if m else None

def enable(w):
    m=manor.state(w)
    if not m: raise ValueError("Opening requires estate")
    if not state(w):
        m["alpha_story"]={"started":w.minute,"food_found":False,"decision":False,"ending":None}
    opp.enable(w)
    return state(w)

def enable_extended(w):
    enable(w)
    import night_world,hunt
    night_world.enable(w)
    hunt.enable(w)
    import storage
    storage.enable(w)

EXTENDED_INTRO="十八歲的今天，領主公布人口狩獵名單。你和另一名居民被選中。黃昏之前仍可準備物資；天黑後荒野會改變。被選中的人將被剝奪原有身分，只有活到翌日黎明才可返回。沒有人承諾會救你。"

def validate(s):
    if not isinstance(s,dict) or set(s)!={"started","food_found","decision","ending"}: raise ValueError("Invalid opening state")
    if type(s["started"]) is not int or s["started"]<0 or any(type(s[k]) is not bool for k in ("food_found","decision")): raise ValueError("Invalid opening flags")
    if s["ending"] is not None and s["ending"] not in ENDINGS: raise ValueError("Invalid opening ending")

def update(w):
    s=state(w)
    if not s or s["ending"]: return
    m=manor.state(w); c=w.characters[m["tenant"]]
    history=[e for e in m["history"] if e["minute"]>=s["started"]]
    if any(e["kind"]=="served" and e.get("ration",0)>0 for e in history): s["food_found"]=True
    if any(e["kind"] in ("served","refused","interrupted","punishment") or (e["kind"]=="new_day" and e.get("missed_days",0)>0) for e in history):
        s["decision"]=True
    ending=None
    if c.hp<=0: ending="dead"
    elif s["food_found"] and s["decision"]:
        if c.location==WILD: ending="outside"
        elif c.location in ROOMS:
            ending="obedient" if m["status"]=="served" and not any(e["kind"] in ("refused","interrupted","punishment") for e in history) else "resistant"
    if ending:
        s["ending"]=ending
        manor.log(w,"chapter_end",ENDINGS[ending],ending=ending)

def on_action(w,actor,action,outcome):
    s=state(w)
    if not s or s["ending"] or not outcome["ok"]: return
    m=manor.state(w); a=m["tenant"]; v=action["action"]
    if actor==a:
        if v in ("harvest","parcel_keep") and outcome.get("produced",0)>0: s["food_found"]=True
        if v in ("gather","pick_up") and w.objects.get(action.get("object_id"),{}).get("kind")=="food": s["food_found"]=True
        if v=="buy" and action.get("item")=="food": s["food_found"]=True
        if v=="seize_food" and (outcome.get("conflict") or {}).get("transferred"): s["food_found"]=True
        if v=="move" and action.get("destination")==WILD: s["decision"]=True
        if v=="attack" and action.get("target")==m["steward"]: s["decision"]=True
    elif v=="give" and action.get("target")==a and action.get("item")=="food": s["food_found"]=True
    update(w)

def objective(w):
    s=state(w)
    if not s: return ""
    import night_world as night,hunt
    n=night.state(w); h=hunt.state(w)
    if n and h:
        day=min(14,1+(w.minute-n["started"])//1440)
        if h.get("dawn_result")=="dead": return "黎明之前｜你未能活過第一夜。"
        if n["ending"]: return "十四天篇章結束｜"+("存活" if n["ending"]=="survived" else "死亡")
        if h["phase"]=="announced": return "第1天｜18:00前準備：補充食物與體力、向知情居民交談、處理領地事務。可在村口告示牌查看消息。"
        if h["phase"]=="active": return ("第一夜｜05:00前無法返村。先避開追捕，保存體力。" if w.minute%1440<1200 and w.minute%1440>=1080 else "第一夜｜避開異變、維持體力與生命。附近有魔獸時使用戰鬥列；黎明05:00可返村。")
        if manor.state(w)["tenant"] not in h["returned"]: return "你已撐過黎明｜返回村落，確認失去的身分與財產。"
        return f"第{day}/14天｜以無籍農奴身分求生，取得糧食、知識與自保能力。"
    if s["ending"]: return "第一章結束｜"+ENDINGS[s["ending"]]
    if not s["food_found"] and not s["decision"]: return "找到額外糧食，並決定如何面對勞役。"
    if not s["food_found"]: return "取得一份額外糧食：勞役口糧、收成、採集、交易或他人贈送。"
    if not s["decision"]: return "決定如何面對管事：完成勞役、拒絕、離開或反抗。"
    return "回到小屋休整，或前往荒野，結束第一章。"
