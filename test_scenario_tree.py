import unittest
from scenario_tree import start, transition, explore
import manor
from player_ui_logic import dialogue_reply

class ScenarioTreeTests(unittest.TestCase):
    def test_small_tree(self):
        report=explore(seeds=(42,),times=(480,),depth=2,width=4)
        self.assertGreater(report["transitions"],30)
        self.assertIn("obey:ok",report["actions"])
        self.assertIn("foreign_harvest:rejected",report["actions"])
        self.assertIn("refuse:ok",report["actions"])
        self.assertIn("ask:ok",report["actions"])
    def test_interrupted_by_other_has_no_ration(self):
        w=start(42,480)
        d=manor.state(w)["steward"]
        self.assertTrue(w.act("a",{"action":"manor_serve","target":d})["ok"])
        food=w.characters["a"].inventory["food"]
        child,ok=transition(w,("attack",d,{"action":"attack","target":"a"}))
        self.assertTrue(ok)
        self.assertEqual(manor.state(child)["status"],"refused")
        child.advance_time(120)
        self.assertEqual(child.characters["a"].inventory["food"],food)
        self.assertEqual(manor.state(w)["status"],"working")
    def test_dialogue_transport_failure_not_silence(self):
        w=start(42,480)
        class Broken:
            def complete(self,*args): raise TimeoutError("test timeout")
        with self.assertRaises(TimeoutError):
            dialogue_reply(Broken(),w.observe("d"),"Alden","你好",detailed=True)
