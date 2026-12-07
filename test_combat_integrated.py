import unittest
from snapshot_delta import Stream,apply
from godot_bridge import Lab
import battle_terrain as bt
class IntegratedTests(unittest.TestCase):
    def test_wire(self):
        s=Stream();v,n=apply(None,0,s.encode({"tick":1,"terrain":[1,2],"old":1}))
        frame=s.encode({"tick":2,"terrain":[1,2],"new":2})
        self.assertNotIn("terrain",frame["set"])
        v,n=apply(v,n,frame);self.assertEqual(v,{"tick":2,"terrain":[1,2],"new":2})
        with self.assertRaises(ValueError):apply(v,0,frame)
    def test_cache_revision(self):
        s={"terrain_v2":True,"terrain_objects":{"2,0":{"height":8,"hp":1,"tile":[2,0],"kind":"tree"}},"arena_terrain":[[2,0]],"terrain_rev":0}
        self.assertFalse(bt.visible(s,(0,0),(4,0),100))
        self.assertFalse(bt.visible(s,(0,0),(4,0),100))
        bt.damage(None,s,"a",(2,0),2)
        self.assertTrue(bt.visible(s,(0,0),(4,0),100))
    def test_both_builds(self):
        l=Lab(lobby=True)
        self.assertTrue(l.command({"action":"duel_self","id":"lancer"}))
        self.assertTrue(l.command({"action":"duel_opponent","id":"sniper"}))
        l.enter("pvp_large")
        self.assertEqual(l.duel["builds"],{"a":"lancer","b":"sniper"})
