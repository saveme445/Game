import unittest
from player_progress import *
from observer import starter_world,ObserverSession
from walk_scene import seed_existing_crops
from game import HOME
from map_world import MapWorld
class PlayerProgressTests(unittest.TestCase):
    def test_actual_chat_and_quest(self):
        sess=ObserverSession(starter_world(42,mapped=True,survival=True))
        e=sess.act("d",{"action":"talk","target":"a","text":"你好"},"ai")
        row=chat_row(e,"a")
        self.assertEqual(pair_history([row],"a","d"),[row])
        self.assertEqual(pair_history([row],"a","b"),[])
        self.assertEqual(advance_quest([],e,"a"),[])
        e=sess.act("a",{"action":"talk","target":"d","text":"你好"},"human")
        self.assertEqual(advance_quest([],e,"a"),["talk"])
    def test_exact_farm_tile(self):
        w=starter_world(42,mapped=True,survival=True)
        seed_existing_crops(w)
        tile=[12,11]
        self.assertTrue(w.act("a",{"action":"farm","units":1,"tile":tile})["ok"])
        o=next(o for o in w.objects.values() if o.get("tile")==tile and o["location"]==HOME)
        self.assertEqual(o["kind"],"farm_plot")
        self.assertFalse(w.act("a",{"action":"farm","units":1,"tile":tile})["ok"])
        self.assertEqual(MapWorld.loads(w.dumps()).objects[o["id"]]["tile"],tile)

    def test_unusual_speech_preserves_context(self):
        import json
        from player_ui_logic import dialogue_reply
        w=starter_world(42,mapped=True,survival=True)
        class Mock:
            def complete(self,messages,schema,output_tokens):
                p=json.loads(messages[-1]["content"])
                assert p["message"]=="幹你娘"
                assert p["recent_dialogue"][0]["text"]=="你是誰"
                assert "insults" in messages[0]["content"]
                assert p["personality"]==w.characters["d"].personality
                return json.dumps({"speak":True,"text":"你為什麼這樣說？"})
        self.assertEqual(dialogue_reply(Mock(),w.observe("d"),"Alden","幹你娘",[{"speaker":"Alden","text":"你是誰"}]),"你為什麼這樣說？")
