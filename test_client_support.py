import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from observer import starter_world
from walk_scene import layout,seed_existing_crops,walkable_blocks,next_step_toward,reachable
from game import HOME
from player_ui_logic import crop_details
from client_support import Diagnostics, PhysicalKeys

class ClientSupportTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True,survival=True)
        seed_existing_crops(self.w)
    def test_independent_clock(self):
        w=self.w
        w.realtime=True
        for cid in w.characters:
            self.assertTrue(w.act(cid,{"action":"rest"})["ok"])
        self.assertEqual(w.minute,0)
        w.advance_time(30)
        self.assertEqual(w.minute,30)
        self.assertAlmostEqual(w.characters["a"].hunger,1)
    def test_contiguous_crop_and_inspection(self):
        w=self.w
        s=layout(w,HOME)
        fields=[o for o in w.objects.values() if o["kind"]=="farm_plot"]
        p=s["objects"][fields[0]["id"]]
        q=s["objects"][fields[1]["id"]]
        self.assertEqual(q,(p[0]+1,p[1]))
        self.assertNotIn(p,walkable_blocks(w,s,"a"))
        state=w.dumps()
        self.assertEqual(crop_details(w,fields[0]["id"])["quantity"],4)
        self.assertEqual(w.dumps(),state)
        self.assertFalse(reachable(s,p,{"action":"harvest","object_id":fields[5]["id"]},w))
    def test_path_avoids_block(self):
        self.assertEqual(next_step_toward((0,0),(3,0),{(1,0)}),(0,1))
        self.assertEqual(next_step_toward((0,0),(3,0),{(1,0),(0,1)}),(0,0))
    def test_physical_keys_edges(self):
        keys=PhysicalKeys()
        keys.available=True
        active=set()
        keys.get=lambda code:0x8000 if code in active else 0
        active.add(keys.CODES["w"])
        self.assertEqual(keys.read(),({"w"},{"w"}))
        self.assertEqual(keys.read(),({"w"},set()))
        active.add(keys.CODES["e"])
        keys.reset()
        self.assertEqual(keys.read(),({"w","e"},set()))
        active.clear()
        self.assertEqual(keys.read(),(set(),set()))
        active.add(keys.CODES["e"])
        self.assertEqual(keys.read(),({"e"},{"e"}))
    def test_report_zip(self):
        with tempfile.TemporaryDirectory() as d:
            diag=Diagnostics(d)
            diag.log("dialogue",text="你好")
            out=Path(d)/"report.zip"
            diag.export(out,"故事",{"minute":5},"沒有回應")
            with zipfile.ZipFile(out) as z:
                self.assertEqual(json.loads(z.read("report.json"))["description"],"沒有回應")
                self.assertEqual(json.loads(z.read("events.jsonl"))["text"],"你好")
                self.assertEqual(z.read("chronicle.md").decode(),"故事")

if __name__=="__main__": unittest.main()
