"""Bounded live Ollama benchmark, with incremental logs and interrupt-safe checkpoints."""
import argparse
import collections
import json
from pathlib import Path
import time
from http.client import HTTPException
from agent import OllamaPlayer, decide_grounded
from observer import ObserverSession, starter_world


def atomic_write(path, text):
    path=Path(path)
    tmp=path.with_name(path.name+".tmp")
    tmp.write_text(text,encoding="utf-8")
    tmp.replace(path)


def run(model, seed, turns, output, *, player=None, session=None):
    session=session if session is not None else ObserverSession(starter_world(seed,mapped=True,survival=True))
    player=player if player is not None else OllamaPlayer(model)
    output=Path(output)
    journal=output.with_suffix(".events.jsonl")
    checkpoint=output.with_suffix(".save.json")
    stats=collections.Counter()
    start=time.perf_counter()
    attempted=0
    streak=0
    transport_streak=0
    reason="completed"
    errors=[]

    def save_progress():
        summary={"model":model,"seed":seed,"attempted_turns":attempted,
                 "game_minutes":session.world.minute,"seconds":round(time.perf_counter()-start,3),
                 "stop_reason":reason,"stats":dict(stats),"chronicle":str(output),
                 "event_log":str(journal),"checkpoint":str(checkpoint),
                 "characters":{cid:{"hp":c.hp,"hunger":c.hunger,
                     "behavior":session.world.minds[cid].get("behavior",{})}
                     for cid,c in session.world.characters.items()}}
        story=session.story()+"\n## 測試狀態\n\n"+json.dumps(summary,ensure_ascii=False,indent=2)+"\n"
        if errors:
            story+="\n## 技術錯誤（不是人物行動）\n\n"+"\n".join(f"- Turn {e['turn']}, {e['actor']}: {e['error']}" for e in errors)+"\n"
        atomic_write(output,story)
        atomic_write(checkpoint,session.world.dumps())
        return summary

    with journal.open("w",encoding="utf-8") as log:
        def append(entry):
            log.write(json.dumps(entry,ensure_ascii=False)+"\n")
            log.flush()
        try:
            for i in range(turns):
                actor=session.next_actor()
                if actor is None:
                    reason="no_living_characters"
                    break
                attempted+=1
                turn_start=time.perf_counter()
                obs=session.world.observe(actor)
                # Model/transport errors are not character experiences.
                try:
                    d=decide_grounded(player,obs,session.history.get(actor,[]))
                except (OSError,HTTPException) as exc:
                    error={"turn":attempted,"actor":actor,"error":f"{type(exc).__name__}: {exc}","type":"transport_error"}
                    stats["transport_error"]+=1
                    transport_streak+=1
                    streak+=1
                    errors.append(error); append(error)
                    print(f"Turn {attempted}: {error['error']}",flush=True)
                except (ValueError,KeyError,TypeError) as exc:
                    error={"turn":attempted,"actor":actor,"error":f"{type(exc).__name__}: {exc}","type":"model_or_adapter_error"}
                    stats["model_or_adapter_error"]+=1
                    transport_streak=0
                    streak+=1
                    errors.append(error); append(error)
                    print(f"Turn {attempted}: {error['error']}",flush=True)
                else:
                    # An unexpected engine exception must surface, not be mislabeled as model failure.
                    event=session.act(actor,d["action"],"ai",d)
                    stats["accepted" if event["ok"] else "engine_rejected"]+=1
                    stats["action_"+d["action"]["action"]]+=1
                    transport_streak=0
                    streak=0 if event["minutes"]>0 else streak+1
                    append({"turn":attempted,"type":"event","event":event,
                            "elapsed_seconds":round(time.perf_counter()-turn_start,3),
                            "metrics":getattr(player,"metrics",{})})
                if attempted%10==0:
                    save_progress()
                    print(f"Turn {attempted}/{turns} | game minutes={session.world.minute} | {dict(stats)}",flush=True)
                if transport_streak>=3:
                    reason="three_consecutive_transport_errors"
                    break
                if streak>=12:
                    reason="twelve_consecutive_zero_time_attempts"
                    break
        except KeyboardInterrupt:
            reason="interrupted"
            stats["interrupted"]+=1
            append({"turn":attempted,"type":"interrupted"})
            print("Interrupted; preserving completed events and world checkpoint.",flush=True)
        except Exception:
            reason="unexpected_engine_or_runner_error"
            raise
        finally:
            summary=save_progress()
            print(json.dumps(summary,ensure_ascii=False),flush=True)
    return summary


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model",default="qwen3:4b-instruct")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--turns",type=int,default=120)
    p.add_argument("--output",default="live_test_log.md")
    a=p.parse_args()
    if not 1<=a.turns<=3000: p.error("turns must be 1..3000")
    run(a.model,a.seed,a.turns,a.output)
