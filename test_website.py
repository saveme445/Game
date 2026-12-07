from html.parser import HTMLParser
from pathlib import Path
import unittest,json,xml.etree.ElementTree as ET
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
        pages=list(ROOT.glob("*.html"));self.assertEqual(len(pages),29)
        for file in pages:
            p=Page();p.feed(file.read_text(encoding="utf-8"))
            for href in p.links:
                if href.startswith("#") and len(href)>1:self.assertIn(href[1:],p.ids)
                elif not href.startswith(("http://","https://","#")):
                    target,sep,fragment=href.partition("#")
                    self.assertTrue((ROOT/target).is_file(),href)
                    if sep and fragment:
                        target_page=Page();target_page.feed((ROOT/target).read_text(encoding="utf-8"))
                        self.assertIn(fragment,target_page.ids,href)
            for src,alt in p.images:
                self.assertTrue(alt)
                self.assertTrue((ROOT/src).is_file(),src)
                if src.endswith(".svg"):ET.parse(ROOT/src)
                elif src.endswith(".png"):self.assertEqual((ROOT/src).read_bytes()[:8],b"\x89PNG\r\n\x1a\n")
        ET.parse(ROOT/"dawn.svg")
    def test_knowledge_matches_runtime(self):
        import magic_composition as c,magic_physics as p
        from export_knowledge import build
        data=json.loads((ROOT.parent/"knowledge/magic_catalog.json").read_text(encoding="utf-8"))
        self.assertEqual({f["id"]:f["nodes"] for f in data["families"]},c.requirements())
        self.assertEqual({n["id"] for n in data["nodes"]},set(p.PRIMITIVES)|set(c.NEW))
        self.assertEqual(len({frozenset(x["spells"]) for x in data["pairs"]}),36)
        import parallel_magic as m
        for pair in data["pairs"]:
            a,b=[m.SPELLS[x] for x in pair["spells"]]
            self.assertEqual(pair["full_budget"],{"sequence_mana":a["mana"]+b["mana"],"link_mana":a["mana"]+b["mana"]+2,"link_ticks":max(a["ticks"],b["ticks"])+4,"link_focus":a["focus"]+b["focus"]+5})
        self.assertEqual(build()["count"],464)
        stored=json.loads((ROOT.parent/"knowledge/variants.json").read_text(encoding="utf-8"))
        self.assertEqual(stored,build())
        js=(ROOT/"variants.js").read_text(encoding="utf-8").strip()
        self.assertEqual(json.loads(js.removeprefix("window.CLAUSUS_VARIANTS=").removesuffix(";")),stored)
        import magic_research as research
        js=(ROOT/"research-data.js").read_text(encoding="utf-8").strip()
        self.assertEqual(json.loads(js.removeprefix("window.CLAUSUS_RESEARCH=").removesuffix(";")),research.public_data())
