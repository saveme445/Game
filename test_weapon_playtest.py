import unittest
from godot_bridge import Lab
import spatial_combat as sc,combat_presentation as fx,parallel_magic as m
class WeaponPlaytest(unittest.TestCase):
    def test_weapon_specific_cells(self):
        for kit,verb,n in (("greatsword","great_cleave",6),("spear","long_thrust",4),("dagger","close_slash",1),("staff","staff_circle",4)):
            lab=Lab(lobby=True);lab.command({"action":"lab_kit","id":kit});lab.enter("solo")
            s=sc.state(lab.w);s["ready"]["beast"]=1000
            self.assertTrue(lab.command({"action":verb}),kit)
            preview=fx.previews(lab.w,s)[0]["cells"];self.assertEqual(len(preview),n)
            due=s["pending"]["a"]["due"]
            while s["tick"]<due:lab.step()
            self.assertEqual([x for x in fx.view(s) if x["kind"]=="strike"][-1]["cells"],preview)
    def test_wrong_weapon(self):
        lab=Lab(lobby=True);lab.enter("solo");self.assertFalse(lab.command({"action":"great_cleave"}))
    def test_speed_difference(self):
        times=[]
        for speed in (20,95):
            lab=Lab(lobby=True);lab.command({"action":"lab_attributes","values":{"SPD":speed}});lab.enter("solo")
            s=sc.state(lab.w)
            self.assertTrue(sc.move(lab.w,"a",-1,0))
            times.append(s["move_ready"]["a"]-s["tick"])
        self.assertGreater(times[0],times[1])
