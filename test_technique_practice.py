import unittest
from godot_chapter import Chapter
import spatial_combat as sc
class PracticeTests(unittest.TestCase):
    def test_actual_hit_not_keypress(self):
        ch=Chapter();s=ch.spatial();ch.scene()
        s["positions"]["a"]=[16,15];s["positions"]["b"]=[17,15];s["facing"]["a"]=[1,0]
        self.assertTrue(ch.command({"action":"quick_cut"}))
        self.assertNotIn("technique_quick_cut",ch.hero.skills)
        for _ in range(3):sc.tick(ch.w,"a")
        self.assertTrue(any(x.get("type")=="technique_practice" and x.get("skill")=="quick_cut" for x in ch.w.life_events))
