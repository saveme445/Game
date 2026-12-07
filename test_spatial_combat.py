import unittest
from scenario_tree import start
from map_world import MapWorld
import alpha_story,hunt,spatial_combat as sc
from game import WILD
class SpatialCombatTests(unittest.TestCase):
    def setup_world(self):
        w=start(42,480);alpha_story.enable_extended(w);sc.enable(w);w.advance_time(720)
        sc.ensure(w);s=sc.state(w)
        s["positions"]={"a":[10,15],"b":[20,15]}
        s["beast"]=[11,15];s["ready"]["beast"]=1000
        return w,s
    def test_hit_and_miss(self):
        w,s=self.setup_world();h=hunt.state(w);hp=h["beast_hp"]
        self.assertTrue(sc.action(w,"a","hunt_strike"))
        for _ in range(4):sc.tick(w,"a")
        self.assertLess(h["beast_hp"],hp)
        s["tick"]=20;s["beast"]=[15,15];hp=h["beast_hp"]
        self.assertTrue(sc.action(w,"a","hunt_strike"))
        for _ in range(4):sc.tick(w,"a")
        self.assertEqual(h["beast_hp"],hp)
        self.assertEqual(s["flash"]["a"]["text"],"揮空")
    def test_evade_telegraph(self):
        w,s=self.setup_world();hp=w.characters["a"].hp
        s["swing"]={"target":"a","tile":[10,15],"due":1}
        self.assertTrue(sc.action(w,"a","hunt_evade",(-1,0)))
        sc.tick(w,"a")
        self.assertEqual(w.characters["a"].hp,hp)
        self.assertEqual(s["positions"]["a"],[8,15])
    def test_saved_state_and_no_legacy_attacks(self):
        w,s=self.setup_world();self.assertTrue(sc.action(w,"a","hunt_heavy"))
        r=MapWorld.loads(w.dumps())
        self.assertEqual(sc.state(r),s)
        hp=r.characters["a"].hp
        r.advance_time(5)
        self.assertFalse(any(e["type"]=="beast_encounter" for e in r.life_events))
    def test_threat_and_visible_chase(self):
        w,s=self.setup_world();s["beast"]=[15,15];s["ready"]["beast"]=0
        for k in ("STR","CON","SPD","AGI","MANA_OUT"):w.characters["a"].attributes[k]=100
        sc.tick(w,"a")
        self.assertEqual(s["target"],"a")
        self.assertLess(sc.distance(s["beast"],s["positions"]["a"]),5)
