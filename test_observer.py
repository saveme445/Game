import unittest
from game import HOME, WILD
from observer import ObserverSession, starter_world


class ObserverTests(unittest.TestCase):
    def test_round_robin_and_takeover(self):
        s=ObserverSession(starter_world(42))
        self.assertEqual([s.next_actor() for _ in range(7)],list("abcdefa"))
        self.assertTrue(all(s.next_actor("b")!="b" for _ in range(15)))

    def test_chronicle_actual_events(self):
        s=ObserverSession(starter_world(42))
        for actor,action,source in (
            ("a",{"action":"give","item":"food","target":"b"},"human"),
            ("b",{"action":"move","destination":WILD},"ai"),
            ("b",{"action":"gather","item":"stone"},"ai")):
            self.assertTrue(s.act(actor,action,source)["ok"])
        self.assertEqual(s.world.minute,55)
        self.assertEqual(s.world.characters["b"].inventory["food"],2)
        self.assertEqual(s.world.characters["b"].inventory["stone"],1)
        self.assertIn("[玩家]",s.story())
        self.assertIn("[AI]",s.story())
        self.assertNotIn("luck",s.story())
        self.assertEqual(len(s.history["b"]),2)

    def test_failed_action_and_history_bound(self):
        s=ObserverSession(starter_world(42))
        self.assertFalse(s.act("a",{"action":"gather","item":"stone"},"test")["ok"])
        self.assertEqual(s.world.minute,0)
        for _ in range(8): s.act("a",{"action":"wait"},"test")
        self.assertEqual(len(s.events),9)
        self.assertEqual(len(s.history["a"]),6)


if __name__=="__main__":
    unittest.main()
