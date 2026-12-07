import unittest
import magic_physics as p,parallel_magic as m,spatial_combat as sc
from godot_bridge import Lab
class PhysicalMagic(unittest.TestCase):
    def test_energy_and_topology(self):
        r=p.compile_fire_arrow(p.FIRE_ARROW)
        self.assertEqual(r["mana"],m.SPELLS["ember"]["mana"])
        self.assertEqual(r["field"]["heat"],7)
        self.assertEqual(r["field"]["volume"],.5)
        self.assertEqual(r["field"]["heat"]/r["field"]["volume"],14)
        with self.assertRaises(ValueError):p.compile_fire_arrow(p.FIRE_ARROW[:-1])
        with self.assertRaises(ValueError):p.compile_fire_arrow(p.FIRE_ARROW,recipe=tuple(reversed(p.FIRE_ARROW)))
        with self.assertRaises(ValueError):p.operation("amplify",p.blank())
        self.assertEqual(p.operation("gas_flow",p.blank())["flow"],[1,0])
        self.assertTrue(p.operation("magic_circle",p.blank())["circle"])
    def test_independent_cast_and_transfer(self):
        lab=Lab();s=sc.state(lab.w);s["positions"]["a"]=[8,9];s["facing"]["a"]=[1,0]
        s["arena_terrain"]=[]
        m.init(s)["known"]["a"]=["fire_source"]
        self.assertTrue(lab.command({"action":"magic","spell":"fire_source"}))
        self.assertFalse(lab.command({"action":"magic","spell":"ember"}))
        for _ in range(5):lab.step()
        row=p.fields(s)[p.tile_key(s,(9,9))]
        self.assertEqual(row["field"]["heat"],4)
        m.init(s)["known"]["a"].append("energy_transfer")
        self.assertTrue(lab.command({"action":"magic","spell":"energy_transfer"}))
        for _ in range(5):lab.step()
        self.assertEqual(p.fields(s)[p.tile_key(s,(9,9))]["field"]["heat"],0)
        self.assertEqual(p.fields(s)[p.tile_key(s,(10,9))]["field"]["heat"],3)
        p.validate(s)
    def test_composite_knowledge_required(self):
        lab=Lab();s=sc.state(lab.w)
        known=m.init(s)["known"]["a"]
        known.remove("fire_source")
        self.assertFalse(lab.command({"action":"magic","spell":"ember"}))
        known.append("fire_source")
        self.assertTrue(lab.command({"action":"magic","spell":"ember"}))

    def test_each_operation_independent_and_no_free_energy(self):
        empty=p.blank()
        hot=p.operation("fire_source",empty)
        self.assertEqual(hot["heat"],4)
        self.assertEqual(empty["heat"],0)
        self.assertEqual(p.operation("energy_transfer",hot)["heat"],3)
        self.assertEqual(p.operation("amplify",hot)["heat"],8)
        dense=p.operation("compress",hot)
        self.assertEqual(dense["heat"],hot["heat"])
        self.assertLess(dense["volume"],hot["volume"])
        shaped=p.operation("reshape",hot)
        self.assertEqual(shaped["heat"],hot["heat"])
        self.assertEqual(shaped["shape"],"arrow")
        for op in ("energy_transfer","amplify","compress","reshape"):
            with self.assertRaises(ValueError):p.operation(op,empty)
    def test_old_ember_knowledge_is_not_enough(self):
        from godot_chapter import Chapter
        import magic_knowledge as k
        ch=Chapter();s=ch.spatial()
        m.init(s)["known"]["a"]=["ember"]
        self.assertNotIn("ember",k.view(s,"a")["known"])
        self.assertFalse(ch.command({"action":"magic","spell":"ember"}))
        self.assertEqual(k.parts_for("ember"),("composition",))
        self.assertEqual(k.parts_for("fire_source"),("practice",))
