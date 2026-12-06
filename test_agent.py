import json
import random
import unittest
from agent import available_actions, choose_action, compact_observation
from game import Character, World, WILD


class AgentTests(unittest.TestCase):
    def setUp(self):
        rng = random.Random(4)
        self.world = World([Character.create("a","A",rng), Character.create("b","B",rng)])

    def test_same_action_interface_and_private_data(self):
        obs = self.world.observe("b")
        def complete(messages):
            data = json.loads(messages[-1]["content"])
            self.assertNotIn("luck", data["observation"]["self"])
            self.assertNotIn("attributes", data["observation"]["nearby"][0])
            action = next(a for a in data["allowed_actions"] if a["action"] == "move")
            return json.dumps({"action_index": action["action_index"]})
        action = choose_action(obs, complete)
        self.assertTrue(self.world.act("b", action)["ok"])
        self.assertEqual(self.world.observe("b")["location"], WILD)

    def test_invalid_model_response(self):
        obs = self.world.observe("b")
        before = self.world.dumps()
        for raw in ('{"action_index":-1}', '{"action_index":999}', '{"action_index":true}', 'not json', '{"action":"change_luck"}'):
            with self.assertRaises(ValueError):
                choose_action(obs, lambda messages: raw)
        self.assertEqual(before, self.world.dumps())

    def test_actions_are_legal(self):
        obs = self.world.observe("a")
        for action in available_actions(obs):
            clone = World.loads(self.world.dumps())
            self.assertTrue(clone.act("a",action)["ok"], action)

    def test_compact_observation_preserves_values(self):
        obs = self.world.observe("a")
        obs["self"]["attributes"]["STR"] = 90
        compressed = compact_observation(obs)
        for field, spec in compressed["default_fields"].items():
            restored = dict.fromkeys(spec["keys"], spec["value"])
            restored.update(compressed["self"][field])
            self.assertEqual(restored, obs["self"][field])
        self.assertNotIn("luck", compressed["self"])
        self.assertEqual(compressed["self"]["attributes"], {"STR": 90})
        self.assertEqual(obs["self"]["attributes"]["END"], 50)

    def test_feedback(self):
        obs = self.world.observe("b")
        def complete(messages):
            self.assertEqual(json.loads(messages[-1]["content"])["recent_own_results"], [{"message":"Rest completed"}])
            return '{"action_index":0}'
        self.assertEqual(choose_action(obs, complete, [{"message":"Rest completed"}]), {"action":"rest"})


if __name__ == "__main__":
    unittest.main()
