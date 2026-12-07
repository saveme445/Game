import unittest,json
from playtest_report import Report,submit
class FeedbackTransportTests(unittest.TestCase):
    def test_memory_only_and_transport(self):
        r=Report(endpoint="https://example.invalid/feedback")
        r.observe({"scenario":"solo","tick":1,"secret":"private"},5,100)
        self.assertIsNone(r.path)
        class Response:
            status=204
            def __enter__(self):return self
            def __exit__(self,*args):pass
        def sender(req,timeout):
            self.assertEqual(req.full_url,"https://example.invalid/feedback")
            self.assertNotIn(b"private",req.data)
            self.assertEqual(json.loads(req.data)["groups"][0]["samples"],1)
            return Response()
        submit(r.endpoint,r.document(),sender)
        with self.assertRaises(ValueError):submit("http://example.invalid",r.document(),sender)
