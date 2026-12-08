import tempfile,unittest
from pathlib import Path
from asset_codec import encode,decode
class Codec(unittest.TestCase):
    def test_roundtrip_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);raw=bytes(range(256))*300;(p/'original.png').write_bytes(raw)
            m=encode(p/'original.png',p/'encoded');self.assertEqual(len(m['parts']),4)
            decode(p/'encoded',p/'restored.png');self.assertEqual((p/'restored.png').read_bytes(),raw)
            (p/'encoded'/'000001.b64').write_text('AAAA')
            with self.assertRaises(ValueError):decode(p/'encoded',p/'bad.png')
            self.assertFalse((p/'bad.png').exists())
if __name__=='__main__':unittest.main()
