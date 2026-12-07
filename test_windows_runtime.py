import unittest
from windows_runtime import assess,installed_models,probe_model,GIB,MODEL
from basic_agent import decide,reply
from scenario_tree import start
from agent import grounded_choices
class WindowsRuntimeTests(unittest.TestCase):
    def facts(self,**kwargs):
        return dict({"system":"Windows","arch":"amd64","build":19045,"cores":4,"total_ram":8*GIB,"available_ram":4*GIB,"free_disk":10*GIB},**kwargs)
    def test_low_ram_basic(self):
        r=assess(self.facts()); self.assertTrue(r["ok"]); self.assertEqual(r["suggested_mode"],"basic")
    def test_modern_pc_optional_model(self):
        r=assess(self.facts(total_ram=32*GIB,available_ram=18*GIB,build=26100)); self.assertTrue(r["ok"]); self.assertEqual(r["suggested_mode"],"model_optional")
    def test_unsupported_profiles(self):
        for kw in ({"arch":"arm64"},{"build":9600},{"free_disk":100},{"available_ram":100},{"total_ram":2*GIB}):
            with self.subTest(kw=kw): self.assertFalse(assess(self.facts(**kw))["ok"])
    def test_no_ollama(self):
        def broken(*a,**k): raise ConnectionRefusedError()
        self.assertEqual(installed_models(broken),[])
        with self.assertRaises(ValueError): probe_model(MODEL,broken)
    def test_actual_model_probe_contract(self):
        def fake(path,body=None,timeout=2):
            if path=="/api/tags": return {"models":[{"name":MODEL}]}
            self.assertEqual(path,"/api/chat"); self.assertEqual(body["options"]["num_ctx"],4096)
            return {"message":{"content":"OK"}}
        self.assertTrue(probe_model(MODEL,fake))
    def test_basic_agent_valid_choices(self):
        w=start(42,480)
        for cid in w.characters:
            obs=w.observe(cid)
            a=decide(obs)["action"]; a.pop("text",None)
            self.assertIn(a,[c["action"] for c in grounded_choices(obs)])
        self.assertIn("勞役",reply(w.observe("d"),"Alden","為什麼要勞役")["reply"])
