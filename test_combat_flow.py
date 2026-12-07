import unittest
from godot_bridge import Lab
import spatial_combat as sc
import physical_techniques as tech
class FlowTests(unittest.TestCase):
    def test_zero_stamina_basic_and_wrong_weapon(self):
        lab=Lab(lobby=True);lab.enter("solo");c=lab.w.characters["a"];c.stamina=0
        self.assertFalse(lab.command({"action":"spear_stop"}))
        self.assertTrue(lab.command({"action":"hunt_strike"}));self.assertEqual(c.stamina,0)
        lab.step();self.assertGreater(c.stamina,0)
    def test_all_new_actions(self):
        for verb,r in tech.TECHNIQUES.items():
            with self.subTest(verb=verb):
                lab=Lab(lobby=True);lab.command({"action":"lab_kit","id":r[0]});lab.enter("solo")
                self.assertTrue(lab.command({"action":verb}))
                self.assertEqual(sc.state(lab.w)["pending"]["a"]["verb"],verb)
