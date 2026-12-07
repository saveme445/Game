import tempfile,unittest
from pathlib import Path
from combat_replay import Replay,project,Recorder
from record_combat import record
class ReplayTests(unittest.TestCase):
    def test_record_and_seek(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"battle.gz";record(p,"pvp",70);r=Replay(p)
            self.assertGreater(len(r.frames),30)
            self.assertNotIn("carry",r.snapshot())
            r.seek(50);expected=r.snapshot();r.seek(3)
            for _ in range(47):r.step()
            self.assertEqual(r.snapshot(),expected)
            r.command({"action":"replay_pause"});i=r.index;r.step();self.assertEqual(r.index,i)
            r.command({"action":"replay_seek","offset":-20});self.assertEqual(r.index,30)
    def test_private_chapter_rejected(self):
        with self.assertRaises(ValueError):project({"chapter":True})
