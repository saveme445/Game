import unittest,tempfile
from godot_chapter import Chapter
import magic_knowledge as k,parallel_magic as m
class StudyTests(unittest.TestCase):
    def test_study_non_linear_save_and_cast(self):
        with tempfile.TemporaryDirectory() as d:
            ch=Chapter(d);s=ch.spatial()
            source=next(o for o in ch.w.objects.values() if o.get("magic_source")=="village")
            ch.scene()
            self.assertFalse(ch.command({"action":"magic","spell":"ward"}))
            a={"action":"study_spell","object_id":source["id"],"spell":"ward","concept":"application"}
            self.assertFalse(ch.command({"action":"chapter_action","value":a}))
            import spatial_combat as sc
            tile=source["tile"];blocked=sc.terrain(ch.w)|{tuple(p) for cid,p in s["positions"].items() if cid!="a"}
            p=next((tile[0]+dx,tile[1]+dy) for dx,dy in sc.DIRS if sc.legal((tile[0]+dx,tile[1]+dy),blocked))
            s["positions"]["a"]=list(p)
            self.assertTrue(ch.command({"action":"chapter_action","value":a}))
            self.assertTrue(ch.save());self.assertTrue(ch.load());s=ch.spatial()
            self.assertIsNotNone(k.view(s,"a")["active"])
            ch.command({"action":"speed","value":20})
            for _ in range(30):ch.step()
            self.assertIn("application",k.view(s,"a")["sections"]["ward"])
            self.assertFalse(ch.command({"action":"magic","spell":"ward"}))
            for part in ("principle","control"):
                a["concept"]=part
                self.assertTrue(ch.command({"action":"chapter_action","value":a}))
                for _ in range(30):ch.step()
            self.assertIn("ward",k.view(s,"a")["known"])
            self.assertTrue(ch.command({"action":"magic","spell":"ward"}))
            for _ in range(10):ch.step()
            self.assertTrue(m.active_effect(s,"a","ward"))
    def test_move_interrupts_study(self):
        ch=Chapter();ch.scene();s=ch.spatial()
        source=next(o for o in ch.w.objects.values() if o.get("magic_source")=="village")
        tile=source["tile"]
        import spatial_combat as sc
        blocked=sc.terrain(ch.w)|{tuple(p) for cid,p in s["positions"].items() if cid!="a"}
        p=next((tile[0]+dx,tile[1]+dy) for dx,dy in sc.DIRS if sc.legal((tile[0]+dx,tile[1]+dy),blocked))
        s["positions"]["a"]=list(p)
        a={"action":"study_spell","object_id":source["id"],"spell":"ward","concept":"control"}
        self.assertTrue(ch.command({"action":"chapter_action","value":a}))
        ch.command({"action":"move_intent","direction":[1,0]})
        self.assertIsNone(k.view(s,"a")["active"])
        self.assertNotIn("ward",k.view(s,"a")["known"])
