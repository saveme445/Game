import json,sqlite3,tempfile,unittest
from pathlib import Path
from feedback_receiver import ingest,validate
from playtest_report import Report
class ReceiverTests(unittest.TestCase):
    def test_aggregate_not_raw(self):
        r=Report(endpoint="https://example.invalid/v1/report");r.observe({"scenario":"solo","tick":1},3,100)
        d=r.document()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"a.sqlite";ingest(p,d);ingest(p,d)
            with sqlite3.connect(p) as db:
                n,raw=db.execute("SELECT reports,payload FROM aggregate").fetchone()
                self.assertEqual(n,2);self.assertEqual(json.loads(raw)["samples"],2)
        d["groups"][0]["name"]="not allowed"
        with self.assertRaises(ValueError):validate(d)
