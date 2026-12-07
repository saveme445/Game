import unittest
from godot_bridge import Lab
import spatial_combat as sc, parallel_magic as m, combat_presentation as fx, equipment_model as gear
class BuildTests(unittest.TestCase):
    def test_config_and_kit(self):
        lab=Lab(lobby=True)
        self.assertTrue(lab.command({"action":"lab_preset","id":"arcanist"}))
        self.assertTrue(lab.command({"action":"lab_attributes","values":{"STR":20,"END":40}}))
        self.assertFalse(lab.command({"action":"lab_attributes","values":{"STR":101}}))
        self.assertTrue(lab.command({"action":"lab_kit","id":"spear"}))
        self.assertTrue(lab.command({"action":"lab_kit","id":"greatsword"}))
        self.assertTrue(lab.command({"action":"lab_talent","id":"concentration"}))
        self.assertTrue(lab.enter("solo"))
        s=sc.state(lab.w);c=lab.w.characters["a"]
        self.assertEqual(c.attributes["STR"],20);self.assertEqual(c.mana,100)
        self.assertEqual(gear.object_for(lab.w,s,"a","weapon")["kind"],"greatsword")
        self.assertEqual(len(s["lab_kit_objects"]),1)
        self.assertAlmostEqual(m.effective_capacity(lab.w,s,"a"),m.capacity(c)+8)
        self.assertFalse(lab.command({"action":"lab_attributes","values":{"STR":80}}))
    def test_telegraph_actual_cells(self):
        lab=Lab(lobby=True);lab.enter("solo");s=sc.state(lab.w)
        s["ready"]["beast"]=1000
        self.assertTrue(lab.command({"action":"hunt_heavy"}))
        preview=fx.previews(lab.w,s)[0]["cells"]
        for _ in range(8):lab.step()
        strikes=[e for e in fx.view(s) if e["kind"]=="strike"]
        self.assertEqual(preview,strikes[-1]["cells"])
    def test_observer_moves_and_attacks(self):
        lab=Lab(lobby=True);lab.enter("observe")
        for _ in range(400):
            lab.step()
        self.assertGreater(lab.observer_moves,0)
        self.assertGreater(lab.observer_casts,0)
        self.assertGreater(lab.observer_retreats,0)
