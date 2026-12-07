"""Opt-in bounded summaries, memory-only until explicit HTTPS submission."""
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
    def __init__(self,path=None,endpoint=None):
        self.path=Path(path) if path else None;self.endpoint=endpoint;self.groups={};self.current=None;self.previous_tick=-1;self.samples=0;self.previous_shots=0;self.previous_hits=0;self.outcome=None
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
        # Never write periodic player feedback to disk.
        if self.path is not None and self.samples%50==0:self.flush()
    def document(self):
        rows=[]
        for key,row in sorted(self.groups.items()):
            rows.append({"context":list(key),**row,"mean_ms":round(row["sum_ms"]/max(1,row["samples"]),2)})
        return {"schema":1,"version":version(),"consent":"explicit session opt-in","groups":rows}
    def flush(self):
        if self.path is not None: # legacy developer fixture only
            self.path.parent.mkdir(parents=True,exist_ok=True);tmp=self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.document(),ensure_ascii=False),encoding="utf-8");tmp.replace(self.path)
        elif self.endpoint and self.samples:
            submit(self.endpoint,self.document())

def submit(endpoint,doc,opener=None):
    import urllib.request,urllib.parse
    u=urllib.parse.urlsplit(endpoint)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.fragment:raise ValueError("HTTPS endpoint required")
    data=json.dumps(doc,ensure_ascii=False,separators=(",",":")).encode("utf-8")
    if len(data)>65536:raise ValueError("Report too large")
    # Refuse redirects to avoid sharing with another destination.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kw):return None
    req=urllib.request.Request(endpoint,data=data,headers={"Content-Type":"application/json"},method="POST")
    with (opener or urllib.request.build_opener(NoRedirect()).open)(req,timeout=5) as r:
        if r.status not in (200,201,202,204):raise OSError("Report rejected")
