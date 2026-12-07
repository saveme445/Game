"""Seeded questionnaire mapping; independent of moral or personality labels."""
import random

QUESTIONS = (
    ("戰後最想做什麼？", ("學習", "工作", "自由探索")),
    ("空閒時喜歡？", ("閱讀", "製作物品", "休息")),
    ("最重視？", ("自由", "承諾", "安穩")),
    ("遇到陌生事物？", ("觀察", "詢問", "嘗試")),
    ("希望未來？", ("有所成就", "與親友生活", "順其自然")),
)

def score_table(seed):
    rng=random.Random(seed)
    return tuple(tuple(rng.sample([1,2,3],3)) for _ in QUESTIONS)

def assign_origin(answers,seed,threshold_mode="half_max"):
    if len(answers)!=len(QUESTIONS) or any(type(a) is not int or not 0<=a<3 for a in answers):
        raise ValueError("Choose one of three options for every question")
    table=score_table(seed)
    score=sum(row[a] for row,a in zip(table,answers))
    if threshold_mode not in ("half_max","range_midpoint"): raise ValueError("Unknown threshold mode")
    threshold=(1.5 if threshold_mode=="half_max" else 2)*len(QUESTIONS)
    return {"origin":"WEST" if score>threshold else "EAST",
            "score":score,"threshold":threshold}
