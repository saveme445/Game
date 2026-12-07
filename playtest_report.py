"""Opt-in, local-only, bounded summaries. No names, chat, raw commands, saves, paths or device IDs."""
import json,math
from pathlib import Path
from collections import Counter
VERSION=Path(__file__).resolve().parent/"VERSION"
if not VERSION.exists():VERSION=VERSION.parent.parent/"VERSION"
def version():
    try:return VERSION.read_text(encoding="utf-8").strip()
    except OSError:return "unknown"
MODES={"solo","group","rival","chapter","none"}
ROLES={"auto","vanguard","skirmisher","arcanist","spellblade","archer","sniper","lancer"}
MONSTERS={"ridgeback","elder","stalker","sentinel","pursuer","spell_hunter"}
POLICIES={"baseline","classic","bt","utility"}
def enum(x,allowed):return x if isinstance(x,str) and x in allowed else "other"
def num(x):
    return round(x,2) if isinstance(x,(int,float)) and math.isfinite(x) else 0
class Report:
    def __init__(self,path):
        self.path=Path(path);self.groups={};self.current=None;self.previous_tick=-1;self.samples=0;self.previous_shots=0;self.previous_hits=0;self.outcome=None
    def observe(self,v,ms,wire_bytes):
        if v.get("lobby"):
            self.current=None;self.previous_tick=-1;return
        settings=v.get("ai_settings",{})
        key=(enum(v.get("scenario"),MODES),enum(v.get("combat_role"),ROLES),enum(v.get("monster_choice"),MONSTERS),enum(settings.get("lab_policy"),POLICIES),"large" if v.get("arena_size")==[500,250] else "normal","ai" if v.get("observer") not in (None,"off") else "manual")
        if key not in self.groups:
            if len(self.groups)>=64:return
            self.groups[key]={"segments":0,"samples":0,"sum_ms":0,"max_ms":0,"over_100_ms":0,"sum_wire_bytes":0,"shots":0,"hits":0,"player_ko":0,"beast_ko":0}
        row=self.groups[key];tick=v.get("tick",0)
        if self.current!=key or tick<self.previous_tick:
            row["segments"]+=1;self.previous_shots=0;self.previous_hits=0;self.outcome=None
        self.current=key;self.previous_tick=tick
        row["samples"]+=1;row["sum_ms"]+=num(ms);row["max_ms"]=max(row["max_ms"],num(ms));row["over_100_ms"]+=int(ms>100);row["sum_wire_bytes"]+=wire_bytes
        shots=v.get("shot_stats",{});a=int(num(shots.get("shots",0)));b=int(num(shots.get("hits",0)))
        row["shots"]+=max(0,a-self.previous_shots);row["hits"]+=max(0,b-self.previous_hits);self.previous_shots=a;self.previous_hits=b
        # Only count a definite defeat once. Hidden beast health is not a kill.
        if v.get("hp",1)<=0 and self.outcome is None:row["player_ko"]+=1;self.outcome="player_ko"
        elif v.get("beast") is not None and v.get("beast_hp",1)<=0 and self.outcome is None and key[0] in ("solo","group"):row["beast_ko"]+=1;self.outcome="beast_ko"
        self.samples+=1
        if self.samples%50==0:self.flush()
    def flush(self):
        rows=[]
        for key,row in sorted(self.groups.items()):
            rows.append({"context":list(key),**row,"mean_ms":round(row["sum_ms"]/max(1,row["samples"]),2)})
        self.path.parent.mkdir(parents=True,exist_ok=True);tmp=self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"schema":1,"version":version(),"consent":"local export only; share manually if desired","groups":rows},ensure_ascii=False,indent=2),encoding="utf-8")
        tmp.replace(self.path)
