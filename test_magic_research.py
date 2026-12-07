import unittest
import magic_research as r,magic_fusion as f,parallel_magic as m,spatial_combat as sc
from godot_bridge import Lab
class ResearchTests(unittest.TestCase):
    def test_compile_and_model_boundary(self):
        lab=Lab();s=sc.state(lab.w);known=m.init(s)["known"]["a"]
        nodes=f.RECIPES["mist"]["nodes"]+["feedback"]
        review=r.compile_nodes(nodes,known);p=r.default_selection(review)
        self.assertEqual(p["mana"],10);self.assertEqual(p["duration"],1)
        self.assertEqual(p["id"],r.default_selection(r.compile_nodes(list(reversed(nodes)),known))["id"])
        self.assertIsNone(r.select(review,{"candidate":"invented","name":"x","story":"x"}))
        self.assertIsNone(r.select(review,{"candidate":p["id"],"name":"x","story":"x","mana":0}))
        self.assertEqual(r.select(review,{"candidate":p["id"],"name":"雲幕","story":"水霧擴散"})["mana"],10)
        self.assertEqual(r.compile_nodes(nodes+["tissue_repair"],known)["status"],"unresolved")
        self.assertEqual(r.compile_nodes(["fire_source"]*13,known)["status"],"invalid")
    def test_real_research_cast(self):
        lab=Lab(lobby=True);nodes=f.RECIPES["mist"]["nodes"]+["feedback"]
        self.assertTrue(lab.command({"action":"research_preview","nodes":nodes}))
        self.assertTrue(lab.command({"action":"enter","scenario":"solo"}))
        s=sc.state(lab.w);hero=lab.w.characters["a"];before=hero.mana
        self.assertTrue(lab.command({"action":"research_cast"}))
        self.assertEqual(hero.mana,before-10)
        due=m.init(s)["casting"]["a"]["due"]
        s["tick"]=due;m.tick(lab.w,s)
        self.assertTrue(f.active(s,(9,9),"mist"))
        self.assertEqual(max(x["until"] for x in f.view(s)),due+60)
    def test_lab_practice(self):
        lab=Lab(lobby=True);lab.enter("rival");s=sc.state(lab.w)
        s["positions"]["b"]=[9,9];s["facing"]["a"]=[1,0]
        self.assertTrue(lab.command({"action":"quick_cut"}))
        self.assertFalse(s.get("practice_counts"))
        for _ in range(3):lab.step()
        self.assertEqual(s["practice_counts"]["a"]["quick_cut"],1)
