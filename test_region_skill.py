import random
import unittest
from game import Character
from region_bootstrap import bootstrap, AREAS
from skill_model import practice_gain, performance, spell_readiness

class RegionSkillTests(unittest.TestCase):
    def test_seeded_prehistory(self):
        w=bootstrap(42)
        self.assertEqual(w,bootstrap(42))
        self.assertNotEqual(w["history"],bootstrap(43)["history"])
        self.assertEqual(len(w["regions"]),35)
        self.assertEqual(len(w["history"]),16)
        self.assertGreater(AREAS["CENTRUM"],AREAS["WEST"])
        self.assertGreater(AREAS["WEST"],AREAS["EAST"])
        for r in w["regions"].values():
            if r["geography"]=="CENTRUM": self.assertEqual(r["controller"],"EAST")
            self.assertGreaterEqual(r["food"],0)
            c=r["crop_snapshot"]
            self.assertEqual(c["growing"]+c["ready"],c["cleared"])
        self.assertTrue(any(r["crop_snapshot"]["growing"] for r in w["regions"].values()))
        with self.assertRaises(ValueError): bootstrap(42,3)

    def test_food_ledger(self):
        for seed in (42,123,2026):
            w=bootstrap(seed)
            for h in w["history"]:
                self.assertEqual(h["stock_before"]+h["gross"]-h["consumed"],h["stock_after"])
                self.assertGreaterEqual(h["unmet_food"],0)
                self.assertLessEqual(h["tax"],h["gross"])
            self.assertTrue(all(v>=0 for v in w["treasury_food"].values()))

    def test_skill_and_interest_separate(self):
        c=Character.create("a","A",random.Random(1),interests={"walking":100})
        weak=performance(c,"farming",{"END":1})
        c.skills["farming"]=80
        self.assertGreater(performance(c,"farming",{"END":1}),weak)
        self.assertGreater(practice_gain(c,"farming",60),0)
        self.assertEqual(practice_gain(c,"farming",60,effort=0),0)
        c.skills["farming"]=100
        self.assertEqual(practice_gain(c,"farming",60),0)

    def test_spell_gates(self):
        c=Character.create("a","A",random.Random(1))
        bad=spell_readiness(c,.9,{"heat":.2,"shape":1},{"heat":.5},5)
        self.assertFalse(bad["feasible"])
        good=spell_readiness(c,.9,{"heat":.8,"shape":1},{"heat":.5},5)
        self.assertTrue(good["feasible"])
        self.assertGreater(good["intensity_factor"],0)
        self.assertFalse(spell_readiness(c,1,{"heat":1},{"heat":.5},100)["feasible"])

if __name__=="__main__":
    unittest.main()
