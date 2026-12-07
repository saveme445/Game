import json
import random
import unittest
from observer import starter_world
from game import HOME,WILD,Character
from walk_scene import layout, interaction_choices, still_feasible, FIELD_GATE, seed_existing_crops
from weather_model import luck_signal, weather_probabilities
from region_bootstrap import WEATHER
from skill_model import practice_gain,progression_tier,rare_realm_probability,realm_breakthrough

class PlayabilityProgressionTests(unittest.TestCase):
    def setUp(self):
        self.world=starter_world(42,mapped=True,survival=True)

    def test_contextual_hint_and_target(self):
        seed_existing_crops(self.world)
        s=layout(self.world,HOME)
        self.assertEqual(interaction_choices(self.world,s,(13,12),"a")[0]["kind"],"field")
        door=s["doors"][WILD]
        opts=interaction_choices(self.world,s,(door[0],door[1]-1),"a")
        self.assertEqual(opts[0]["id"],WILD)
        self.assertIn("荒野",opts[0]["label"])
        self.assertEqual(interaction_choices(self.world,s,(29,0),"a"),[])
        self.assertEqual(interaction_choices(self.world,s,(13,12),"Observer"),[])

    def test_concurrent_player_actions_revalidate(self):
        w=self.world
        snapshot=w.dumps()
        self.assertTrue(w.act("a",{"action":"eat"})["ok"])
        self.assertNotEqual(snapshot,w.dumps())
        self.assertTrue(still_feasible(w,snapshot,"b",{"action":"rest"},"a"))
        self.assertFalse(still_feasible(w,snapshot,"a",{"action":"rest"},"a"))
        self.assertFalse(still_feasible(w,snapshot,"b",{"action":"move","destination":"fake"},"a"))
        self.assertTrue(w.act("b",{"action":"eat"})["ok"])
        self.assertFalse(still_feasible(w,snapshot,"b",{"action":"eat"},"a"))
        self.assertTrue(w.act("b",{"action":"move","destination":WILD})["ok"])
        self.assertFalse(still_feasible(w,snapshot,"b",{"action":"rest"},"a"))

    def test_single_resident_extreme_weather(self):
        self.assertEqual(luck_signal([0]),-1)
        self.assertEqual(luck_signal([100]),1)
        self.assertEqual(luck_signal([0,100]),0)
        self.assertEqual(luck_signal([]),0)
        bad=sum(p for p,e in zip(weather_probabilities(WEATHER,[0]),WEATHER) if e[1]<1)
        good=sum(p for p,e in zip(weather_probabilities(WEATHER,[100]),WEATHER) if e[1]>1)
        self.assertGreater(bad,.85)
        self.assertGreater(good,.85)
        self.assertEqual(weather_probabilities(WEATHER,[0]),weather_probabilities(WEATHER,[0]*10))

    def test_slow_learning_and_breakthrough(self):
        c=Character.create("t","Tester",random.Random(1))
        self.assertLess(practice_gain(c,"farming",60),.31)
        self.assertEqual(progression_tier(89,5000,4,True),"learning")
        self.assertEqual(progression_tier(90,1500),"ordinary")
        self.assertEqual(progression_tier(99,5000,2,True),"ordinary")
        self.assertEqual(progression_tier(98,3000,3,True),"advanced")
        self.assertEqual(realm_breakthrough("advanced",0,verified_trial=True),"realm")
        self.assertEqual(realm_breakthrough("learning",0,verified_opportunity=True,draw=.0005),"realm")
        self.assertEqual(realm_breakthrough("learning",0,verified_opportunity=True,draw=.002),"learning")
        self.assertEqual(realm_breakthrough("learning",100,draw=0),"learning")
        self.assertEqual(rare_realm_probability(0),.001)

if __name__=="__main__":
    unittest.main()
