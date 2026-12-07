"""Paired lab-only monster behavior ablation; never changes canonical encounter."""
from terrain_trials import hunt_trial
from collections import Counter
from pathlib import Path
import json,argparse
from pvp_duel import BUILDS
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data=[]
    for monster in ("stalker","pursuer","spell_hunter"):
        for role in BUILDS:
            for opening in ("near","long"):
                old=hunt_trial(role,monster,"utility",42,opening,450,"original")
                new=hunt_trial(role,monster,"utility",42,opening,450,"mobile")
                d={"role":role,"monster":monster,"opening":opening,"old":old["result"],"new":new["result"],"old_damage":old["damage_taken"],"new_damage":new["damage_taken"],"old_enemy_hp":old["beast_hp"],"new_enemy_hp":new["beast_hp"],"old_first_damage":old["first_damage_tick"],"new_first_damage":new["first_damage_tick"]}
                data.append(d);print("MONSTER_PAIR "+json.dumps(d),flush=True)
    summary={}
    for monster in ("stalker","pursuer","spell_hunter"):
        rows=[r for r in data if r["monster"]==monster]
        summary[monster]={"pairs":len(rows),"old_damage":round(sum(r["old_damage"] for r in rows),2),"new_damage":round(sum(r["new_damage"] for r in rows),2),"old":dict(Counter(r["old"] for r in rows)),"new":dict(Counter(r["new"] for r in rows)),"damage_increase":sum(r["new_damage"]>r["old_damage"] for r in rows)}
    a.out.mkdir(parents=True,exist_ok=False);(a.out/"balance.json").write_text(json.dumps({"schema":1,"pairs":len(data),"summary":summary,"promoted":False},indent=2),encoding="utf-8")
    print("MONSTER_SUMMARY "+json.dumps(summary),flush=True)
if __name__=="__main__":main()
