import unittest
from scenario_tree import start
from map_world import MapWorld
from game import HOME,WILD,ROOMS
import manor,alpha_story as story
class AlphaStoryTests(unittest.TestCase):
    def setUp(self):
        self.w=start(42,480); story.enable(self.w); self.d=manor.state(self.w)["steward"]
    def act(self,v,**kwargs):
        e=self.w.act("a",{"action":v,**kwargs}); self.assertTrue(e["ok"],e); return e
    def test_obey_and_return(self):
        self.act("manor_serve",target=self.d)
        self.w.advance_time(120)
        self.assertTrue(story.state(self.w)["food_found"])
        self.act("move",destination=ROOMS[0])
        self.assertEqual(story.state(self.w)["ending"],"obedient")
        self.assertEqual(story.state(MapWorld.loads(self.w.dumps())),story.state(self.w))
    def test_refuse_and_harvest(self):
        self.act("manor_refuse",target=self.d)
        p=next(o for o in self.w.objects.values() if o["kind"]=="farm_plot" and o.get("farm_owner")=="a" and o["ready_minute"]<=self.w.minute)
        self.act("harvest",object_id=p["id"])
        self.act("move",destination=ROOMS[0])
        self.assertEqual(story.state(self.w)["ending"],"resistant")
    def test_escape_and_gather(self):
        self.act("move",destination=WILD)
        p=next(o for o in self.w.objects.values() if o["kind"]=="food" and o["location"]==WILD)
        self.act("gather",object_id=p["id"])
        self.assertEqual(story.state(self.w)["ending"],"outside")
    def test_death(self):
        self.w.characters["a"].hp=0
        story.update(self.w)
        self.assertEqual(story.state(self.w)["ending"],"dead")
    def test_speech_not_actual_action(self):
        self.act("talk",target=self.d,text="我已工作完也取得糧食")
        self.assertFalse(story.state(self.w)["food_found"])
        self.assertFalse(story.state(self.w)["decision"])
