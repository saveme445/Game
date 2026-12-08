"""Same initial scenario, different actual controller input, no outcome override."""
import unittest
from godot_bridge import Lab
import spatial_combat as sc
def run(guard,limit=901,record=None):
    l=Lab(lobby=True,seed=42);assert l.enter("ritual_challenge");s=sc.state(l.w);d=s["twenty"];ch=d["challenge"]
    if guard:
        assert l.command({"action":"guard"})
    else:assert l.command({"action":"start"})
    if record:record(l.snapshot(render=True))
    for i in range(limit):
        if guard and i%8==0 and i>0:l.command({"action":"guard"})
        l.step()
        if record:record(l.snapshot(render=True))
        if ch["status"] not in ("ready","active"):break
    return l,dict(ch,tick=s["tick"],resumes=d["events"]["ritual_resumes"],boss_hp=l.w.characters["beast1"].hp)
class ChallengeTests(unittest.TestCase):
    def test_guard_and_no_guard(self):
        _,a=run(True);_,b=run(False)
        print("CHALLENGE_COMPARISON",a,b)
        self.assertEqual(a["status"],"gold")
        self.assertGreater(a["manual_blocks"],0);self.assertGreater(a["damage"],0)
        self.assertEqual(b["manual_blocks"],0);self.assertNotEqual(b["status"],"gold")
        self.assertLessEqual(a["tick"],900)
    def test_no_control_transfer(self):
        l=Lab(lobby=True,seed=42);self.assertTrue(l.enter("ritual_challenge"))
        self.assertFalse(l.command({"action":"observer_takeover"}))
        self.assertFalse(l.started)
        self.assertEqual(l.snapshot(render=True)["challenge"]["remaining"],900)
