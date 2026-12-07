import unittest
from godot_bridge import Lab
import spatial_combat as sc,parallel_magic as m,cast_modes as mode
class AreaCastTests(unittest.TestCase):
    def fixture(self):
        l=Lab(lobby=True);l.command({"action":"lab_preset","id":"arcanist"});l.enter("solo")
        s=sc.state(l.w);c=l.w.characters["a"];s["positions"]["a"]=[14,9];c.attributes["MANA_CTL"]=100;c.attributes["FOC"]=100;c.mana=100;c.stamina=100
        m.init(s)["known"]["a"]=list(m.SPELLS)
        return l,s,c
    def test_real_nine_circle(self):
        l,s,c=self.fixture()
        # Find a legal footprint, never clear collision fixtures.
        candidates=[(x,y) for x in range(4,26) for y in range(4,14)]
        p=next((p for p in candidates if all(sc.legal((p[0]+x,p[1]+y),sc.terrain(l.w),sc.dimensions(s)) for x in range(-4,5) for y in range(-4,5))),None)
        if p is None:
            l=Lab(lobby=True);l.command({"action":"lab_preset","id":"arcanist"});l.enter("large");s=sc.state(l.w);c=l.w.characters["a"];c.attributes["MANA_CTL"]=100;c.attributes["FOC"]=100;c.mana=100;c.stamina=100;m.init(s)["known"]["a"]=list(m.SPELLS)
            p=(245,125)
        s["positions"]["a"]=list(p)
        self.assertTrue(mode.submit(l.w,s,"a","ice_floor","normal",9))
        cast=m.init(s)["casting"]["a"]
        self.assertEqual(len(cast["circle_cells"]),81)
        s["tick"]=cast["due"];m.tick(l.w,s)
        self.assertEqual(len(m.fusion.view(s)),81)
        self.assertLess(c.mana,100)
        self.assertTrue(any(e["kind"]=="area_cast" for e in s["visual_events"]))
