import unittest,time,threading
from chapter_ai import NPCJobs
from godot_chapter import Chapter
class ChapterAITest(unittest.TestCase):
    def test_model_job_does_not_block_ticks_and_invalidates(self):
        gate=threading.Event()
        def fake(kind,obs,ctx):
            gate.wait(2)
            return {"action":{"action":"rest"}}
        jobs=NPCJobs("test",fake)
        ch=Chapter(jobs=jobs)
        self.assertTrue(jobs.submit("decision","b",ch.w.observe("b"),{"location":ch.w.characters["b"].location}))
        self.assertFalse(jobs.submit("decision","b",ch.w.observe("b"),{}))
        start=time.monotonic()
        for _ in range(12):ch.step()
        self.assertGreater(ch.ticks,10)
        self.assertLess(time.monotonic()-start,1.5)
        jobs.invalidate();gate.set()
        deadline=time.monotonic()+2
        out=[]
        while jobs.pending and time.monotonic()<deadline:
            out+=jobs.poll();time.sleep(.005)
        self.assertEqual(out,[])
        self.assertFalse(jobs.pending)
    def test_reply_records_actual_character_speech(self):
        gate=threading.Event()
        def fake(kind,obs,ctx):
            gate.wait(2)
            return {"speak":True,"text":"我正在整理糧食。"}
        jobs=NPCJobs("test",fake);ch=Chapter(jobs=jobs)
        scene=ch.scene();p=scene["people"]["b"]
        ch.spatial()["positions"]["a"]=[p[0],p[1]-1]
        self.assertTrue(ch.command({"action":"dialog","target":"b"}))
        self.assertTrue(ch.command({"action":"chapter_action","value":{"action":"talk","target":"b","text":"你好"}}))
        gate.set()
        deadline=time.monotonic()+2
        while jobs.pending and time.monotonic()<deadline:ch.poll_ai();time.sleep(.005)
        self.assertIn("我正在整理糧食",ch.last_reply)
        self.assertTrue(any(r.get("speech")=="我正在整理糧食。" for r in ch.w.minds["a"]["memories"]))
