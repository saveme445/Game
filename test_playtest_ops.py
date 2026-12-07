import unittest
from godot_bridge import Lab
class OpsTests(unittest.TestCase):
    def test_ai_configuration(self):
        l=Lab(lobby=True)
        for key,value in (("lab_policy","bt"),("duel_policy_a","utility"),("duel_policy_b","bt"),("duel_opponent","lancer"),("lab_monster","sentinel")):
            self.assertTrue(l.command({"action":key,"id":value}))
        self.assertFalse(l.command({"action":"lab_policy","id":"unknown"}))
        self.assertTrue(l.enter("pvp"))
        self.assertEqual(l.duel["policies"],{"a":"utility","b":"bt"})
        self.assertEqual(l.duel["builds"]["b"],"lancer")
        for _ in range(5):l.step()
    def test_pve_selection(self):
        l=Lab(lobby=True);self.assertTrue(l.command({"action":"lab_policy","id":"bt"}));l.enter("observe")
        self.assertEqual(l.tactical_policy,"bt")
    def test_report_allowlist(self):
        import tempfile,json
        from pathlib import Path
        from playtest_report import Report
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json";r=Report(p)
            v={"scenario":"solo","combat_role":"archer","monster_choice":"ridgeback","tick":1,"hp":100,"secret":"private chat","shot_stats":{"shots":2,"hits":1}}
            r.observe(v,4,100);r.observe(dict(v,tick=2),6,200);r.flush()
            doc=json.loads(p.read_text(encoding="utf-8"))
            self.assertNotIn("private chat",p.read_text(encoding="utf-8"));self.assertEqual(doc["groups"][0]["shots"],2)
            self.assertEqual(doc["groups"][0]["mean_ms"],5)
    def test_update_check_no_install(self):
        import tempfile
        from pathlib import Path
        from update_check import check
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"VERSION").write_text("old",encoding="utf-8")
            self.assertFalse(check(p,lambda:{"schema":1,"version":"new"})["same"])
            self.assertEqual((p/"VERSION").read_text(encoding="utf-8"),"old")
    def test_verified_staging(self):
        import hashlib,io,tempfile
        from pathlib import Path
        from update_check import stage,NAMES
        data=b"sample archive"
        m={"tag":"combat-lab-test","assets":{"portable":{"name":NAMES["portable"],"size":len(data),"sha256":hashlib.sha256(data).hexdigest()}}}
        with tempfile.TemporaryDirectory() as d:
            target=stage(m,"portable",d,lambda url,timeout:io.BytesIO(data))
            self.assertEqual(target.read_bytes(),data)
            with self.assertRaises(ValueError):stage(m,"portable",d,lambda url,timeout:io.BytesIO(b"x"*len(data)))
            self.assertEqual(target.read_bytes(),data)
            self.assertEqual(list(Path(d).rglob("*.part")),[])
