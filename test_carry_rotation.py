import unittest
from godot_bridge import Lab
import carry_combat as carry,spatial_combat as sc,hunt
class CarryRotation(unittest.TestCase):
    def setup_lab(self):
        lab=Lab(lobby=True);lab.command({"action":"enter","scenario":"solo"})
        return lab,sc.state(lab.w)
    def test_container_load_and_directional_drop_identity(self):
        lab,s=self.setup_lab();w=lab.w
        data=carry.view(w,s,"a");self.assertEqual(len(data["containers"]),2)
        pack,coat=[x["id"] for x in data["containers"]]
        items=data["items"];self.assertGreaterEqual(len(items),2)
        rear=[x["id"] for x in items if x["container"]==pack][0]
        front=[x["id"] for x in items if x["container"]==coat][0]
        pos=s["positions"]["a"];s["facing"]["a"]=[1,0]
        weight=data["load"]
        self.assertEqual(carry.impact(w,s,"a",[pos[0],pos[1]+1],30,0),[])
        self.assertEqual(carry.impact(w,s,"a",[pos[0]-1,pos[1]],30,0),[rear])
        self.assertEqual(w.objects[rear]["state"],"dropped")
        self.assertLess(carry.view(w,s,"a")["load"],weight)
        self.assertIn(front,carry.impact(w,s,"a",[pos[0]+1,pos[1]],30,0))
        self.assertTrue(carry.pickup(w,s,"a",rear))
        self.assertEqual(w.objects[rear]["owner"],"a")
    def test_rotation_exceeds_full_circle_and_costs(self):
        lab,s=self.setup_lab();w=lab.w;c=w.characters["a"];stamina=c.stamina
        s["ready"]["beast"]=1000
        for _ in range(6):self.assertTrue(lab.command({"action":"turn","amount":1}))
        self.assertEqual(s["rotation"]["a"]["quarters"],6)
        self.assertAlmostEqual(sc.rotation_risk(s,"a"),1.36)
        self.assertEqual(c.stamina,stamina-12)
        lab.command({"action":"hunt_heavy"})
        self.assertEqual(s["pending"]["a"]["spin"],6)
        self.assertTrue(lab.command({"action":"turn","amount":-1}))
        self.assertEqual(s["pending"]["a"]["spin"],5)
    def test_load_cost(self):
        lab,s=self.setup_lab();w=lab.w;c=w.characters["a"]
        for _ in range(6):w.add("stone",None,"carried",owner="a")
        w.sync();self.assertGreater(carry.burden(w,s,"a"),0)
        stamina=c.stamina
        self.assertTrue(sc.move(w,"a",0,1))
        self.assertLess(c.stamina,stamina)
    def test_entry_preserves_container_choice(self):
        lab=Lab(lobby=True);s=sc.state(lab.w)
        item=carry.view(lab.w,s,"a")["items"][0]["id"]
        self.assertTrue(lab.command({"action":"pack","id":item,"container":None}))
        lab.command({"action":"enter","scenario":"solo"})
        self.assertIsNone(sc.state(lab.w)["packed"].get(item))
