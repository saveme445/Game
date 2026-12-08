"""Import existing original PNGs or the original source ZIP without recompression.
Run with Python 3.9+ in an authenticated repository checkout.
  python art/chapter01/tools/import_sources.py /path/to/CLAUSUS-chapter01-art-source-v01.zip
  python art/chapter01/tools/import_sources.py /path/to/original-png-directory
This script does not push or send any files anywhere. Review and commit afterward.
"""
from pathlib import Path
import argparse,hashlib,json,zipfile,os,tempfile
ROOT=Path(__file__).resolve().parents[1]
def check(a,b):
    if len(b)!=a['size'] or hashlib.sha256(b).hexdigest()!=a['sha256']:
        raise ValueError('original byte mismatch: '+a['id'])
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);src=p.parse_args().source
    rows=json.loads((ROOT/'manifest.json').read_text())['assets'];staged=[]
    if src.is_file():
        with zipfile.ZipFile(src) as z:
            for a in rows:
                name='art/chapter01/'+a['path']
                info=z.getinfo(name)
                if info.file_size!=a['size']:raise ValueError('size mismatch: '+name)
                b=z.read(name);check(a,b);staged.append((a,b))
    elif src.is_dir():
        for a in rows:
            choices=[src/a['original'],src/Path(a['path']).name,src/a['path'],src/'art'/'chapter01'/a['path']]
            q=next((x for x in choices if x.is_file()),None)
            if q is None:raise FileNotFoundError(a['original'])
            b=q.read_bytes();check(a,b);staged.append((a,b))
    else:raise FileNotFoundError(src)
    # Validate every input and every existing destination before writing anything.
    for a,b in staged:
        dest=ROOT/a['path']
        if dest.exists():check(a,dest.read_bytes())
    for a,b in staged:
        dest=ROOT/a['path'];dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as f:
                f.write(b);temp=Path(f.name)
            os.replace(temp,dest)
    print('IMPORTED_ORIGINALS_OK',len(staged),sum(len(b) for _,b in staged))
if __name__=='__main__':main()
