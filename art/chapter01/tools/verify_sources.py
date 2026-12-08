"""Verify exact original PNGs before regenerating rig parts."""
from pathlib import Path
import hashlib,json
from PIL import Image
root=Path(__file__).resolve().parents[1]
m=json.loads((root/'manifest.json').read_text())
bad=[]
for a in m['assets']:
    p=root/a['path']
    if not p.is_file():
        bad.append(a['path']+' missing');continue
    if p.stat().st_size!=a['size'] or hashlib.sha256(p.read_bytes()).hexdigest()!=a['sha256']:
        bad.append(a['path']+' byte mismatch');continue
    with Image.open(p) as im:
        if im.format!='PNG' or list(im.size)!=a['dimensions']:bad.append(a['path']+' format/dimensions mismatch')
if bad:raise SystemExit('\n'.join(bad))
print('CHAPTER01_SOURCE_OK',len(m['assets']))
