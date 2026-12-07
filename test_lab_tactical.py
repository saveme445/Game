import unittest
from godot_bridge import Lab
import lab_tactical,spatial_combat as sc,parallel_magic as magic

class TacticalTests(unittest.TestCase):
    def fixture(self):
        lab=Lab(lobby=True);lab.command({"action":"lab_preset","id":"arcanist"});lab.enter("observe")
        return lab
    def test_known_candidate_filter(self):
        lab=self.fixture();s=sc.state(lab.w)
        magic.init(s)["known"]["a"]=["fire_source"]
        view=lab.snapshot()
        self.assertEqual([x["id"] for x in view["tactical_spells"]],["fire_source"])
        self.assertFalse(any(x["eligible"] for x in lab_tactical.candidates(view,"mixed")))
    def test_defensive_utility_and_resource_gate(self):
        lab=self.fixture();v=lab.snapshot();v["hp"]=35
        rows=lab_tactical.candidates(v,"mixed")
        self.assertEqual(rows[0]["id"],"mend")
        v["mana"]=0
        self.assertFalse(any(x["eligible"] for x in lab_tactical.candidates(v,"mixed")))
    def test_hazard_overrides_cast(self):
        lab=self.fixture();v=lab.snapshot();p=next(x["tile"] for x in v["people"] if x["id"]==v["actor"])
        v["swing"]={"cells":[p],"due":v["tick"]+1}
        self.assertFalse(any(x["eligible"] for x in lab_tactical.candidates(v,"mixed")))
    def test_spell_hunter_fixture(self):
        lab=Lab(lobby=True);self.assertTrue(lab.command({"action":"lab_monster","id":"spell_hunter"}))
        lab.enter("observe")
        for _ in range(40):lab.step()
        self.assertEqual(lab.snapshot()["beast_name"],"斷詠獵獸")
