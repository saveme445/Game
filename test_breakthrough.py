"""Species ceilings and prepared raid verification. No fight-time state injection in autonomous trial."""
import unittest,json,argparse
from pathlib import Path
from dataclasses import asdict
from godot_bridge import Lab
from game import Character
from combat_replay import Recorder
import spatial_combat as sc, combat_stats as stats, species_stats as species
import breakthrough_raid as br, eclipse_raid as e

def make(seed=42):
    l=Lab(lobby=True,seed=seed);assert l.enter("raid_breakthrough");return l
class SpeciesTests(unittest.TestCase):
    def test_caps(self):
        c=Character("h","Human",50)
        attrs=asdict(c);attrs["attributes"]["STR"]=101
        with self.assertRaises(ValueError):Character(**attrs)
        species.apply(c,"eclipse_dragon",{"STR":185,"CON":150,"AGI":65,"END":170})
        self.assertEqual(Character(**asdict(c)).effective("STR"),185)
        self.assertGreater(stats.attack(c),stats.attack(Character("a","A",50)))
        self.assertGreater(stats.defense(c),150)
        with self.assertRaises(ValueError):species.apply(c,"eclipse_dragon",{"AGI":76})
    def test_preparation_cost_and_ward(self):
        l=make();w=l.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
        self.assertEqual(len(d["party"]),20);self.assertEqual(w.characters[e.BOSS].hp,20000)
        for cid,p in zip(r["participants"],r["nodes"]):s["positions"][cid]=p[:]
        c=w.characters["b"];mana=c.mana
        self.assertTrue(br.start_group(w,s));self.assertEqual(c.mana,mana-60)
        self.assertEqual(r["materials"]["b"],0)
        hp=c.hp;ward=d["wards"]["b"]
        sc.human_hit(w,s,e.BOSS,"b","normal",1,direct_damage=100)
        self.assertEqual(c.hp,hp);self.assertLess(d["wards"]["b"],ward)
        self.assertEqual(r["crystals"]["b"],3)
    def test_species_wilderness(self):
        l=Lab(lobby=True,seed=42);assert l.enter("open_survival_species")
        s=sc.state(l.w);w=l.w
        self.assertTrue(any(w.characters[c].effective("SPD")>100 for c in s["multi_species"]))
        self.assertTrue(any(w.characters[c].species=="sentinel" and w.characters[c].effective("AGI")<35 for c in s["multi_species"]))
        for cid in s["multi_species"]:Character(**asdict(w.characters[cid]))
    def test_pulse_damage(self):
        l=make();w=l.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
        for cid,p in zip(r["participants"],r["nodes"]):s["positions"][cid]=p[:]
        self.assertTrue(br.start_group(w,s))
        for _ in range(190):
            sc.tick(w,None);br.tick(w,s);e.phase(w,s)
        self.assertGreater(d["pulse_damage"][0],3000)
        self.assertEqual(d["charge_spent"],3000)
        self.assertEqual(r["crystals"]["b"],2)
        self.assertLess(w.characters[e.BOSS].hp,20000)
        print("PULSE_CONTROL",json.dumps(d["pulse_damage"]),flush=True)

def run(out,limit):
    out.mkdir(parents=True,exist_ok=True)
    l=make();w=l.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
    initial={"boss_hp":w.characters[e.BOSS].hp,"party":len(d["party"]),"preparation":d["preparation"],"attributes":w.characters[e.BOSS].attributes}
    with Recorder(out/"breakthrough.gz",Path("VERSION").read_text().strip(),{"mode":"autonomous-prepared-20-v-1","seed":42,"sample_hz":5,"initial":initial}) as tape:
        tape.add(l.snapshot(render=True))
        for _ in range(limit):
            l.step()
            if s["tick"]%2==0 or d["outcome"]!="ongoing":tape.add(l.snapshot(render=True))
            if s["tick"]%50==0:print("BREAKTHROUGH_PROGRESS",json.dumps({"tick":s["tick"],"hp":w.characters[e.BOSS].hp,"alive":sum(w.characters[c].hp>0 for c in d["party"]),"group":r["group"],"wards":sum(d["wards"].values()),"boss_pos":s["positions"].get(e.BOSS),"pulses":d["pulse_damage"],"ritual":dict(s["raid"]["events"])}),flush=True)
            if d["outcome"]!="ongoing":break
    row={"initial":initial,"tick":s["tick"],"outcome":d["outcome"] if d["outcome"]!="ongoing" else "timeout","boss_hp":w.characters[e.BOSS].hp,"phase":d["phase"],"alive":sum(w.characters[c].hp>0 for c in d["party"]),"escaped":len(d["escaped"]),"summons":d["summons"],"ward_spent":d["ward_spent"],"charge_spent":d["charge_spent"],"pulse_damage":d["pulse_damage"],"events":dict(d["events"]),"ritual":dict(s["raid"]["events"]),"friendly_hits":s["friendly_hits"]}
    (out/"results.json").write_text(json.dumps(row,ensure_ascii=False,indent=2))
    print("BREAKTHROUGH_RESULT",json.dumps(row),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--limit",type=int,default=650);a=p.parse_args();run(a.out,a.limit)
