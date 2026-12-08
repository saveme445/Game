from pathlib import Path
import json
from combat_replay import Recorder
from test_ritual_challenge import run
out=Path("evidence");out.mkdir(exist_ok=True)
rows={}
for mode in ("guard","idle"):
    with Recorder(out/(mode+".gz"),Path("VERSION").read_text().strip(),{"mode":"ritual-challenge","input":"automated guard input demo" if mode=="guard" else "no input"}) as tape:
        _,row=run(mode=="guard",record=tape.add)
    rows[mode]=row
(out/"comparison.json").write_text(json.dumps(rows,indent=2))
print("RECORD_COMPARISON",rows)
