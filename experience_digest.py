"""Compact, contextual battle memories; no tick traces or per-fight action histories."""
import argparse,json
from pathlib import Path
from collections import defaultdict,Counter

def summarize(rows,mode):
    groups=defaultdict(Counter)
    for r in rows:
        if mode=="pvp":
            for cid,other in (("a","b"),("b","a")):
                k=(r[cid],r[other],r["policy_"+cid],r["opening"])
                c=groups[k];c["n"]+=1;c["win" if r["winner"]==cid else "timeout" if r["winner"]=="timeout" else "draw" if r["winner"]=="draw" else "loss"]+=1
                c["shots"]+=r.get("shots",{}).get(cid,0);c["hits"]+=r.get("arrow_hits",{}).get(cid,0)
                c["hp_sum"]+=r["hp"][cid]
        else:
            k=(r["preset"],r["monster"],r["policy"],r["opening"]);c=groups[k];c["n"]+=1
            c[{"player_win":"win","monster_win":"loss","timeout":"timeout"}[r["result"]]]+=1
            c["hp_sum"]+=r["hp"];c["enemy_hp_sum"]+=r["beast_hp"];c["shots"]+=r.get("shots",0);c["hits"]+=r.get("hits",0)
    result=[]
    for k,c in sorted(groups.items()):
        notes=[]
        if c["timeout"]>c["n"]*.4:notes.append("對峙未決偏多：驗證主動創造機會，而非強制判敗")
        if c["loss"]>c["win"]:notes.append("此對手下敗多於勝：需配對重賽驗證")
        if c["shots"] and c["hits"]/c["shots"]<.4:notes.append("射擊成功率低：驗證視線、出招時機與遊戲彈道")
        result.append({"context":list(k),"counts":dict(c),"reflection":notes[:3]})
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--engine",required=True);p.add_argument("--mode",choices=["pvp","pve"],required=True);a=p.parse_args()
    d=json.loads(a.input.read_text(encoding="utf-8"));rows=d["rows"] if isinstance(d,dict) else d
    data={"schema":2,"engine":a.engine,"mode":a.mode,"fights":len(rows),"memories":summarize(rows,a.mode),"caution":"observational summaries, not causal action values; keep versions separate"}
    a.out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    print("MEMORY_SUMMARY "+json.dumps({"mode":a.mode,"fights":len(rows),"contexts":len(data["memories"])},ensure_ascii=False))
if __name__=="__main__":main()
