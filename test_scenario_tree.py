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

    def test_dialogue_response_branches(self):
        import json
        w=start(42,480)
        class Scripted:
            def __init__(self,responses): self.responses=iter(responses); self.calls=0
            def complete(self,messages,schema,n):
                self.calls+=1
                p=json.loads(messages[-1]["content"])
                assert p["message"] in ("為什麼要工作？","滾開","？？xyz")
                assert p["local_facts"]["manor"]["role"]=="steward"
                return json.dumps(next(self.responses),ensure_ascii=False)
        for text in ("為什麼要工作？","滾開","？？xyz"):
            with self.subTest(text=text):
                p=Scripted([{"speak":True,"text":"你到底想說什麼？","reason":"Ask for clarification"}])
                self.assertTrue(dialogue_reply(p,w.observe("d"),"Alden",text,detailed=True)["reply"])
        p=Scripted([{"speak":False,"text":"","reason":"I ignore all conversation"},{"speak":True,"text":"別來煩我。","reason":"I am on duty"}])
        self.assertEqual(dialogue_reply(p,w.observe("d"),"Alden","滾開",detailed=True)["reply"],"別來煩我。")
        self.assertEqual(p.calls,2)
        w.characters["d"].personality["sociability"]=0
        p=Scripted([{"speak":False,"text":"","reason":"I avoid social interaction"}])
        self.assertIsNone(dialogue_reply(p,w.observe("d"),"Alden","？？xyz",detailed=True)["reply"])
        self.assertEqual(p.calls,1)
