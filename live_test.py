"""Bounded real Ollama playtest; requires a running local model server."""
import argparse
import collections
import json
from pathlib import Path
import time
from agent import OllamaPlayer, decide_grounded
from observer import ObserverSession, starter_world

def run(model, seed, turns, output):
    session=ObserverSession(starter_world(seed,mapped=True,survival=True))
    player=OllamaPlayer(model)
    stats=collections.Counter()
    start=time.perf_counter()
    attempted=0
    streak=0
    for i in range(turns):
        actor=session.next_actor()
        if actor is None: break
        attempted+=1
        try:
            obs=session.world.observe(actor)
            d=decide_grounded(player,obs,session.history.get(actor,[]))
            event=session.act(actor,d["action"],"ai",d)
            stats["accepted" if event["ok"] else "engine_rejected"]+=1
            stats["action_"+d["action"]["action"]]+=1
            streak=0 if event["minutes"]>0 else streak+1
        except (ValueError, OSError, KeyError, TypeError) as exc:
            stats["model_or_adapter_error"]+=1
            streak+=1
            print(f"Turn {i+1}: {exc}",flush=True)
        if (i+1)%10==0:
            print(f"Turn {i+1}/{turns} | game minutes={session.world.minute} | {dict(stats)}",flush=True)
        if streak>=12: 
            print("Stopped after twelve consecutive zero-time attempts.",flush=True)
            break
    Path(output).write_text(session.story(),encoding="utf-8")
    print(json.dumps({"model":model,"seed":seed,"attempted_turns":attempted,"game_minutes":session.world.minute,
                      "seconds":round(time.perf_counter()-start,3),"stats":dict(stats),"chronicle":output,"characters":{cid:{"hp":c.hp,"hunger":c.hunger,"behavior":session.world.minds[cid].get("behavior",{})} for cid,c in session.world.characters.items()}},ensure_ascii=False),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model",default="qwen3:4b-instruct")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--turns",type=int,default=120)
    p.add_argument("--output",default="live_test_log.md")
    a=p.parse_args()
    if not 1<=a.turns<=3000: p.error("turns must be 1..3000")
    run(a.model,a.seed,a.turns,a.output)
