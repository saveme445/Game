import json
import unittest
from agent import choose_grounded, grounded_choices
from observer import starter_world, ObserverSession
from map_world import MapWorld
from thought_network import new_mind, remember, attention
from origin_assignment import assign_origin, score_table


class GroundedMemoryTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True)

    def test_grounded_targets(self):
        obs=self.w.observe("a")
        choices=grounded_choices(obs)
        self.assertFalse(any(x["action"]["action"]=="gather" for x in choices))
        self.assertTrue(any(x["action"]["action"]=="eat" for x in choices))
        self.w.act("a",{"action":"eat"})
        self.assertFalse(any(x["action"]["action"]=="eat" for x in grounded_choices(self.w.observe("a"))))

    def test_duplicate_speech_is_valid_behavior(self):
        obs=self.w.observe("a")
        choices=grounded_choices(obs)
        idx=next(i for i,c in enumerate(choices) if c["action"]=={"action":"talk","target":"b"})
        prior=[{"ok":True,"action":{"action":"talk","target":"b","text":"Hello."}}]
        calls=[]
        def complete(messages,schema):
            calls.append(messages)
            return json.dumps({"focus":"food","intent":"ask","goal":"food","expected":"answer",
                               "important_memory":0,"choice":idx,"text":"Hello." if len(calls)==1 else "Have you eaten?"})
        d=choose_grounded(obs,complete,prior)
        self.assertEqual(len(calls),1)
        self.assertEqual(d["action"]["text"],"Hello.")

    def test_promise_deadline_and_need(self):
        a={"action":"promise","target":"b","text":"I will bring food tomorrow."}
        s=ObserverSession(self.w)
        self.assertTrue(s.act("a",a,"test")["ok"])
        m=self.w.minds["a"]["memories"][0]
        self.assertEqual(m["due_minute"],1445)
        self.w.characters["a"].hunger=100
        self.w.minute=1400
        ctx=self.w.observe("a")["thought_context"]
        self.assertEqual(ctx["current_needs"][0]["kind"],"hunger")
        before=ctx["recalled"][0]["priority"]
        self.w.minute=1500
        after=self.w.observe("a")["thought_context"]["recalled"][0]["priority"]
        self.assertGreater(before,after)
        self.assertEqual(MapWorld.loads(self.w.dumps()).dumps(),self.w.dumps())

    def test_old_memory_personal_weight(self):
        mind=new_mind()
        remember(mind,0,{"action":"give","item":"food"},{"ok":True,"message":"given"},"Beren")
        obs=self.w.observe("a")
        obs["minute"]=365*1440
        mind["past_orientation"]=0
        low=attention(mind,obs)["recalled"][0]["priority"]
        mind["past_orientation"]=1
        high=attention(mind,obs)["recalled"][0]["priority"]
        self.assertGreater(high,low)

    def test_origin_permutations(self):
        for seed in range(20):
            self.assertTrue(all(sorted(row)==[1,2,3] for row in score_table(seed)))
        a=[0]*5
        self.assertEqual(assign_origin(a,9),assign_origin(a,9))
        self.assertEqual({assign_origin(a,s)["origin"] for s in range(100)},{"EAST","WEST"})
        table=score_table(1)
        self.assertEqual(assign_origin([row.index(2) for row in table],1)["origin"],"WEST")
        self.assertEqual(assign_origin([row.index(3) for row in table],1)["origin"],"WEST")
        self.assertEqual(assign_origin([row.index(1) for row in table],1)["origin"],"EAST")
        self.assertEqual(assign_origin([row.index(2) for row in table],1,"range_midpoint")["origin"],"EAST")

if __name__=="__main__":
    unittest.main()
