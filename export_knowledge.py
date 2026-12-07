"""Export authoritative runtime plans, one row for every fixed knowledge subset."""
import argparse,json
from pathlib import Path
import magic_composition as c
import parallel_magic as m
def build():
    data=[]
    for spell in c.RECIPES:
        for known,result in c.variants(spell):
            data.append({"id":spell,"known":known,**result})
    return {"schema":1,"count":len(data),"variants":data}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",default="knowledge/variants.json");a=p.parse_args()
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(build(),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
