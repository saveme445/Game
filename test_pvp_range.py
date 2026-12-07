import unittest
from godot_bridge import Lab
import spatial_combat as sc,lab_builds,parallel_magic as magic,ranged_combat as ranged,pvp_duel
class RangeTests(unittest.TestCase):
    def setup_bow(self):
        lab=Lab(lobby=True);lab.command({"action":"lab_preset","id":"archer"});lab.enter("solo")
        s=sc.state(lab.w);s["positions"]["a"]=[5,9];s["beast"]=[12,9];s["ready"]["beast"]=1000;s["move_ready"]["beast"]=1000
        return lab,s
    def test_arrow_travel_and_ammo(self):
        lab,s=self.setup_bow();w=lab.w
        self.assertEqual(len(ranged.ammo(w,"a")),24)
        self.assertFalse(sc.submit(w,"a","hunt_strike"))
        self.assertTrue(lab.command({"action":"bow_shot"}))
        self.assertFalse(sc.move(w,"a",0,1))
        due=s["pending"]["a"]["due"];hp=w.settlement["hunt"]["beast_hp"]
        while s["tick"]<due:lab.step()
        self.assertEqual(len(ranged.ammo(w,"a")),23)
        self.assertEqual(w.settlement["hunt"]["beast_hp"],hp)
        for _ in range(4):lab.step()
        self.assertLess(w.settlement["hunt"]["beast_hp"],hp)
    def test_wall_stops_arrow(self):
        lab,s=self.setup_bow();w=lab.w;s["arena_terrain"].append([8,9])
        hp=w.settlement["hunt"]["beast_hp"]
        self.assertTrue(lab.command({"action":"bow_shot"}))
        for _ in range(15):lab.step()
        self.assertEqual(w.settlement["hunt"]["beast_hp"],hp)
        self.assertEqual(s["projectiles"],[])
    def test_ammo_empty(self):
        lab,s=self.setup_bow();w=lab.w
        for oid in ranged.ammo(w,"a"):del w.objects[oid]
        w.sync();self.assertFalse(lab.command({"action":"bow_shot"}))
    def test_both_ai_same_fixture(self):
        lab=Lab(lobby=True);lab.enter("rival");pvp_duel.configure(lab,"spellblade","spellblade","baseline","utility")
        w=lab.w;s=sc.state(w)
        self.assertEqual(w.characters["a"].attributes,w.characters["b"].attributes)
        self.assertEqual(w.characters["a"].skills,w.characters["b"].skills)
        self.assertEqual(w.characters["a"].stamina,w.characters["b"].stamina)
        self.assertEqual(pvp_duel.view(lab,"b")["actor"],"b")
        self.assertTrue(next(x for x in pvp_duel.view(lab,"b")["people"] if x["id"]=="a")["hostile"])
        for _ in range(80):lab.step()
        for cid in ("a","b"):self.assertGreater(sum(lab.duel["actions"][cid].values()),0)
        self.assertGreater(s["tick"],0)
        self.assertLessEqual(s["tick"],80)
        if s["tick"]<80:self.assertTrue(any(w.characters[cid].hp<=0 for cid in ("a","b")))
    def test_pvp_archer_is_not_melee(self):
        lab=Lab(lobby=True);lab.enter("pvp");s=sc.state(lab.w)
        self.assertTrue(s["duel"]);self.assertTrue(ranged.equipped(lab.w,s,"b"))
        self.assertEqual(magic.init(s)["known"]["b"],[])
        self.assertFalse(sc.submit(lab.w,"b","hunt_strike"))
        for _ in range(60):lab.step()
        self.assertTrue(any(k.startswith("bow_") for k in lab.duel["actions"]["b"]))
