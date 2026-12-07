import unittest
from godot_bridge import Lab
import spatial_combat as sc
class DeathPresentation(unittest.TestCase):
    def test_actual_death_retains_corpse_and_drops(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"solo"})
        s=sc.state(lab.w);pos=list(s["positions"]["a"])
        ids=[o["id"] for o in lab.w.objects.values() if o["state"]=="carried" and o["owner"]=="a"]
        lab.w.characters["a"].hp=1
        for _ in range(80):lab.step()
        snap=lab.snapshot()
        self.assertEqual(snap["hp"],0)
        self.assertEqual(snap["corpses"]["a"],pos)
        self.assertNotIn("a",[p["id"] for p in snap["people"]])
        self.assertTrue(all(lab.w.objects[oid]["state"]=="dropped" for oid in ids))
        self.assertFalse(lab.command({"action":"hunt_strike"}))
        self.assertTrue(lab.command({"action":"reset"}))
        self.assertTrue(lab.snapshot()["lobby"])
    def test_profile_has_no_hidden_luck(self):
        lab=Lab(lobby=True);p=lab.snapshot()["profile"]
        self.assertTrue(p["name"])
        self.assertNotIn("luck",str(p).lower())
        self.assertEqual(sum(len(g["stats"]) for g in p["groups"][:-1]),len(lab.w.characters["a"].attributes))

    def test_smoke_probe_is_disabled_by_default(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"solo"})
        hp=lab.w.characters["a"].hp
        self.assertFalse(lab.command({"action":"smoke_death_probe"}))
        self.assertEqual(lab.w.characters["a"].hp,hp)
        probe=Lab(lobby=True,smoke_fixture=True);probe.command({"action":"enter","scenario":"solo"})
        self.assertTrue(probe.command({"action":"smoke_death_probe"}))
        self.assertEqual(probe.w.characters["a"].hp,1)
