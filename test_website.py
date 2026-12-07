from html.parser import HTMLParser
from pathlib import Path
import unittest,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent/"website"
class Page(HTMLParser):
    def __init__(self):super().__init__();self.ids=set();self.links=[];self.images=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if "id" in d:self.ids.add(d["id"])
        if tag=="a":self.links.append(d.get("href",""))
        if tag=="img":self.images.append((d.get("src"),d.get("alt")))
class WebsiteTests(unittest.TestCase):
    def test_local_assets_and_anchors(self):
        p=Page();p.feed((ROOT/"index.html").read_text(encoding="utf-8"))
        for href in p.links:
            if href.startswith("#") and len(href)>1:self.assertIn(href[1:],p.ids)
        self.assertGreaterEqual(len(p.images),4)
        for src,alt in p.images:
            self.assertTrue(alt);ET.parse(ROOT/src)
        ET.parse(ROOT/"dawn.svg")
