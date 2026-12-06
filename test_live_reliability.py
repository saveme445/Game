import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from agent import choose_grounded, grounded_choices
from observer import starter_world, ObserverSession
from live_test import run
from map_world import MapWorld


def response(choice=0,text="",focus="food"):
    return json.dumps({"focus":focus,"intent":"rest","goal":"survive",
                       "expected":"recover","important_memory":0,"choice":choice,"text":text})


class LiveReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.world=starter_world(42,mapped=True,survival=True)

    def test_long_thought_does_not_discard_action(self):
        obs=self.world.observe("a")
        calls=[]
        def complete(messages,schema):
            calls.append(1)
            return response(text="x"*1000,focus="y"*1000)
        d=choose_grounded(obs,complete)
        self.assertEqual(len(calls),1)
        self.assertEqual(d["action"],{"action":"rest"})
        self.assertEqual(len(d["focus"]),240)
        self.assertTrue(d["focus"].endswith("…"))

    def test_long_speech_bounded(self):
        obs=self.world.observe("a")
        idx=next(i for i,x in enumerate(grounded_choices(obs)) if x["action"]=={"action":"talk","target":"b"})
        d=choose_grounded(obs,lambda m,s:response(idx,"x"*500))
        self.assertEqual(len(d["action"]["text"]),240)
        self.assertTrue(self.world.act("a",d["action"])["ok"])

    def test_invalid_choice_still_rejected(self):
        with self.assertRaises(ValueError):
            choose_grounded(self.world.observe("a"),lambda m,s:response(99999))

    def test_interrupt_keeps_completed_events(self):
        class Player:
            metrics={}
            calls=0
            def complete(self,m,s,n):
                self.calls+=1
                if self.calls==3: raise KeyboardInterrupt
                return response()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            out=Path(tmp)/"test.md"
            summary=run("mock",42,10,out,player=Player(),session=ObserverSession(self.world))
            self.assertEqual(summary["stop_reason"],"interrupted")
            self.assertEqual(summary["stats"]["accepted"],2)
            self.assertEqual(summary["attempted_turns"],3)
            self.assertIn("Alden",out.read_text(encoding="utf-8"))
            events=[json.loads(x) for x in out.with_suffix(".events.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([e["type"] for e in events],["event","event","interrupted"])
            self.assertEqual(MapWorld.loads(out.with_suffix(".save.json").read_text(encoding="utf-8")).minute,120)

    def test_transport_errors_stop_without_character_action(self):
        class Player:
            def complete(self,m,s,n): raise TimeoutError("fake timeout")
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            out=Path(tmp)/"test.md"
            summary=run("mock",42,30,out,player=Player(),session=ObserverSession(self.world))
            self.assertEqual(summary["stop_reason"],"three_consecutive_transport_errors")
            self.assertEqual(summary["stats"]["transport_error"],3)
            self.assertEqual(self.world.minute,0)


if __name__=="__main__":
    unittest.main()
