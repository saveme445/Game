"""Fetch pinned open-source font and license before Godot import/export."""
from pathlib import Path
import urllib.request
ROOT=Path(__file__).resolve().parent/"godot_client"/"fonts"
BASE="https://raw.githubusercontent.com/notofonts/noto-cjk/Sans2.004/Sans/"
def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    for rel,name in (("OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf","NotoSansCJKtc-Regular.otf"),("LICENSE","OFL.txt")):
        dest=ROOT/name
        with urllib.request.urlopen(BASE+rel,timeout=90) as response:data=response.read(25_000_001)
        if not 0<len(data)<=25_000_000 or (name.endswith(".otf") and data[:4]!=b"OTTO") or (name=="OFL.txt" and b"SIL OPEN FONT LICENSE" not in data):raise ValueError("Invalid font resource "+name)
        dest.write_bytes(data)
if __name__=="__main__":main()
