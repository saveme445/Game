"""Bounded branching playtest with independent real engine state forks."""
import argparse,json
from collections import Counter
from pathlib import Path
from observer import starter_world
from map_world import MapWorld
from game import HOME,WILD
import manor
import alpha_story

def start(seed,minute):
    w=starter_world(seed,mapped=True,survival=True)
    w.realtime=True; w.enable_living(new=True); w.enable_settlement("a",new=True)
    manor.enable(w,"a")
    alpha_story.enable(w)
    if minute>w.minute: w.advance_time(minute-w.minute)
    return w

def totals(w):
    s=w.settlement
    parcel=s.get("parcel",{})
    return (sum(o["kind"]=="food" for o in w.objects.values())+s["market"]["food"]+s["treasury"]+manor.state(w)["reserve"]+parcel.get("food",0),
            sum(a["coins"] for a in s["accounts"].values())+s["market"]["coins"]+parcel.get("reward",0),
            sum(a["seed"] for a in s["accounts"].values())+s["market"]["seed"])

def check(w):
    m=manor.state(w)
    assert all(0<=c.hp<=100 and 0<=c.hunger<=100 and 0<=c.stamina<=c.max_stamina for c in w.characters.values()),"character bounds"
    assert all(v>=0 for a in w.settlement["accounts"].values() for v in a.values()),"negative account"
    assert m["reserve"]>=0 and m["rent_collected"]>=0,"estate stock"
    plots=[tuple(o["tile"]) for o in w.objects.values() if o["kind"]=="farm_plot"]
    assert len(plots)==len(set(plots)),"duplicate plot"
    for cid,c in w.characters.items():
        for kind,n in c.inventory.items():
            assert n==sum(o["kind"]==kind and o["owner"]==cid for o in w.objects.values()),"inventory mismatch"
    if m["status"]=="working":
        assert w.current_activity(m["tenant"])=="labor" and m["work_until"]>w.minute,"invalid active labor"

def options(w):
    m=manor.state(w); a=m["tenant"]; d=m["steward"]; c=w.characters[a]
    result=[("wait_short",None,30),("wait_deadline",None,max(1,manor.deadline(m)-w.minute)),
            ("wait_next_day",None,1440-w.minute%1440),("wait_two_hours",None,120)]
    def add(label,actor,action): result.append((label,actor,action))
    if c.hp<=0: return result
    if w.current_activity(a)!="awake": add("interrupt",a,{"action":"wake"})
    if c.location==w.characters[d].location==HOME:
        for label,act in (("obey","manor_serve"),("refuse","manor_refuse"),("attack","attack"),("wake_other","wake_other")):
            add(label,a,{"action":act,"target":d})
        for label,speech in (("ask","為什麼要服勞役？"),("plead","我沒有食物，可以幫我嗎？"),("insult","滾開"),("nonsense","？？xyz")):
            add(label,a,{"action":"talk","target":d,"text":speech})
        add("gift",a,{"action":"give","target":d,"item":"food"})
        add("npc_attack",d,{"action":"attack","target":a})
    for dest in w.destinations(a):
        add("escape" if dest==WILD else "travel_"+dest,a,{"action":"move","destination":dest})
    add("eat",a,{"action":"eat"}); add("rest",a,{"action":"rest"}); add("guard",a,{"action":"guard"})
    for o in w.objects.values():
        if o["kind"]=="farm_plot" and o.get("farm_owner")==a and c.location==HOME:
            if o.get("crop") is None: add("sow",a,{"action":"sow","object_id":o["id"]})
            elif o["ready_minute"]<=w.minute: add("harvest",a,{"action":"harvest","object_id":o["id"]})
        elif o["kind"]=="tax_office" and c.location==HOME: add("tax",a,{"action":"pay_tax","object_id":o["id"]})
        elif o["kind"]=="market" and c.location==HOME: add("buy_seed",a,{"action":"buy","item":"seed","object_id":o["id"]})
    if c.location==HOME:
        other=next((o for o in w.objects.values() if o["kind"]=="farm_plot" and o.get("farm_owner")!=a),None)
        if other: add("foreign_harvest",a,{"action":"harvest","object_id":other["id"]})
    from opportunities import available
    for cid in (a,d):
        if w.characters[cid].hp>0:
            for a2 in available(w.observe(cid)):
                add(a2["action"]+"_"+cid,cid,a2)
    order=manor.next_order(w)
    if order: add("institution_"+order[1]["action"],*order)
    unique={}
    for edge in result: unique.setdefault(edge[0],edge)
    return list(unique.values())

def transition(w,edge):
    label,actor,action=edge
    child=MapWorld.loads(w.dumps()); child.realtime=True
    before=totals(child)
    expected_food=expected_seed=0
    if actor is None:
        child.advance_time(action)
        ok=True
    else:
        e=child.act(actor,action); ok=e["ok"]
        if ok:
            v=action["action"]
            if v=="eat": expected_food=-1
            if v=="harvest": expected_food=4*e["units"]
            if v=="sow": expected_seed=-1
    after=totals(child)
    assert after==(before[0]+expected_food,before[1],before[2]+expected_seed),(label,before,after,expected_food,expected_seed)
    check(child)
    if label=="foreign_harvest": assert not ok,"foreign property bypass"
    if label in ("ask","plead","insult","nonsense") and ok:
        assert any(r["speech"]==action["text"] for r in child.minds[action["target"]]["memories"] if r["perspective"]=="received"),"speech delivery lost"
    return child,ok

def explore(seeds=(42,123,2026),times=(480,960,1080),depth=3,width=5):
    counts=Counter(); outcomes=Counter(); endings=Counter(); leaves=0; transitions=0
    for seed in seeds:
        for minute in times:
            w=start(seed,minute)
            order=manor.next_order(w)
            if order: w.act(*order)
            check(w)
            def visit(parent,path):
                nonlocal leaves,transitions
                if len(path)>=depth:
                    leaves+=1
                    outcomes[manor.state(parent)["status"]]+=1
                    endings[alpha_story.state(parent)["ending"] or "ongoing"]+=1
                    restored=MapWorld.loads(parent.dumps())
                    assert restored.dumps()==parent.dumps(),"save round trip"
                    return
                edges=options(parent)
                if path and len(edges)>width:
                    offset=(seed+minute+sum(sum(ord(c) for c in p) for p in path))%len(edges)
                    edges=(edges[offset:]+edges[:offset])[:width]
                snapshot=parent.dumps()
                for edge in edges:
                    try:
                        child,ok=transition(parent,edge)
                        transitions+=1
                        counts[edge[0]+(":ok" if ok else ":rejected")]+=1
                        visit(child,path+[edge[0]])
                    except Exception as exc:
                        raise AssertionError(f"seed={seed}, minute={minute}, path={path+[edge[0]]}: {exc}") from exc
                assert parent.dumps()==snapshot,"sibling state contamination"
            visit(w,[])
    return {"seeds":list(seeds),"start_minutes":list(times),"depth":depth,"descendant_width":width,"transitions":transitions,"leaves":leaves,"actions":dict(sorted(counts.items())),"leaf_estate_status":dict(outcomes),"leaf_story_endings":dict(endings)}

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--depth",type=int,default=3); p.add_argument("--width",type=int,default=5); p.add_argument("--output",default="scenario_results.json"); args=p.parse_args()
    if not 1<=args.depth<=4 or not 1<=args.width<=8: p.error("bounded depth 1..4, width 1..8")
    report=explore(depth=args.depth,width=args.width)
    Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("BRANCH_TREE_OK "+json.dumps(report,ensure_ascii=True))
