import unittest
from godot_bridge import Lab
import pvp_duel,combat_bt,ranged_combat
class BTTests(unittest.TestCase):
    def test_actor_local_blackboard(self):
        lab=Lab(lobby=True);lab.enter("rival")
        pvp_duel.configure(lab,"lancer","archer","bt","utility","near")
        for _ in range(15):lab.step()
        self.assertGreater(sum(lab.bt_boards["a"].visits.values()),0)
        self.assertEqual(lab.bt_boards["b"].visits,{})
    def test_distinct_flight(self):
        self.assertGreater(ranged_combat.flight_steps({"range_v2":True},"sniper_shot"),ranged_combat.flight_steps({"range_v2":True},"bow_shot"))
