"""Lossless text transport for binary assets. Python standard library only."""
import argparse,base64,hashlib,json,re
from pathlib import Path
def digest(b):return hashlib.sha256(b).hexdigest()
def encode(src,out,chunk=24576):
    if not 1<=chunk<=24576:raise ValueError("chunk size")
    b=Path(src).read_bytes();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for i,start in enumerate(range(0,len(b),chunk)):
        raw=b[start:start+chunk];name=f"{i:06d}.b64"
        (out/name).write_text(base64.b64encode(raw).decode("ascii")+"\n",encoding="ascii")
        rows.append(dict(name=name,size=len(raw),sha256=digest(raw)))
    m=dict(schema=1,name=Path(src).name,size=len(b),sha256=digest(b),parts=rows)
    (out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
    return m
def decode(src,dest):
    src=Path(src);dest=Path(dest);m=json.loads((src/"manifest.json").read_text())
    if m["schema"]!=1:raise ValueError("schema")
    chunks=[]
    for i,p in enumerate(m["parts"]):
        if p["name"]!=f"{i:06d}.b64":raise ValueError("part order")
        b=base64.b64decode((src/p["name"]).read_text().strip(),validate=True)
        if len(b)!=p["size"] or digest(b)!=p["sha256"]:raise ValueError("part integrity")
        chunks.append(b)
    b=b"".join(chunks)
    if len(b)!=m["size"] or digest(b)!=m["sha256"]:raise ValueError("asset integrity")
    if dest.exists() and dest.read_bytes()!=b:raise FileExistsError(dest)
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);return m
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["encode","decode"]);p.add_argument("source");p.add_argument("destination");a=p.parse_args()
    print(json.dumps((encode if a.mode=="encode" else decode)(a.source,a.destination)))
