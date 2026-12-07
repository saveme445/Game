import unittest
from godot_bridge import Lab
import spatial_combat as sc, hunt
class LabEntry(unittest.TestCase):
    def test_lobby_catalog_and_solo_attack(self):
        lab=Lab(lobby=True)
        self.assertTrue(lab.snapshot()["lobby"])
        self.assertIn("技能",lab.snapshot()["catalog"])
        self.assertFalse(lab.command({"action":"hunt_strike"}))
        for _ in range(15):lab.step()
        self.assertEqual(lab.snapshot()["tick"],0)
        self.assertTrue(lab.command({"action":"enter","scenario":"solo"}))
        hp=lab.w.characters["a"].hp
        for _ in range(60):lab.step()
        self.assertLess(lab.w.characters["a"].hp,hp)
        self.assertEqual(hunt.state(lab.w)["beast_target"],"a")
    def test_rival_initiates_without_player_hit(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"rival"})
        hp=lab.w.characters["a"].hp
        for _ in range(60):lab.step()
        self.assertLess(lab.w.characters["a"].hp,hp)
    def test_turn_changes_pending_attack(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"solo"})
        s=sc.state(lab.w);s["beast"]=[7,9];s["ready"]["beast"]=1000
        lab.command({"action":"hunt_heavy"})
        lab.command({"action":"turn","amount":1})
        for _ in range(2):lab.step()
        lab.command({"action":"turn","amount":1})
        self.assertEqual(s["pending"]["a"]["facing"],[-1,0])
        self.assertEqual(s["pending"]["a"]["spin"],2)
        hp=hunt.state(lab.w)["beast_hp"]
        for _ in range(8):lab.step()
        self.assertLess(hunt.state(lab.w)["beast_hp"],hp)
    def test_special_success_and_failure(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"solo"})
        s=sc.state(lab.w);s["beast"]=[10,9];s["ready"]["beast"]=1000
        self.assertTrue(lab.command({"action":"special","mode":"sequence"}))
        for v in ("hunt_strike","hunt_heavy","guard"):self.assertTrue(lab.command({"action":v}))
        self.assertTrue(s["pending"]["a"]["special"])
        for _ in range(15):lab.step()
        self.assertTrue(lab.command({"action":"special","mode":"rhythm"}))
        self.assertFalse(lab.command({"action":"hunt_strike"}))
        self.assertGreater(s["stagger"]["a"],s["tick"])
    def test_rhythm_success(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"solo"})
        s=sc.state(lab.w);s["beast"]=[10,9];s["ready"]["beast"]=1000
        self.assertTrue(lab.command({"action":"special","mode":"rhythm"}))
        for count,v in ((8,"hunt_strike"),(10,"guard"),(10,"hunt_heavy")):
            for _ in range(count):lab.step()
            self.assertTrue(lab.command({"action":v}))
        self.assertTrue(s["pending"]["a"]["special"])

    def test_normal_npc_strike_has_no_faction_immunity(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"group"})
        s=sc.state(lab.w)
        self.assertIn("b",s["positions"])
        # A strike aimed at the beast still hits any person in its actual cells.
        s["positions"]["a"]=[9,9];s["positions"]["b"]=[8,9]
        s["beast"]=[10,9];s["ready"]["beast"]=1000
        s["move_ready"]["a"]=1000;s["move_ready"]["b"]=1000
        hp=lab.w.characters["a"].hp
        self.assertTrue(sc.action(lab.w,"b","hunt_heavy",(1,0)))
        for _ in range(8):lab.step()
        self.assertLess(lab.w.characters["a"].hp,hp)
        self.assertEqual(s["hostile"]["a"],"b")
