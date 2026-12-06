import unittest
from weather_model import *
from region_bootstrap import WEATHER
from skill_model import practice_luck_factor,rare_realm_probability,realm_breakthrough

class LuckRevisionTests(unittest.TestCase):
    def test_residue(self):
        self.assertEqual(residue_duration(0),180)
        self.assertEqual(residue_duration(1),100*365*24*60)
        self.assertIsNone(leave_trace(100,1,0))
        t=leave_trace(0,0,0)
        self.assertEqual(trace_strength(t,0),1)
        self.assertEqual(trace_strength(t,90),.25)
        self.assertEqual(trace_strength(t,180),0)
        self.assertEqual(regional_residue({"a":t},0,["a"]),0)
        self.assertEqual(regional_residue({"a":t},0),1)
        self.assertEqual(weather_probabilities(WEATHER,residue=1),weather_probabilities(WEATHER,[0]))
    def test_miracle(self):
        self.assertEqual(rare_realm_probability(0),.001)
        self.assertEqual(rare_realm_probability(100,1,1),0)
        self.assertAlmostEqual(rare_realm_probability(0,1,1),.35)
        self.assertAlmostEqual(rare_realm_probability(100,1,1,1),.35)
        self.assertEqual(realm_breakthrough("learning",0,verified_opportunity=True,draw=.0005),"realm")
        self.assertEqual(realm_breakthrough("learning",100,verified_opportunity=True,draw=0),"learning")
        self.assertEqual(realm_breakthrough("advanced",100,verified_trial=True),"realm")
        self.assertEqual(practice_luck_factor(0,.5),0)
        self.assertGreater(practice_luck_factor(100,.5),2)
        self.assertGreater(practice_luck_factor(100),practice_luck_factor(0))

if __name__=="__main__": unittest.main()
