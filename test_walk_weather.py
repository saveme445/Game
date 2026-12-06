import unittest
from observer import starter_world
from game import HOME,WILD
from map_world import MapWorld
from region_bootstrap import WEATHER, bootstrap
from weather_model import weather_probabilities
from walk_scene import layout,step,reachable,seed_existing_crops,spawn_for,SPAWN,FIELD_GATE

class WalkWeatherTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True,survival=True)

    def test_existing_fields(self):
        seed_existing_crops(self.w)
        seed_existing_crops(self.w)
        s=self.w.observe("a")["food_production"]
        self.assertEqual(s["planted"],9)
        self.assertEqual(s["ready"],3)
        self.assertEqual(MapWorld.loads(self.w.dumps()).dumps(),self.w.dumps())

    def test_local_movement_and_portal(self):
        s=layout(self.w,HOME)
        p=s["doors"][WILD]
        action={"action":"move","destination":WILD}
        self.assertFalse(reachable(s,SPAWN,action))
        self.assertTrue(reachable(s,(p[0],p[1]-1),action))
        self.assertEqual(step((p[0],p[1]-1),"down",{p}),(p[0],p[1]-1))
        self.assertEqual(step((0,0),"left"),(0,0))
        self.assertEqual(step((0,0),"right"),(1,0))
        self.assertTrue(self.w.act("a",action)["ok"])
        self.assertNotEqual(spawn_for(self.w,"a",HOME),SPAWN)

    def test_object_and_field_reach(self):
        seed_existing_crops(self.w)
        s=layout(self.w,HOME)
        oid=next(iter(s["objects"]))
        p=s["objects"][oid]
        self.assertTrue(reachable(s,p,{"action":"inspect","object_id":oid}))
        self.assertFalse(reachable(s,SPAWN,{"action":"inspect","object_id":oid}))
        self.assertTrue(reachable(s,FIELD_GATE,{"action":"farm"},self.w))
        self.assertEqual(len(set(s["objects"].values())),len(s["objects"]))

    def test_luck_weights(self):
        neutral=weather_probabilities(WEATHER)
        unlucky=weather_probabilities(WEATHER,[0]*10)
        lucky=weather_probabilities(WEATHER,[100]*10)
        self.assertAlmostEqual(sum(neutral),1)
        bad=lambda p:sum(v for v,e in zip(p,WEATHER) if e[1]<1)
        good=lambda p:sum(v for v,e in zip(p,WEATHER) if e[1]>1)
        self.assertGreater(bad(unlucky),bad(neutral))
        self.assertGreater(bad(neutral),bad(lucky))
        self.assertGreater(good(lucky),good(neutral))
        self.assertEqual(bootstrap(42),bootstrap(42,luck_by_region={}))
        self.assertNotEqual(bootstrap(42),bootstrap(42,luck_by_region={"w_grain":[0]*10}))

if __name__=="__main__":
    unittest.main()
