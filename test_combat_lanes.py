import unittest
from godot_bridge import Lab
import spatial_combat as sc,lab_observer,combat_core,hunt
class CombatLanes(unittest.TestCase):
    def test_three_lanes(self):
        lab=Lab(lobby=True);lab.command({"action":"lab_preset","id":"spellblade"});lab.command({"action":"lab_kit","id":"short_sword"});lab.enter("observe")
        for _ in range(250):lab.step()
        self.assertGreater(lab.observer_moves,0)
        self.assertGreater(lab.parallel_ticks,0)
    def test_monsters(self):
        for key,hp in (("elder",120),("stalker",65)):
            lab=Lab(lobby=True);self.assertTrue(lab.command({"action":"lab_monster","id":key}));lab.enter("solo")
            self.assertEqual(lab.snapshot()["beast_hp"],hp)
            self.assertEqual(lab.snapshot()["beast_max"],hp)
            for _ in range(60):lab.step()
            self.assertGreater(sc.state(lab.w)["beast_moves"],0)
    def test_shadow_and_knockback(self):
        lab=Lab(lobby=True);lab.command({"action":"lab_kit","id":"dagger"});lab.enter("solo")
        s=sc.state(lab.w);s["positions"]["a"]=[11,9];s["beast"]=[13,9];s["beast_facing"]=[-1,0]
        s["swing"]={"cells":[[11,9]],"tile":[11,9],"due":9}
        self.assertTrue(lab.command({"action":"shadow_step"}));self.assertEqual(s["positions"]["a"],[14,9]);self.assertGreater(s["beast_open"],s["tick"])
        self.assertFalse(lab.command({"action":"shadow_step"}))
        self.assertTrue(sc.rear([13,9],[14,9],[-1,0]))
        self.assertFalse(sc.rear([13,9],[13,10],[-1,0]))
        self.assertTrue(sc.knockback(lab.w,s,"a","beast"));self.assertEqual(s["beast"],[12,9])
