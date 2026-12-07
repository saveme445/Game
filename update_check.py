"""Explicit online release check and optional verified staging. Never install or execute."""
import hashlib,json,re,urllib.request
from pathlib import Path
SITE="https://saveme445.github.io/Game/release-manifest.json"
BASE="https://github.com/saveme445/Game/releases/download/"
NAMES={"portable":"CLAUSUS-CombatLab-Windows-x64-Portable.zip","setup":"CLAUSUS-CombatLab-Windows-x64-Setup.exe"}
def current(root):return (Path(root)/"VERSION").read_text(encoding="utf-8").strip()
def fetch_manifest():
    with urllib.request.urlopen(SITE,timeout=8) as r:
        raw=r.read(65537)
        if len(raw)>65536:raise ValueError("Manifest too large")
        return json.loads(raw)
def check(root,fetch=None):
    d=(fetch or fetch_manifest)()
    if not isinstance(d,dict):raise ValueError("Invalid manifest")
    v=d.get("version")
    if d.get("schema")!=1 or not isinstance(v,str) or len(v)>80:raise ValueError("Invalid release manifest")
    installed=current(root)
    print("Installed:",installed);print("Published:",v)
    print("Official downloads: https://saveme445.github.io/Game/playtest.html")
    print("Backup your data before installing. Downloading does not install or change your game.")
    return {"installed":installed,"published":v,"same":installed==v,"manifest":d}
def stage(manifest,kind,directory,opener=None):
    tag=manifest.get("tag","")
    if not isinstance(tag,str) or not re.fullmatch(r"combat-lab-[A-Za-z0-9.-]{1,70}",tag):raise ValueError("Invalid release tag")
    asset=manifest.get("assets",{}).get(kind,{})
    name=NAMES.get(kind);size=asset.get("size");digest=asset.get("sha256","")
    if not name or asset.get("name")!=name or type(size) is not int or not 0<size<=536870912 or not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest):raise ValueError("Invalid release asset")
    directory=Path(directory)/tag;directory.mkdir(parents=True,exist_ok=True)
    target=directory/name;tmp=directory/(name+".part");url=BASE+tag+"/"+name
    total=0;h=hashlib.sha256()
    try:
        with (opener or urllib.request.urlopen)(url,timeout=30) as response,tmp.open("wb") as out:
            while True:
                block=response.read(1024*1024)
                if not block:break
                total+=len(block)
                if total>size:raise ValueError("Unexpected download size")
                h.update(block);out.write(block)
        if total!=size or h.hexdigest()!=digest:raise ValueError("SHA-256 or size mismatch")
        tmp.replace(target)
    finally:
        if tmp.exists():tmp.unlink()
    return target
