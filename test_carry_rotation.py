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
        lab,s=self.setup_lab();w=lab.w;c=w.characters["a"]
        s["ready"]["beast"]=1000
        self.assertTrue(lab.command({"action":"hunt_heavy"}))
        stamina=c.stamina
        for _ in range(6):
            self.assertTrue(lab.command({"action":"turn","amount":1}))
            self.assertFalse(lab.command({"action":"turn","amount":1}))
            for _ in range(2):lab.step()
        self.assertEqual(sc.attack_rotation(s,"a"),6)
        self.assertAlmostEqual(sc.rotation_risk(s,"a"),1.36)
        self.assertEqual(c.stamina,stamina-12)
        self.assertTrue(lab.command({"action":"turn","amount":-1}))
        self.assertEqual(s["pending"]["a"]["spin"],5)
        for _ in range(4):lab.step()
        self.assertNotIn("a",s["pending"])
        self.assertEqual(sc.rotation_risk(s,"a"),1)
        self.assertEqual(sc.attack_rotation(s,"a"),0)
    def test_idle_turn_cannot_charge_next_attack(self):
        lab,s=self.setup_lab();s["ready"]["beast"]=1000
        for _ in range(6):
            self.assertTrue(lab.command({"action":"turn","amount":1}))
            for _ in range(2):lab.step()
        self.assertEqual(sc.attack_rotation(s,"a"),0)
        self.assertEqual(sc.rotation_risk(s,"a"),1)
        self.assertTrue(lab.command({"action":"hunt_heavy"}))
        self.assertEqual(s["pending"]["a"]["spin"],0)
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

    def test_rotation_changes_real_outgoing_and_incoming_damage(self):
        results=[]
        for count in (0,4):
            lab,s=self.setup_lab();w=lab.w
            s["beast"]=[9,9];s["ready"]["beast"]=1000
            self.assertTrue(lab.command({"action":"hunt_heavy"}))
            for _ in range(count):
                lab.command({"action":"turn","amount":1})
                for _ in range(2):lab.step()
            before=hunt.state(w)["beast_hp"]
            for _ in range(8):lab.step()
            results.append(before-hunt.state(w)["beast_hp"])
        self.assertGreater(results[1],results[0])
        results=[]
        for count in (0,8):
            lab,s=self.setup_lab();w=lab.w
            s["beast"]=[9,9];s["ready"]["beast"]=1000
            self.assertTrue(lab.command({"action":"hunt_heavy"}))
            for _ in range(count):
                lab.command({"action":"turn","amount":1})
                for _ in range(2):lab.step()
            # Ensure impact occurs during the current attack, not after its resolution.
            if count:
                self.assertTrue(lab.command({"action":"turn","amount":1}))
                self.assertGreater(s["pending"]["a"]["due"],s["tick"]+1)
            hp=w.characters["a"].hp
            s["swing"]={"target":"a","tile":[8,9],"due":s["tick"]+1}
            lab.step();results.append(hp-w.characters["a"].hp)
        self.assertGreater(results[1],results[0])
        self.assertEqual(sc.rotation_risk(s,"a"),1)
        self.assertNotIn("a",s["pending"])
    def test_rejected_pack_has_feedback_and_cannot_overfill(self):
        lab=Lab(lobby=True);s=sc.state(lab.w);w=lab.w
        coat=next(b["id"] for b in carry.view(w,s,"a")["containers"] if b["side"]=="front")
        oid=w.add("stone",None,"carried",owner="a");w.sync()
        # A six-unit stone cannot fit in a four-unit compartment.
        w.objects[oid]["size"]=2
        self.assertFalse(lab.command({"action":"pack","id":oid,"container":coat}))
        self.assertIn("容量不足",lab.snapshot()["pack_notice"])
        self.assertEqual(lab.snapshot()["pack_revision"],1)
