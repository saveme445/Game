import unittest
import magic_ring as ring,magic_fusion as f,parallel_magic as m,spatial_combat as sc
from godot_bridge import Lab
class FusionTests(unittest.TestCase):
    def lab(self):
        lab=Lab();s=sc.state(lab.w);s["arena_terrain"]=[];s["positions"]={"a":[8,9],"b":[10,9]};s["facing"]["a"]=[1,0]
        lab.w.settlement["hunt"]["beast_hp"]=0
        return lab,s
    def test_rings(self):
        for n in range(1,13):
            g=ring.geometry(n);self.assertEqual(len(g["points"]),n)
            self.assertEqual(len(g["edges"]),0 if n==1 else 1 if n==2 else n)
        self.assertEqual(ring.geometry(12)["step"],5)
        for n in (0,13,True):
            with self.assertRaises(ValueError):ring.geometry(n)
        with self.assertRaises(ValueError):ring.layout(["ember"])
        with self.assertRaises(ValueError):ring.layout(["fire_source"]*13)
    def test_fusion_knowledge_and_new_effect(self):
        lab,s=self.lab();c=lab.w.characters["a"];c.mana=70
        m.init(s)["known"]["a"]=list(f.RECIPES["mist"]["nodes"])
        self.assertFalse(m.knows(s,"a","ember"))
        self.assertTrue(lab.command({"action":"magic_fusion","spell":"mist"}))
        self.assertEqual(c.mana,61)
        due=m.init(s)["casting"]["a"]["due"]
        s["tick"]=due;m.tick(lab.w,s)
        self.assertTrue(f.active(s,(9,9),"mist"))
        self.assertEqual(len(f.view(s)),6)
        s["tick"]+=50;f.expire(s);self.assertFalse(f.view(s))
    def test_lance_same_target_and_frozen(self):
        lab,s=self.lab();b=lab.w.characters["b"];before=b.hp
        self.assertTrue(f.resolve(lab.w,s,"a","frost_lance"))
        self.assertLess(b.hp,before);self.assertTrue(f.frozen(s,"b"))
        self.assertFalse(sc.move(lab.w,"b",1,0))
        self.assertFalse(sc.execute(lab.w,"b","hunt_evade"))
    def test_mist_blocks_rays_and_ice(self):
        lab,s=self.lab();self.assertTrue(f.resolve(lab.w,s,"a","mist"))
        self.assertFalse(m.resolve_ray(lab.w,s,"a","ember"))
        self.assertTrue(f.resolve(lab.w,s,"a","ice_floor"))
        self.assertTrue(sc.move(lab.w,"a",1,0))
        self.assertGreaterEqual(s["move_ready"]["a"]-s["tick"],4)
        f.validate(s)
    def test_fan_and_shell(self):
        lab,s=self.lab();s["positions"]["b"]=[9,8];before=lab.w.characters["b"].hp
        self.assertTrue(f.resolve(lab.w,s,"a","fire_fan"));self.assertLess(lab.w.characters["b"].hp,before)
        s["positions"]["b"]=[9,9];self.assertTrue(f.resolve(lab.w,s,"a","counter_shell"))
        sc.human_hit(lab.w,s,"b","a","normal",1)
        self.assertGreaterEqual(s["ready"]["b"],s["tick"]+8)
        self.assertFalse(m.active_effect(s,"a","ward"))
        self.assertFalse(m.active_effect(s,"a","counter_shell"))
