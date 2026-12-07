import unittest
from hunt_trial import HuntEncounter
from game import HOME, WILD
from hunt_threat import NAME_ZH, NAME_EN

class HuntTrialTests(unittest.TestCase):
    def test_canonical_names_and_target(self):
        self.assertEqual((NAME_ZH,NAME_EN),("棘脊獵獸","Ridgeback Hunter"))
        self.assertEqual(HuntEncounter(45).target(),"warrior")
        self.assertEqual(HuntEncounter(100).target(),"player")
        e=HuntEncounter(45)
        e.party["warrior"].hp=0
        self.assertEqual(e.target(),"hunter")
    def test_invalid_actions_atomic(self):
        e=HuntEncounter()
        before=e.summary()
        self.assertFalse(e.step("invent"))
        self.assertEqual(before,e.summary())
        e.player.stamina=0
        self.assertFalse(e.step("heavy"))
        self.assertIn("recover",e.available())
    def test_guard_and_resource_bounds(self):
        a,b=HuntEncounter(100),HuntEncounter(100)
        self.assertTrue(a.step("guard"))
        self.assertTrue(b.step("recover"))
        self.assertGreater(a.player.hp,b.player.hp)
        self.assertEqual(a.last_target,"player")
        self.assertEqual(a.round,1)
        self.assertFalse(a.guarding)
    def test_victory_and_no_duplicate_loot(self):
        e=HuntEncounter(100)
        e.beast_hp=1
        for _ in range(20):
            if e.status!="active": break
            e.step("attack" if "attack" in e.available() else "recover")
        self.assertEqual(e.status,"victory")
        self.assertEqual(len(e.loot),2)
        self.assertFalse(e.step("attack"))
        self.assertEqual(len(e.loot),2)
    def test_death_and_retarget(self):
        e=HuntEncounter(100)
        e.player.hp=1
        self.assertTrue(e.step("recover"))
        self.assertEqual(e.status,"dead")
        self.assertEqual(e.fallen[0]["id"],"player")
        self.assertFalse(e.step("recover"))
    def test_retreat_and_replay(self):
        a,b=HuntEncounter(100,7),HuntEncounter(100,7)
        for e in (a,b):
            for _ in range(15):
                if e.status!="active": break
                e.step("flee" if "flee" in e.available() else "recover")
        self.assertEqual(a.summary(),b.summary())
        self.assertEqual(a.log,b.log)
        self.assertEqual(a.status,"retreated")
        self.assertEqual(a.player.location,HOME)
        self.assertFalse(a.step("attack"))
    def test_complete_seeded_battles(self):
        for seed in range(12):
            e=HuntEncounter(45,seed)
            for _ in range(100):
                if e.status!="active": break
                e.step("attack" if "attack" in e.available() else "recover")
                for c in e.party.values():
                    self.assertTrue(0<=c.hp<=100)
                    self.assertTrue(0<=c.stamina<=c.max_stamina)
            self.assertNotEqual(e.status,"active")

if __name__=="__main__":
    unittest.main()
