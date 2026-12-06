import unittest
from game import HOME,WILD
from map_world import MapWorld
from observer import starter_world
from walk_scene import layout,seed_existing_crops

class PersistentTilesTests(unittest.TestCase):
    def test_pickup_does_not_shift_survivors(self):
        w=starter_world(42,mapped=True,survival=True)
        w.act("a",{"action":"move","destination":WILD})
        before=layout(w,WILD)["objects"]
        first=next(iter(before))
        self.assertTrue(w.act("a",{"action":"gather","object_id":first})["ok"])
        self.assertNotIn(first,layout(w,WILD)["objects"])
        self.assertEqual({k:v for k,v in before.items() if k!=first},layout(w,WILD)["objects"])
        self.assertEqual(layout(MapWorld.loads(w.dumps()),WILD)["objects"],layout(w,WILD)["objects"])
    def test_drop_allocates_without_shifting(self):
        w=starter_world(42,mapped=True,survival=True)
        seed_existing_crops(w)
        before=layout(w,HOME)["objects"]
        self.assertTrue(w.act("a",{"action":"drop","item":"food"})["ok"])
        self.assertEqual(before,{k:v for k,v in layout(w,HOME)["objects"].items() if k in before})
    def test_legacy_save_migrates(self):
        import json
        w=starter_world(42,mapped=True,survival=True)
        raw=json.loads(w.dumps())
        for o in raw["objects"].values(): o.pop("tile",None)
        migrated=MapWorld.loads(json.dumps(raw))
        self.assertEqual(layout(w,WILD)["objects"],layout(migrated,WILD)["objects"])
