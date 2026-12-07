"""Explicit user-triggered online check; downloads/installs nothing automatically."""
import json,urllib.request
from pathlib import Path
SITE="https://saveme445.github.io/Game/release-manifest.json"
def current(root):return (Path(root)/"VERSION").read_text(encoding="utf-8").strip()
def check(root,fetch=None):
    if fetch is None:
        def fetch():
            with urllib.request.urlopen(SITE,timeout=8) as r:
                raw=r.read(65537)
                if len(raw)>65536:raise ValueError("Manifest too large")
                return json.loads(raw)
    d=fetch();v=d.get("version")
    if d.get("schema")!=1 or not isinstance(v,str) or len(v)>80:raise ValueError("Invalid release manifest")
    installed=current(root)
    print("Installed:",installed);print("Published:",v)
    print("Official downloads: https://saveme445.github.io/Game/playtest.html")
    print("Backup your data before installing. No automatic download or installation.")
    return {"installed":installed,"published":v,"same":installed==v}
