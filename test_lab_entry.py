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
        s=sc.state(lab.w);s["beast"]=[9,9];s["ready"]["beast"]=1000
        self.assertFalse(lab.command({"action":"special","mode":"sequence"}))
        lab.w.characters["a"].hp=25
        self.assertTrue(lab.command({"action":"special","mode":"sequence"}))
        pattern=list(s["special_attempt"]["a"]["pattern"])
        for key in pattern:
            for _ in range(6):lab.step()
            self.assertTrue(lab.command({"action":"special_press","key":key}))
        self.assertTrue(s["pending"]["a"]["special"])
        for _ in range(15):lab.step()
        self.assertFalse(lab.command({"action":"special","mode":"rhythm"}))
        # Independent fixture: premature input fails and consumes the emergency chance.
        other=Lab(lobby=True);other.enter("solo");other.w.characters["a"].hp=25
        ss=sc.state(other.w)
        self.assertTrue(other.command({"action":"special","mode":"rhythm"}))
        self.assertFalse(other.command({"action":"special_press","key":"J"}))
        self.assertGreater(ss["stagger"]["a"],ss["tick"])
        self.assertIn("a",ss["commit_desperate"])
    def test_rhythm_success(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"solo"})
        s=sc.state(lab.w);s["beast"]=[9,9];s["ready"]["beast"]=1000
        lab.w.characters["a"].hp=25
        self.assertTrue(lab.command({"action":"special","mode":"rhythm"}))
        pattern=list(s["special_attempt"]["a"]["pattern"])
        for key in pattern:
            for _ in range(8):lab.step()
            self.assertTrue(lab.command({"action":"special_press","key":key}))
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
