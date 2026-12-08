"""Automated key-input pilot for the promotional demonstration.
No direct edits to actor HP, mana, positions or outcomes after scenario entry."""
from pathlib import Path
import json,unittest,math
from godot_bridge import Lab
import spatial_combat as sc, arena_grid as grid, battle_terrain as bt
import apex_showcase as ap, endurance_raid as en
def run(record=None,limit=1200):
    l=Lab(lobby=True,seed=42);assert l.enter("apex_showcase");w=l.w;s=sc.state(w);d=s["twenty"];a=d["apex"];r=s["raid_ritual"]
    l.command({"action":"start"});actions=[];cast_order=["flame","frost","thunder","starcore"]
    blink=False;strike=False
    def cmd(action):
        if l.command(action):
            actions.append(dict(action,tick=s["tick"]));return True
        return False
    for i in range(limit):
        t=s["tick"]
        if "a" not in s["positions"] or w.characters["a"].hp<=0 or a["status"]!="ongoing":break
        p=s["positions"]["a"];q=s["positions"]["beast1"];dist=grid.distance(p,q)
        hit_kinds={x["kind"] for x in a["events"] if x["type"]=="release" and any(h["id"]=="beast1" and h["damage"]>0 for h in x["hit"])}
        z=d["zones"][0] if d["zones"] else None
        danger=z and tuple(p) in set(map(tuple,z["cells"]))
        if not a["cast"] and len(hit_kinds)==4 and (dist<17 or danger or (r.get("focus") and grid.distance(p,r["focus"])<10)):
            blocked=en.blocked(w,s,"a");choices=[(dx,dy) for dx,dy in grid.DIRS if grid.legal((p[0]+dx,p[1]+dy),blocked,sc.dimensions(s))]
            if choices:
                dx,dy=max(choices,key=lambda v:grid.distance((p[0]+v[0],p[1]+v[1]),q));cmd({"action":"move_intent","direction":[dx,dy],"sprint":True})
        elif not a["cast"] and not sc.busy(s,"a"):
            if danger and z["due"]-t<20:
                cmd({"action":"hunt_evade","direction":list(sc.direction_to(z["center"],p))}) or cmd({"action":"guard"})
            elif not blink and t<100:
                blink=cmd({"action":"scout_blink","target":"beast1"})
            elif blink and not strike and dist<=2:
                cmd({"action":"aim","direction":list(sc.direction_to(p,q))});strike=cmd({"action":"hunt_strike"})
            else:
                key=next((k for k in cast_order if k not in hit_kinds),None)
                if key and dist<=3:
                    # Step back along legal cells; no teleport or state writes.
                    blocked=en.blocked(w,s,"a")
                    choices=[(dx,dy) for dx,dy in grid.DIRS if grid.legal((p[0]+dx,p[1]+dy),blocked,sc.dimensions(s))]
                    if choices:
                        dx,dy=max(choices,key=lambda z:grid.distance((p[0]+z[0],p[1]+z[1]),q))
                        cmd({"action":"move_intent","direction":[dx,dy],"sprint":True})
                elif key:
                    cmd({"action":"move_intent","direction":[0,0]})
                    if not cmd({"action":"apex_spell","spell":key,"target":"beast1"}) and dist>ap.SPECS[key]["reach"]:
                        dx,dy=sc.direction_to(p,q);cmd({"action":"move_intent","direction":[dx,dy],"sprint":True})
                elif z and danger:
                    cmd({"action":"guard"})
        if record:record(l.snapshot(render=True))
        l.step()
        if len(hit_kinds)==4 and r["pulses"] and t>max(x["tick"] for x in a["events"])+60:break
    if record:record(l.snapshot(render=True))
    result={"ticks":s["tick"],"boss_hp":w.characters["beast1"].hp,"hp":w.characters["a"].hp,"hits":a["hits"],"events":a["events"],"actions":actions,"pulses":d["pulse_damage"],"outcome":d["outcome"],"initial_boss_hp":w.characters["beast1"].max_hp}
    print("APEX_RESULT",json.dumps({k:v for k,v in result.items() if k not in ("events","actions")},ensure_ascii=False),flush=True)
    return result
class ApexTests(unittest.TestCase):
    def test_real_pilot(self):
        r=run()
        for k in ap.SPECS:
            self.assertTrue(any(e["kind"]==k and e["type"]=="release" and any(h["id"]=="beast1" for h in e["hit"]) for e in r["events"]),k)
        self.assertGreater(r["hp"],0)
        self.assertTrue(any(x["action"]=="scout_blink" for x in r["actions"]))
    def test_cancel_and_cost(self):
        l=Lab(lobby=True,seed=42);self.assertTrue(l.enter("apex_showcase"))
        w=l.w;s=sc.state(w);a=s["twenty"]["apex"];c=w.characters["a"]
        self.assertEqual(c.max_hp,325);self.assertEqual(c.mana,100)
        self.assertTrue(l.command({"action":"apex_spell","spell":"starcore","target":"beast1"}))
        self.assertEqual(c.mana,54)
        self.assertFalse(l.command({"action":"apex_spell","spell":"starcore","target":"beast1"}))
        self.assertFalse(l.command({"action":"observer_takeover"}))
        l.command({"action":"move_intent","direction":[-1,0]})
        for _ in range(8):l.step()
        self.assertIsNone(a["cast"]);self.assertFalse(a["hits"])
if __name__=="__main__":
    from combat_replay import Recorder
    out=Path("apex-evidence");out.mkdir(exist_ok=True)
    with Recorder(out/"apex.gz",Path("VERSION").read_text().strip(),{"mode":"apex","input":"automated demonstration"}) as rec:
        result=run(record=rec.add)
    (out/"result.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
