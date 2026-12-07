"""Player-facing conversation history and optional introductory quest."""
STEPS=(
("talk","認識村民","靠近一名村民按 E，送出一句話。"),
("gather","取得生活材料","從村口進入荒野，靠近木材或石頭按 E。"),
("harvest","準備糧食","回到農田，點選成熟作物並採收。"),
("eat","照顧自己","按 F 吃一份食物。"),
)
def quest_index(completed):
    return next((i for i,s in enumerate(STEPS) if s[0] not in completed),len(STEPS))
def advance_quest(completed,event,actor):
    i=quest_index(completed)
    if i<len(STEPS) and event["actor"]==actor and event["ok"] and event["action"]["action"]==STEPS[i][0]:
        return list(completed)+[STEPS[i][0]]
    return completed
def chat_row(event,actor):
    a=event["action"]
    if not event["ok"] or a["action"] not in ("talk","promise","manor_demand") or actor not in (event["actor"],a.get("target")):
        return None
    return {"minute":event["minute"],"speaker_id":event["actor"],"target_id":a["target"],"speaker":event["name"],"text":a["text"]}
def pair_history(rows,actor,target):
    return [r for r in rows if {r["speaker_id"],r["target_id"]}=={actor,target}]
def chat_text(row):
    m=row["minute"]
    return f"[{m//1440+1}日 {m//60%24:02}:{m%60:02}] {row['speaker']}：{row['text']}"
