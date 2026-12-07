"""Fetch pinned open-source font and license before Godot import/export."""
from pathlib import Path
import urllib.request,hashlib
ROOT=Path(__file__).resolve().parent/"godot_client"/"fonts"
BASE="https://raw.githubusercontent.com/notofonts/noto-cjk/523d033d6cb47f4a80c58a35753646f5c3608a78/"
def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    for rel,name,sha in (("Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf","NotoSansCJKtc-Regular.otf","f9376bae1d421520f73a3c6c9d50b22f89548301"),("LICENSE","OFL.txt","d952d62c065f3f35fb83a173496e90b21525aef3")):
        dest=ROOT/name
        with urllib.request.urlopen(BASE+rel,timeout=90) as response:data=response.read(25_000_001)
        if not 0<len(data)<=25_000_000 or (name.endswith(".otf") and data[:4]!=b"OTTO") or (name=="OFL.txt" and b"SIL OPEN FONT LICENSE" not in data):raise ValueError("Invalid font resource "+name)
        if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=sha:raise ValueError("Font source integrity mismatch "+name)
        dest.write_bytes(data)
if __name__=="__main__":main()
