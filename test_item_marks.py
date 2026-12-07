import json
import unittest
from observer import starter_world
from map_world import MapWorld
from game import WILD
from agent import compact_observation, grounded_choices
from item_marks import description
from walk_scene import still_feasible
from hunt_threat import SPECIES, select_target, direct_threat

class MarkTests(unittest.TestCase):
    def setUp(self):
        self.w=starter_world(42,mapped=True)
        self.w.act("a",{"action":"move","destination":WILD})
        self.w.act("b",{"action":"move","destination":WILD})
        self.oid=next(o["id"] for o in self.w.objects.values() if o["kind"]=="stone")
        self.assertTrue(self.w.act("a",{"action":"gather","object_id":self.oid})["ok"])
    def action(self,actor,verb,**kw):
        return self.w.act(actor,{"action":verb,"object_id":self.oid,**kw})
    def test_transfer_persistence_and_visibility(self):
        self.assertTrue(self.action("a","mark",text="△")["ok"])
        self.assertFalse(self.action("b","mark",text="B")["ok"])
        self.assertFalse(self.action("b","inspect")["ok"])
        self.assertIn("△",self.action("a","inspect")["object_label"])
        self.assertTrue(self.action("a","give",item="stone",target="b")["ok"])
        self.assertTrue(self.action("b","drop",item="stone")["ok"])
        self.assertIn("△",self.action("a","inspect")["object_label"])
        self.assertTrue(self.action("a","pick_up")["ok"])
        w=MapWorld.loads(self.w.dumps())
        self.assertEqual(w.objects[self.oid]["marks"],["△"])
        self.assertEqual(description(w.objects[self.oid]),"上方有個記號：「△」")
        self.assertNotIn("creator",w.objects[self.oid])
    def test_validation_and_ai(self):
        a={"action":"mark","object_id":self.oid,"text":"山"}
        self.assertTrue(still_feasible(self.w,self.w.dumps(),"a",a,"b"))
        before=self.w.dumps()
        self.assertFalse(self.action("a","mark",text="\n")["ok"])
        self.assertFalse(self.action("a","mark",text="x"*41)["ok"])
        self.assertEqual(self.w.dumps(),before)
        self.assertTrue(self.w.act("a",a)["ok"])
        obs=self.w.observe("a")
        self.assertIn("山",str(compact_observation(obs)["carried_objects"]))
        self.assertTrue(any(x["action"]=={"action":"drop","item":"stone","object_id":self.oid} for x in grounded_choices(obs)))
        bad=json.loads(self.w.dumps()); bad["objects"][self.oid]["marks"]=[{"creator":"a"}]
        with self.assertRaises(ValueError): MapWorld.loads(json.dumps(bad))

class HuntThreatTests(unittest.TestCase):
    def test_direct_threat_not_skill_or_protagonist(self):
        w=starter_world(42,mapped=True)
        a,b=w.characters["a"],w.characters["b"]
        a.location=b.location=WILD
        b.attributes["STR"]=90
        a.skills["sword"]=100
        self.assertEqual(select_target(SPECIES,[a,b],WILD),"b")
        a.attributes["STR"]=100
        self.assertEqual(select_target(SPECIES,[a,b],WILD),"a")
        a.hp=0
        self.assertEqual(select_target(SPECIES,[a,b],WILD),"b")
        self.assertIsNone(select_target("other_species",[a,b],WILD))
        self.assertIsNone(select_target(SPECIES,[a,b],"elsewhere"))
    def test_hidden_and_learned_fields_do_not_change_score(self):
        c=starter_world(42,mapped=True).characters["a"]
        score=direct_threat(c)
        c.luck=100-c.luck; c.skills["sword"]=100
        self.assertEqual(direct_threat(c),score)
