"""Playtest 3 integration checks: public modes and manual raid control."""
import unittest
from godot_bridge import Lab
import spatial_combat as sc, endurance_raid as en, raid_arena, arena_grid as grid

class Playtest3Tests(unittest.TestCase):
    def test_public_world_rosters_and_invalid_entry(self):
        l=Lab(lobby=True,seed=42)
        self.assertFalse(l.enter("raid_world_nonexistent"))
        self.assertTrue(l.in_lobby)
        self.assertTrue(l.enter("raid_world_shield"))
        s=sc.state(l.w)
        self.assertEqual(sc.dimensions(s),(2500,2000))
        self.assertEqual(l.snapshot(render=True)["endurance"]["roster"],"shield")
        self.assertEqual(len(s["twenty"]["party"]),20)
    def test_takeover_and_return(self):
        l=Lab(lobby=True,seed=42);self.assertTrue(l.enter("raid_world_shield"))
        s=sc.state(l.w);d=s["twenty"]
        self.assertTrue(l.command({"action":"observer_takeover"}))
        self.assertEqual(l.observer,"off");self.assertEqual(d["manual_actor"],"a")
        p=s["positions"]["a"][:]
        for dx,dy in grid.DIRS:
            if grid.legal((p[0]+dx,p[1]+dy),sc.terrain(l.w)|{tuple(q) for k,q in s["positions"].items() if k!="a"},sc.dimensions(s)):break
        self.assertTrue(l.command({"action":"move_intent","direction":[dx,dy]}))
        for _ in range(4):l.step()
        self.assertNotEqual(s["positions"]["a"],p)
        self.assertEqual(l.snapshot(render=True)["endurance"]["manual_actor"],"a")
        l.command({"action":"aim","direction":[1,0]})
        self.assertTrue(l.command({"action":"guard"}))
        self.assertGreater(d["shield"]["a"]["until"],s["tick"])
        self.assertTrue(l.command({"action":"observer_takeover"}))
        self.assertEqual(l.observer,"duel");self.assertNotIn("manual_actor",d)
    def test_release_metadata(self):
        l=Lab(lobby=True,seed=42);self.assertTrue(l.enter("raid_world_shield"))
        s=sc.state(l.w);r=s["raid_ritual"]
        r["release_center"]=[1250,1000];r["release_start"]=10;r["release_until"]=40
        v=raid_arena.ritual_view(s)
        self.assertEqual(v["release_center"],[1250,1000]);self.assertEqual(v["release_start"],10)
        r["finished"]=True;r["released_cells"]=[[1250,1000]];s["tick"]=41
        en.ritual(l.w,s);self.assertEqual(r["released_cells"],[])
    def test_species_survival(self):
        l=Lab(lobby=True,seed=42);self.assertTrue(l.enter("open_survival_species"))
        s=sc.state(l.w);self.assertEqual(sc.dimensions(s),(2500,2000))
        self.assertFalse(s["survival"]["auto"])
        self.assertTrue(any(l.w.characters[c].species!="human" for c in s["multi_species"]))
        for _ in range(40):l.step()
        self.assertEqual(s["tick"],40)
