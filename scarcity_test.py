"""Controlled scarcity scenarios. Scripted test policies, NOT autonomous model outcomes."""
import json
from observer import ObserverSession, starter_world
from game import HOME, WILD

def run(refusal=False, days=15):
    w=starter_world(42,mapped=True,survival=True)
    s=ObserverSession(w)
    produced=eaten=0
    initial=sum(o["kind"]=="food" for o in w.objects.values())
    max_plots=0
    steps=0
    while w.minute<days*1440 and steps<5000:
        actor=s.next_actor()
        if actor is None: break
        c=w.characters[actor]
        obs=w.observe(actor)
        farm=obs["food_production"]
        if refusal and actor=="b":
            # Deliberately fixed negative control: ignores sustenance.
            if c.location==HOME and c.stamina>=5: a={"action":"move","destination":WILD}
            else:
                stone=next((o for o in obs["objects"] if o["kind"]=="stone" and o["state"]=="natural"),None)
                a={"action":"gather","object_id":stone["id"]} if stone and c.stamina>=4 else {"action":"rest"}
        elif c.hunger>=28 and c.inventory.get("food",0):
            a={"action":"eat"}
        elif c.stamina<16:
            a={"action":"rest"}
        elif c.location!=HOME:
            a={"action":"move","destination":HOME}
        elif farm["planted"]<9 and 3 in farm["farm_batches"]:
            a={"action":"farm","units":3}
        else:
            # Test-only controller has global access; real AI does not know others' inventories.
            hungry=[p for p in w.characters.values() if p.id!=actor and p.hp>0 and p.location==c.location and not p.inventory.get("food",0)]
            if c.inventory.get("food",0)>1 and hungry:
                a={"action":"give","item":"food","target":hungry[0].id}
            elif farm["harvest_batches"] and c.inventory.get("food",0)<4:
                a={"action":"harvest","units":max(n for n in farm["harvest_batches"] if n<=3)}
            else: a={"action":"wait"}
        event=s.act(actor,a,"test")
        assert event["ok"],(actor,a,event)
        produced+=event["produced"]
        eaten+=int(a["action"]=="eat")
        assert sum(o["kind"]=="food" for o in w.objects.values())==initial+produced-eaten
        max_plots=max(max_plots,farm["planted"])
        steps+=1
    return {"scenario":"refusal_control" if refusal else "cooperation_control",
            "days":round(w.minute/1440,3),"turns":steps,"produced":produced,"eaten":eaten,
            "remaining_food":initial+produced-eaten,"peak_planted":max_plots,
            "characters":{c.name:{"hp":round(c.hp,2),"hunger":round(c.hunger,2)} for c in w.characters.values()}}

if __name__=="__main__":
    for refusal in (False,True):
        print("SCARCITY_CONTROL "+json.dumps(run(refusal)),flush=True)
