"""Bounded synthetic controller stress test, NOT live LLM intelligence."""
import argparse
import collections
import json
import random
import time
from agent import choose_grounded, grounded_choices
from observer import ObserverSession, starter_world
from map_world import MapWorld
from thought_network import update_mind

def run(seed, turns):
    rng=random.Random(seed)
    w=starter_world(seed,mapped=True)
    session=ObserverSession(w)
    counts=collections.Counter()
    failures=0
    started=time.perf_counter()
    for i in range(turns):
        actor=session.next_actor()
        obs=w.observe(actor)
        history=list(session.history.get(actor,[]))
        choices=grounded_choices(obs)
        idx=rng.randrange(len(choices))
        def complete(messages,schema):
            payload=json.loads(messages[-1]["content"])
            assert len(payload["observation"]["thought_context"]["recalled"])<=4
            assert "luck" not in payload["observation"]["self"]
            return json.dumps({"focus":"synthetic test","intent":"exercise legal affordance",
                               "goal":"test","expected":"valid action","important_memory":0,
                               "choice":idx,"text":f"Test message {i}"})
        d=choose_grounded(obs,complete,history)
        a=d["action"]
        n=len(w.objects)
        event=session.act(actor,a,"test")
        counts[a["action"]]+=1
        if not event["ok"]:
            failures+=1
            raise AssertionError((i,actor,a,event))
        update_mind(w.minds[actor],d,{m["id"] for m in obs["thought_context"]["recalled"]})
        assert len(w.objects)==n-int(a["action"]=="eat")
        assert sum(sum(c.inventory.values()) for c in w.characters.values())+sum(sum(g.values()) for g in w.ground.values())==sum(o["state"]!="furniture" for o in w.objects.values())
        assert all(0<=c.stamina<=c.max_stamina and 0<=c.hunger<=100 for c in w.characters.values())
        if (i+1)%500==0:
            data=w.dumps()
            restored=MapWorld.loads(data)
            assert restored.dumps()==data
    return {"seed":seed,"turns":turns,"failures":failures,"minutes":w.minute,
            "simulated_days":round(w.minute/1440,3),"actions":dict(counts),
            "memory_records":sum(len(m["memories"]) for m in w.minds.values()),
            "save_bytes":len(w.dumps().encode("utf-8")),
            "remaining_food":sum(o["kind"]=="food" for o in w.objects.values()),
            "max_hunger_characters":sum(c.hunger>=100 for c in w.characters.values()),
            "seconds":round(time.perf_counter()-started,3)}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--turns",type=int,default=3000)
    p.add_argument("--seeds",type=int,nargs="+",default=[42,123,2026])
    args=p.parse_args()
    if not 1<=args.turns<=10000: p.error("turns must be 1..10000")
    for seed in args.seeds:
        print("STRESS_RESULT "+json.dumps(run(seed,args.turns)),flush=True)
