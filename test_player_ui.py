import json
import unittest
from observer import starter_world, ObserverSession
from walk_scene import seed_existing_crops
from player_ui_logic import relevant_event,player_feedback,dialogue_reply

class PlayerUITests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True,survival=True)
        seed_existing_crops(self.w)
        self.s=ObserverSession(self.w)
    def test_only_personal_events(self):
        e=self.s.act("b",{"action":"rest"},"test")
        self.assertFalse(relevant_event(e,"a"))
        e=self.s.act("b",{"action":"talk","target":"a","text":"Hello"},"test")
        self.assertTrue(relevant_event(e,"a"))
    def test_specific_crop_and_feedback(self):
        ready=[o for o in self.w.objects.values() if o["kind"]=="farm_plot" and o["ready_minute"]==0]
        e=self.s.act("a",{"action":"harvest","units":1,"object_id":ready[-1]["id"]},"human")
        self.assertTrue(e["ok"])
        self.assertEqual(player_feedback(e),"收成完成！食物 +4")
        self.assertEqual(ready[0]["ready_minute"],0)
        self.assertGreater(ready[-1]["ready_minute"],0)
        self.assertFalse(self.w.act("a",{"action":"harvest","units":1,"object_id":ready[-1]["id"]})["ok"])
    def test_direct_reply_and_silence(self):
        class Player:
            def complete(self,m,s,n):
                data=json.loads(m[-1]["content"])
                assert "luck" not in data and data["message"]=="你是誰？"
                return json.dumps({"speak":True,"text":"我是 Daren。"})
        self.assertEqual(dialogue_reply(Player(),self.w.observe("d"),"Alden","你是誰？"),"我是 Daren。")
        class Silent:
            def complete(self,m,s,n): return '{"speak":false,"text":""}'
        self.assertIsNone(dialogue_reply(Silent(),self.w.observe("d"),"Alden","你好"))

if __name__=="__main__": unittest.main()
