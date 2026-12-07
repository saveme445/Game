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
    def test_direction_commitment_and_buffer(self):
        w,s=self.setup_world();hp=hunt.state(w)["beast_hp"]
        self.assertTrue(sc.action(w,"a","hunt_strike",(-1,0)))
        self.assertFalse(sc.move(w,"a",0,1))
        self.assertFalse(sc.action(w,"a","hunt_evade"))
        for _ in range(4):sc.tick(w,"a")
        self.assertEqual(hunt.state(w)["beast_hp"],hp)
        s["tick"]=6
        self.assertTrue(sc.toggle_lock(w,"a"))
        self.assertTrue(sc.submit(w,"a","hunt_strike"))
        self.assertEqual(len(sc.queued(w,"a")),1)
        for _ in range(4):sc.tick(w,"a")
        self.assertEqual(s["pending"]["a"]["chain"],2)
        for _ in range(3):sc.tick(w,"a")
        self.assertLess(hunt.state(w)["beast_hp"],hp)
    def test_dodge_window_and_sweep(self):
        w,s=self.setup_world();hp=w.characters["a"].hp
        s["swing"]={"target":"a","tile":[10,15],"cells":[[10,15],[8,15]],"due":1,"kind":"橫掃"}
        self.assertTrue(sc.action(w,"a","hunt_evade",(-1,0)))
        sc.tick(w,"a")
        self.assertEqual(w.characters["a"].hp,hp)
        self.assertFalse(sc.action(w,"a","hunt_strike"))
    def test_directional_guard_and_stamina(self):
        a,s=self.setup_world();b,q=self.setup_world()
        for w,z,facing in ((a,s,(1,0)),(b,q,(-1,0))):
            self.assertTrue(sc.action(w,"a","guard",facing))
            z["swing"]={"target":"a","tile":[10,15],"due":1}
            sc.tick(w,"a")
        self.assertGreater(a.characters["a"].hp,b.characters["a"].hp)
        self.assertFalse(sc.move(b,"a",-1,0))
    def test_area_matches_geometry(self):
        self.assertEqual(sc.attack_cells((10,10),(1,0),1),{(11,10)})
        self.assertEqual(sc.attack_cells((10,10),(1,0),2,True),{(11,10),(12,10),(11,9),(11,11)})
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

    def test_fifo_commitment_and_limit(self):
        w,s=self.setup_world()
        self.assertTrue(sc.submit(w,"a","hunt_strike"))
        for verb in ("hunt_strike","hunt_heavy","guard","hunt_evade"):
            self.assertTrue(sc.submit(w,"a",verb))
        self.assertFalse(sc.submit(w,"a","hunt_strike"))
        self.assertEqual([c["verb"] for c in sc.queued(w,"a")],["hunt_strike","hunt_heavy","guard","hunt_evade"])
        self.assertFalse(sc.move(w,"a",0,1))
        saved=MapWorld.loads(w.dumps())
        self.assertEqual(sc.queued(saved,"a"),sc.queued(w,"a"))
        for _ in range(10):sc.tick(w,"a")
        self.assertEqual(s["pending"]["a"]["chain"],2)
        self.assertEqual([c["verb"] for c in sc.queued(w,"a")],["hunt_heavy","guard","hunt_evade"])
    def test_single_press_leaves_time_to_react(self):
        w,s=self.setup_world()
        self.assertTrue(sc.submit(w,"a","hunt_strike"))
        for _ in range(10):sc.tick(w,"a")
        self.assertEqual(sc.queued(w,"a"),[])
        self.assertEqual(sc.stage(w,"a"),"可行動")
        self.assertTrue(sc.move(w,"a",-1,0))
    def test_queue_interrupted_on_hit(self):
        w,s=self.setup_world()
        self.assertTrue(sc.submit(w,"a","hunt_strike"))
        self.assertTrue(sc.submit(w,"a","hunt_heavy"))
        s["swing"]={"target":"a","tile":[10,15],"due":1}
        sc.tick(w,"a")
        self.assertEqual(sc.queued(w,"a"),[])
        self.assertNotIn("a",s["pending"])
