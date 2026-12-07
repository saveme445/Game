import unittest
import magic_composition as c,parallel_magic as m,spatial_combat as sc
from godot_bridge import Lab
class CompositionTests(unittest.TestCase):
    def test_exhaustive_masks(self):
        count=0
        for spell,(seq,core,deps) in c.RECIPES.items():
            for known,v in c.variants(spell):
                count+=1
                self.assertLessEqual(set(v["used"]),set(known))
                self.assertEqual(v["full"],len(known)==len(seq))
                self.assertEqual(v["valid"],core in v["used"])
                for op in v["used"]:self.assertLessEqual(set(deps.get(op,())),set(v["used"]))
                self.assertGreaterEqual(v["strength"],0);self.assertLessEqual(v["strength"],1)
                if v["valid"]:self.assertGreater(v["strength"],0)
        self.assertEqual(count,464)
    def test_fire_variants_and_layers(self):
        v=c.plan("ember",["fire_source","gas_flow","reshape"])
        self.assertTrue(v["valid"]);self.assertFalse(v["full"]);self.assertEqual(v["mode"],"ray")
        self.assertEqual(v["range"],4)
        self.assertEqual(c.plan("ember",["fire_source","compress","magic_circle"])["mode"],"field")
        self.assertFalse(c.plan("ember",["gas_flow","reshape","magic_circle"])["valid"])
        g=c.graph("ember",c.RECIPES["ember"][0],{"fire_source":0,"reshape":2})
        self.assertTrue(any(x["via"] for x in g["links"]))
        with self.assertRaises(ValueError):c.graph("ember",c.RECIPES["ember"][0],{"fire_source":2,"reshape":0})
    def test_partial_runtime(self):
        lab=Lab();s=sc.state(lab.w);hero=lab.w.characters["a"]
        m.init(s)["known"]["a"]=["ward","force_field"]
        before=hero.mana
        self.assertTrue(lab.command({"action":"magic","spell":"ward"}))
        for _ in range(9):lab.step()
        self.assertTrue(m.active_effect(s,"a","ward"))
        self.assertGreater(m.ward(s,"a"),.5)
        self.assertEqual(before-hero.mana,1)
    def test_node_runtime(self):
        lab=Lab();s=sc.state(lab.w);s["positions"]["a"]=[8,9];s["facing"]["a"]=[1,0];s["arena_terrain"]=[]
        self.assertTrue(lab.command({"action":"magic","spell":"force_field"}))
        for _ in range(6):lab.step()
        self.assertTrue(any(v["node"]=="force_field" for v in c.view(s)))
        c.validate(s)

    def test_field_variant_energy_and_paid_nodes(self):
        lab=Lab();s=sc.state(lab.w);s["positions"]["a"]=[8,9];s["facing"]["a"]=[1,0];s["arena_terrain"]=[]
        m.init(s)["known"]["a"]=["ember","fire_source","amplify","compress"]
        self.assertEqual(m.cost(s,"a","ember"),5)
        self.assertTrue(m.resolve_ray(lab.w,s,"a","ember"))
        import magic_physics as p
        field=p.fields(s)[p.tile_key(s,(9,9))]["field"]
        self.assertEqual(field["heat"],8);self.assertEqual(field["volume"],.5)
    def test_qualitative_variants(self):
        self.assertEqual(c.plan("stride",["gas_flow"])["mode"],"breeze")
        self.assertEqual(c.plan("frost",["heat_extract"])["mode"],"cooling_ray")
        self.assertEqual(c.plan("enchant",["fire_source","material_bind"])["mode"],"stored_field")
