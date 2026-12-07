"""Iteration 3: use 21b results to propose an anti-cast species, then measure.
No same-fight buffs, no model training, no claim of generalization."""
import json,argparse
from pathlib import Path
from combat_trials import run
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    builds=[("arcanist","staff","concentration"),("spellblade","short_sword","concentration"),("skirmisher","dagger","footwork"),("vanguard","greatsword","economy"),("spellblade","spear","concentration"),("vanguard","spear","economy")]
    rows=[]
    for preset,kit,talent in builds:
        for opening in ("standard","offset"):
            row=run(a.out/(preset+"-"+kit+"-"+opening+".jsonl"),preset,kit,talent,"spellhunter",opening=opening)
            rows.append(row);print("COUNTER_RESULT",json.dumps(row,ensure_ascii=True))
    (a.out/"summary.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
