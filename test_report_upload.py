import base64
import tempfile
import unittest
from pathlib import Path
from report_upload import upload_report,ReportUploadError,REPOSITORY

class UploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"report_123_456.zip"
        self.path.write_bytes(b"test report")
        self.calls=[]
    def api(self,endpoint,method="GET",payload=None):
        self.calls.append((endpoint,method,payload))
        if method=="GET": return {"full_name":REPOSITORY,"private":True,"has_issues":True}
        if method=="PUT":
            self.assertEqual(base64.b64decode(payload["content"]),b"test report")
            return {"commit":{"sha":"a"*40}}
        return {"html_url":"https://github.com/"+REPOSITORY+"/issues/1"}
    def test_private_upload_and_issue(self):
        self.assertTrue(upload_report(self.path,"測試",self.api).endswith("/issues/1"))
        self.assertEqual([x[1] for x in self.calls],["GET","PUT","GET","POST"])
        self.assertIn("測試",self.calls[-1][2]["body"])
        self.assertTrue(self.path.exists())
    def test_refuses_public(self):
        def public(endpoint,method="GET",payload=None):
            self.calls.append(method)
            return {"full_name":REPOSITORY,"private":False,"has_issues":True}
        with self.assertRaises(ReportUploadError): upload_report(self.path,api=public)
        self.assertEqual(self.calls,["GET"])
    def test_partial_failure(self):
        def fails(endpoint,method="GET",payload=None):
            if method=="POST": raise OSError("network")
            return self.api(endpoint,method,payload)
        with self.assertRaisesRegex(ReportUploadError,"ZIP 已上傳"): upload_report(self.path,api=fails)
        self.assertTrue(self.path.exists())
