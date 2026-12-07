import json
import unittest
from agent import choose_thought
from observer import ObserverSession, starter_world
from map_world import MapWorld
from thought_network import attention, new_mind, remember


def declaration(action, mark=0):
    return {"focus":"food","intent":"ask about food","goal":"find dinner",
            "expected":"receive an answer","important_memory":mark,"action":action}


class ThoughtTests(unittest.TestCase):
    def setUp(self):
        self.world=starter_world(42,mapped=True)
        self.session=ObserverSession(self.world)

    def test_private_speech_memory_and_save(self):
        a={"action":"talk","target":"b","text":"Can we share dinner?"}
        e=self.session.act("a",a,"ai",declaration(a))
        self.assertTrue(e["ok"])
        self.assertEqual(self.world.minute,5)
        self.assertEqual(self.world.minds["a"]["intent"],"ask about food")
        self.assertEqual(self.world.minds["b"]["memories"][0]["speech"],a["text"])
        self.assertEqual(self.world.minds["c"]["memories"],[])
        self.assertNotIn("ask about food",json.dumps(self.world.observe("b")))
        self.assertEqual(MapWorld.loads(self.world.dumps()).dumps(),self.world.dumps())
        self.assertIn("AI 宣告",self.session.story())

    def test_limited_attention_and_old_significant_memory(self):
        m=new_mind()
        remember(m,0,{"action":"give","item":"food"},{"ok":True,"message":"given"},"Beren")
        for i in range(1,30):
            remember(m,i*60,{"action":"wait"},{"ok":True,"message":"waited"})
        obs=self.world.observe("a"); obs["minute"]=1800
        ctx=attention(m,obs)
        self.assertEqual(len(ctx["recalled"]),4)
        self.assertIn(1,[x["id"] for x in ctx["recalled"]])
        self.assertEqual(len(m["memories"]),30)

    def test_invalid_actions_and_unknown_memory(self):
        a={"action":"invent_gold"}
        before=dict(self.world.characters["a"].inventory)
        e=self.session.act("a",a,"ai",declaration(a,999))
        self.assertFalse(e["ok"])
        self.assertEqual(self.world.characters["a"].inventory,before)
        self.assertEqual(self.world.minute,0)
        self.assertEqual(len(self.world.minds["a"]["memories"]),1)
        self.assertFalse(self.world.minds["a"]["memories"][0]["ok"])

    def test_proposal_schema_and_no_index(self):
        obs=self.world.observe("a")
        a={"action":"talk","target":"b","text":"Hello."}
        def complete(messages):
            payload=json.loads(messages[-1]["content"])
            self.assertNotIn("allowed_actions",payload)
            self.assertNotIn("luck",payload["observation"]["self"])
            return json.dumps(declaration(a))
        self.assertEqual(choose_thought(obs,complete)["action"],a)
        for bad in ({"action_index":1},declaration({"action":"talk","target":[]}),
                    declaration({"action":"wait","code":"bad"})):
            with self.assertRaises(ValueError):
                choose_thought(obs,lambda m:json.dumps(bad))

    def test_old_save_upgrade(self):
        raw=json.loads(self.world.dumps())
        raw.pop("minds")
        loaded=MapWorld.loads(json.dumps(raw))
        self.assertEqual(set(loaded.minds),set(loaded.characters))

    def test_invalid_speech_is_atomic(self):
        before=self.world.dumps()
        for a in ({"action":"talk","target":"a","text":"Hi"},
                  {"action":"talk","target":"b","text":""},
                  {"action":"talk","target":"b","text":"x"*241}):
            self.assertFalse(self.world.act("a",a)["ok"])
        self.assertEqual(before,self.world.dumps())


if __name__=="__main__":
    unittest.main()
