import unittest
from godot_bridge import Lab
import spatial_combat as sc, hunt, parallel_magic as magic

class ResponsiveCombat(unittest.TestCase):
    def setup_lab(self):
        lab=Lab();s=sc.state(lab.w)
        s["positions"]={"a":[10,15],"b":[20,15]}
        s["beast"]=[15,15];s["ready"]["beast"]=1000
        return lab,s
    def test_move_during_heavy_and_cast(self):
        lab,s=self.setup_lab()
        self.assertTrue(lab.command({"action":"hunt_heavy"}))
        self.assertTrue(lab.command({"action":"magic","spell":"enchant"}))
        lab.command({"action":"move_intent","direction":[1,0]})
        for _ in range(3):lab.step()
        self.assertGreater(s["positions"]["a"][0],10)
        self.assertIn("a",s["pending"])
        self.assertGreater(lab.move_attack_ticks,0)
        self.assertIn("a",magic.init(s)["casting"])
        lab.command({"action":"move_intent","direction":[0,0]})
        pos=list(s["positions"]["a"])
        for _ in range(3):lab.step()
        self.assertEqual(s["positions"]["a"],pos)
    def test_early_mash_ignored_late_buffer_one(self):
        lab,s=self.setup_lab();lab.command({"action":"hunt_strike"})
        for _ in range(5):self.assertFalse(lab.command({"action":"hunt_strike"}))
        self.assertEqual(sc.queued(lab.w,"a"),[])
        for _ in range(7):lab.step()
        self.assertTrue(lab.command({"action":"hunt_strike"}))
        self.assertFalse(lab.command({"action":"hunt_heavy"}))
        for _ in range(3):lab.step()
        self.assertEqual(s["pending"]["a"]["chain"],2)
    def test_hits_follow_moving_origin_and_hit_npc(self):
        lab,s=self.setup_lab();s["positions"]["b"]=[13,15]
        # Isolate hit geometry from autonomous fleeing. Retaliation is tested separately.
        s["move_ready"]["b"]=1000
        hp=lab.w.characters["b"].hp
        lab.command({"action":"hunt_heavy"})
        lab.command({"action":"move_intent","direction":[1,0]})
        lab.step();lab.command({"action":"move_intent","direction":[0,0]})
        for _ in range(7):lab.step()
        self.assertLess(lab.w.characters["b"].hp,hp)
        self.assertEqual(s["hostile"]["b"],"a")
        self.assertTrue(any(e["type"]=="human_spatial_hit" for e in lab.w.life_events))
    def test_after_beast_death_can_move(self):
        lab,s=self.setup_lab();hunt.state(lab.w)["beast_hp"]=0
        self.assertTrue(lab.command({"action":"move_intent","direction":[1,0]}))
        lab.step();self.assertEqual(s["positions"]["a"],[11,15])

    def test_npc_can_retaliate_and_killed_beast_does_not_protect_player(self):
        lab,s=self.setup_lab();hunt.state(lab.w)["beast_hp"]=0
        s["positions"]["b"]=[11,15]
        s["facing"]["a"]=[1,0]
        hp=lab.w.characters["a"].hp
        self.assertTrue(lab.command({"action":"hunt_strike"}))
        for _ in range(18):lab.step()
        self.assertLess(lab.w.characters["a"].hp,hp)
        self.assertTrue(any(e["type"]=="human_spatial_hit" and e["actor"]=="b" for e in lab.w.life_events))
    def test_npc_can_move_out_of_attack(self):
        lab,s=self.setup_lab();s["positions"]["b"]=[13,15]
        hp=lab.w.characters["b"].hp
        self.assertTrue(lab.command({"action":"hunt_heavy"}))
        lab.step()
        self.assertNotEqual(s["positions"]["b"],[13,15])
        # An unoccupied cell cannot be struck regardless of original target.
        s["positions"]["b"]=[20,15]
        for _ in range(7):lab.step()
        self.assertEqual(lab.w.characters["b"].hp,hp)
