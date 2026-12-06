import random
import unittest
from game import ATTRIBUTES, Character, HOME, WILD, World, normalize_interests


class WorldTests(unittest.TestCase):
    def setUp(self):
        rng = random.Random(42)
        self.a = Character.create('a', 'A', rng)
        self.b = Character.create('b', 'B', rng)
        self.w = World([self.a, self.b])

    def act(self, action, **kwargs):
        return self.w.act('a', {'action': action, **kwargs})

    def test_character_schema_and_luck(self):
        self.assertEqual(len(ATTRIBUTES), 43)
        self.assertEqual(self.a.luck, random.Random(42).randint(0, 100))
        self.assertNotIn('luck', self.w.observe('a')['self'])
        self.assertNotIn('luck', self.w.observe('b')['nearby'][0])
        self.assertFalse(self.act('change_luck', delta=100)['ok'])
        self.w.change_luck('a', 100)
        self.assertEqual(self.a.luck, 100)
        self.w.change_luck('a', -101)
        self.assertEqual(self.a.luck, 0)

    def test_interests(self):
        weights = normalize_interests({'stone': 95, 'walk': 5})
        self.assertEqual(weights['walk'], 5)
        self.assertEqual(normalize_interests({'stone': 96, 'walk': 4}), {'stone': 100})
        with self.assertRaises(ValueError):
            normalize_interests({'stone': -1})

    def test_move_gather_and_conservation(self):
        before = self.w.dumps()
        self.assertFalse(self.act('gather', item='stone')['ok'])
        self.assertEqual(before, self.w.dumps())
        self.assertTrue(self.act('move', destination=WILD)['ok'])
        self.assertTrue(self.act('gather', item='stone')['ok'])
        self.assertEqual(self.a.inventory['stone'], 1)
        self.assertEqual(self.w.ground[WILD]['stone'], 19)
        self.assertEqual(self.w.minute, 45)
        self.assertEqual(self.a.stamina, 91)
        self.assertTrue(self.act('drop', item='stone')['ok'])
        self.assertEqual(self.w.ground[WILD]['stone'], 20)

    def test_give_and_eat(self):
        self.assertTrue(self.act('give', item='food', target='b')['ok'])
        self.assertEqual(self.b.inventory['food'], 2)
        self.assertFalse(self.act('eat')['ok'])
        self.assertTrue(self.w.act('b', {'action': 'eat'})['ok'])
        self.assertEqual(self.b.inventory['food'], 1)

    def test_invalid_atomic(self):
        before = self.w.dumps()
        for action in ({'action': 'move', 'destination': 'Other'}, {'action': 'give', 'item': 'food', 'target': []}, {'action': 'pick_up', 'item': 'food', 'quantity': -1}, {'action': 'gather', 'item': []}):
            self.assertFalse(self.w.act('a', action)['ok'])
            self.assertEqual(before, self.w.dumps())

    def test_save_and_observation_copy(self):
        self.act('move', destination=WILD)
        obs = self.w.observe('a')
        obs['self']['inventory']['food'] = 999
        obs['ground']['stone'] = 0
        self.assertEqual(self.a.inventory['food'], 1)
        self.assertEqual(self.w.ground[WILD]['stone'], 20)
        self.assertEqual(World.loads(self.w.dumps()).dumps(), self.w.dumps())

    def test_rest(self):
        self.a.stamina = 0
        self.assertFalse(self.act('move', destination=WILD)['ok'])
        self.assertTrue(self.act('rest')['ok'])
        self.assertEqual(self.a.stamina, 20)


if __name__ == '__main__':
    unittest.main()
