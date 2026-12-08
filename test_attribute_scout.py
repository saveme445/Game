import unittest
from godot_bridge import Lab
import combat_stats as stats,spatial_combat as sc,pvp_duel,duel_field,scout_combat
class AttributeScoutTests(unittest.TestCase):
    def fixture(self):
        l=Lab(lobby=True);l.enter("rival");pvp_duel.configure(l,"sniper","scout","utility","utility","long")
        s=sc.state(l.w);s["terrain_features"]=[];s["terrain_objects"]={};s["arena_terrain"]=[];s["positions"]={"a":[100,100],"b":[125,100]};s["facing"]={"a":[1,0],"b":[-1,0]};return l,s
    def test_health_defense_and_serialization(self):
        l,s=self.fixture();w=l.w;a=w.characters["a"];b=w.characters["b"]
        self.assertEqual(a.max_hp,88);self.assertEqual(b.max_hp,100)
        self.assertEqual(a.hp,a.max_hp)
        self.assertGreater(stats.defense(b),stats.defense(a))
        self.assertLess(stats.mitigate(b),stats.mitigate(a))
        self.assertGreater(stats.attack(b),stats.attack(a))
        import dataclasses
        from game import Character
        self.assertEqual(Character(**dataclasses.asdict(a)).max_hp,a.max_hp)
        before=b.hp;sc.human_hit(w,s,"a","b","normal",1,direct_damage=20)
        self.assertEqual(before-b.hp,round(20*stats.mitigate(b)))
    def test_perception_counter(self):
        l,s=self.fixture();w=l.w
        self.assertTrue(duel_field.conceal(w,s,"a"))
        self.assertGreater(stats.detection_radius(w.characters["a"],w.characters["b"]),25)
        self.assertFalse(duel_field.hidden(w,s,"a","b"))
        self.assertIn("a",[r["id"] for r in pvp_duel.view(l,"b")["people"]])
        s["positions"]["b"]=[170,100]
        self.assertTrue(duel_field.hidden(w,s,"a","b"))
        self.assertNotIn("a",[r["id"] for r in pvp_duel.view(l,"b")["people"]])
        self.assertFalse(scout_combat.blink(w,s,"b","a"))
    def test_blink_cost_and_cooldown(self):
        l,s=self.fixture();w=l.w;b=w.characters["b"];before=b.mana
        self.assertTrue(duel_field.conceal(w,s,"a"))
        self.assertTrue(scout_combat.blink(w,s,"b","a"))
        self.assertEqual(s["positions"]["b"],[99,100]);self.assertEqual(b.mana,before-14)
        self.assertFalse(scout_combat.blink(w,s,"b","a"))
    def test_low_attributes(self):
        l,s=self.fixture();w=l.w;w.characters["a"].attributes["AGI"]=20
        self.assertFalse(duel_field.conceal(w,s,"a"))
        self.assertEqual(stats.shadow_steps(w.characters["a"]),1)
        w.characters["b"].attributes["MANA_CTL"]=20
        self.assertFalse(scout_combat.blink(w,s,"b","a"))
    def test_obstacle_blocks_blink(self):
        l,s=self.fixture();w=l.w
        s["terrain_objects"]={"112,100":{"tile":[112,100],"height":8,"kind":"rock","hp":120}}
        self.assertFalse(scout_combat.blink(w,s,"b","a"))
