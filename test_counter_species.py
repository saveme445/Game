import unittest
from godot_bridge import Lab
import spatial_combat as sc,combat_core,hunt,arena_monsters
class CounterSpecies(unittest.TestCase):
    def test_resistance(self):
        lab=Lab(lobby=True);lab.command({"action":"lab_monster","id":"spellhunter"});lab.enter("solo")
        h=hunt.state(lab.w)
        self.assertEqual(h["beast_hp"],105)
        self.assertEqual(combat_core.beast_damage(lab.w,h,"a",20,kind="magic_strike"),14)
        self.assertEqual(combat_core.beast_damage(lab.w,h,"a",20),20)
    def test_pursuit_in_recovery(self):
        lab=Lab(lobby=True);lab.command({"action":"lab_monster","id":"spellhunter"});lab.enter("solo")
        s=sc.state(lab.w);s["ready"]["beast"]=20;before=tuple(s["beast"]);lab.step()
        self.assertNotEqual(before,tuple(s["beast"]));self.assertIsNone(s["swing"])
    def test_default_unchanged(self):
        lab=Lab(lobby=True);lab.enter("solo");self.assertEqual(hunt.state(lab.w)["beast_hp"],75)
