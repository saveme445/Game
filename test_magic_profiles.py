import unittest,itertools
import magic_composition as c,parallel_magic as m,spatial_combat as sc
from godot_bridge import Lab
class Profiles(unittest.TestCase):
    def test_every_variant_and_full_budget(self):
        for spell,(seq,_,_) in c.RECIPES.items():
            self.assertEqual(c.plan(spell,seq)["metrics"]["mana"],m.SPELLS[spell]["mana"])
            for known,v in c.variants(spell):
                self.assertGreaterEqual(v["metrics"]["mana"],0)
                if v["valid"]:self.assertGreater(v["metrics"]["mana"],0)
                else:self.assertEqual(v["metrics"]["mana"],0)
        self.assertEqual(c.plan("ward",["force_field"])["metrics"]["reduction"],.1)
        self.assertEqual(c.plan("frost",["heat_extract"])["metrics"]["slow"],0)
        self.assertEqual(c.plan("mend",["tissue_repair"])["metrics"]["heal"],1)
    def test_all_ordered_pairs_queue_and_atomic_rejection(self):
        lab=Lab();s=sc.state(lab.w);hero=lab.w.characters["a"]
        hero.mana=100
        for pair in itertools.permutations(c.RECIPES,2):
            m.init(s)["queue"].clear()
            self.assertTrue(m.combo_submit(lab.w,s,"a",list(pair)),pair)
            self.assertEqual(m.init(s)["queue"]["a"],list(pair))
            self.assertFalse(m.combo_submit(lab.w,s,"a",list(pair)))
        m.init(s)["queue"].clear();hero.mana=0
        self.assertFalse(m.combo_submit(lab.w,s,"a",["ward","mend"]))
        self.assertFalse(m.init(s)["queue"])
    def test_actual_chain_and_interrupt(self):
        lab=Lab();s=sc.state(lab.w);hero=lab.w.characters["a"];hero.hp=50
        self.assertTrue(lab.command({"action":"magic_combo","spells":["ward","mend"]}))
        for _ in range(24):lab.step()
        self.assertTrue(m.active_effect(s,"a","ward"));self.assertGreaterEqual(hero.hp,60)
        self.assertTrue(lab.command({"action":"magic_combo","spells":["focus","vigor"]}))
        lab.step();m.interrupted(s,"a")
        self.assertFalse(m.init(s)["queue"].get("a"))
