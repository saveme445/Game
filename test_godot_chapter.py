import tempfile,unittest
from godot_chapter import Chapter
from game import HOME,WILD
import hunt
class ChapterTest(unittest.TestCase):
    def test_real_start_and_no_fixture_grants(self):
        ch=Chapter();snap=ch.snapshot()
        self.assertEqual(snap["phase"],"announced")
        self.assertEqual(snap["minute"],480)
        self.assertEqual(ch.hero.location,HOME)
        self.assertFalse(ch.command({"action":"magic","spell":"enchant"}))
        self.assertFalse(ch.command({"action":"chapter_action","value":{"action":"move","destination":WILD}}))
        plots=[o for o in ch.w.objects.values() if o["kind"]=="farm_plot" and o.get("farm_owner")=="a"]
        import settlement
        self.assertEqual(sum(settlement.owner_at(ch.w,p)=="a" for p in settlement.PLOTS),6)
        self.assertEqual(len(plots),3)
        self.assertEqual(snap["carry"]["containers"],[])
    def test_near_door_and_save_restore(self):
        with tempfile.TemporaryDirectory() as d:
            ch=Chapter(d);ch.local["a"]=[HOME,[3,16]]
            self.assertTrue(ch.command({"action":"chapter_action","value":{"action":"move","destination":WILD}}))
            self.assertEqual(ch.hero.location,WILD)
            self.assertTrue(ch.save());minute=ch.w.minute;pos=ch.position()
            ch.w.advance_time(30)
            self.assertTrue(ch.load());self.assertEqual(ch.w.minute,minute);self.assertEqual(ch.position(),pos)
    def test_hunt_and_dawn_same_world(self):
        ch=Chapter();w=ch.w
        w.advance_time(1080-w.minute);ch.sync_location()
        self.assertEqual(ch.hero.location,WILD)
        self.assertFalse(ch.command({"action":"chapter_action","value":{"action":"move","destination":HOME}}))
        w.advance_time(1200-w.minute);ch.sync_location()
        self.assertTrue(ch.combat())
        self.assertIsNotNone(ch.snapshot()["beast"])
        # Isolate dawn ledger from combat survival. Does not constitute full playthrough.
        w.advance_time(1740-w.minute);ch.sync_location()
        self.assertEqual(hunt.state(w)["dawn_result"],"survived")
        ch.local["a"]=[WILD,[3,16]]
        self.assertTrue(ch.command({"action":"chapter_action","value":{"action":"move","destination":HOME}}))
        self.assertIn("a",hunt.state(w)["returned"])
    def test_dialogue_reach_and_memory(self):
        ch=Chapter();scene=ch.scene();p=scene["people"]["b"]
        ch.local["a"]=[HOME,[p[0],p[1]-1]]
        self.assertTrue(ch.command({"action":"dialog","target":"b"}))
        self.assertTrue(ch.command({"action":"chapter_action","value":{"action":"talk","target":"b","text":"你好"}}))
        self.assertIn("Beren",ch.notice)
        self.assertTrue(any(x.get("speech")=="你好" for x in ch.w.minds["b"]["memories"]))
