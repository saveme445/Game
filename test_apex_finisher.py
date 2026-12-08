import unittest
from godot_bridge import Lab
import spatial_combat as sc, apex_finisher as fin, apex_showcase as ap, battle_terrain as bt
class FinisherTests(unittest.TestCase):
    def make(self):
        l=Lab(lobby=True,seed=42);self.assertTrue(l.enter("apex_finisher"));w=l.w;s=sc.state(w);return l,w,s,s["twenty"]["apex"]["finisher"]
    def test_wave_breaks_rock_and_hits_targets(self):
        l,w,s,f=self.make();p=s["positions"]["a"][:];sc.aim(w,"a",[1,0])
        rock=(p[0]+2,p[1]);s["arena_terrain"].append(list(rock));s["terrain_objects"][bt.key(rock)]={"tile":list(rock),"kind":"rock","hp":120,"height":4};s["terrain_rev"]+=1;bt.invalidate(s)
        s["positions"][fin.MOB]=[p[0]+3,p[1]];other="abyss_0_1";s["positions"][other]=[p[0]+5,p[1]]
        before=[w.characters[k].hp for k in (fin.MOB,other)]
        self.assertTrue(l.command({"action":"finisher","skill":"crescent"}));self.assertFalse(l.command({"action":"finisher","skill":"crescent"}))
        for t in range(1,22):s["tick"]=t;fin.tick(l)
        self.assertNotIn(bt.key(rock),s["terrain_objects"])
        self.assertTrue(all(w.characters[k].hp<h for k,h in zip((fin.MOB,other),before)))
        self.assertTrue(any(x["kind"]=="terrain" and x["result"]=="障礙破壞" for x in f["events"]))
    def test_decoy_and_ward(self):
        l,w,s,f=self.make();p=s["positions"]["a"][:];sc.aim(w,"a",[1,0])
        self.assertTrue(l.command({"action":"finisher","skill":"decoy"}))
        self.assertEqual(f["decoy"]["tile"],p);self.assertNotEqual(s["positions"]["a"],p)
        s["tick"]+=10;p=s["positions"]["a"];sc.aim(w,"a",[1,0])
        self.assertTrue(l.command({"action":"finisher","skill":"barrier"}))
        self.assertEqual(fin.absorb(w,s,"beast1","a",200,[p[0]-5,p[1]]),200)
        self.assertEqual(fin.absorb(w,s,"beast1","a",200,[p[0]+5,p[1]]),0)
        self.assertEqual(f["charge"],200)
        self.assertEqual(fin.absorb(w,s,"beast1","a",300,[p[0]+5,p[1]]),80)
        self.assertIsNone(f["ward"]);self.assertEqual(f["charge"],420)
    def test_starcore_radial_and_ordinary_raid_unchanged(self):
        l,w,s,f=self.make();p=s["positions"]["a"];q=s["positions"]["beast1"];cells=set(map(tuple,ap.geometry(w,s,p,q,"starcore")))
        self.assertIn(tuple(q),cells);self.assertGreater(len(cells),60);self.assertNotIn(tuple(p),cells)
        l=Lab(lobby=True,seed=42);self.assertTrue(l.enter("raid_world_shield"));self.assertEqual(l.w.characters["beast1"].max_hp,20000)
