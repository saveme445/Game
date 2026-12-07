"""Reference receiver: localhost behind operator-controlled HTTPS reverse proxy.
Aggregate validated counters in SQLite; no raw request bodies, IPs or device identifiers retained.
Not a hosted endpoint. Configure TLS, proxy limits and retention before public deployment.
"""
import argparse,json,math,re,sqlite3,time,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
MAX_BYTES=65536
CONTEXT=[{"solo","group","rival","chapter","none","other"},{"auto","vanguard","skirmisher","arcanist","spellblade","archer","sniper","lancer","other"},{"ridgeback","elder","stalker","sentinel","pursuer","spell_hunter","other"},{"baseline","classic","bt","utility","other"},{"large","normal"},{"ai","manual"}]
COUNTERS=("segments","samples","sum_ms","max_ms","over_100_ms","sum_wire_bytes","shots","hits","player_ko","beast_ko")
def validate(doc):
    if not isinstance(doc,dict) or set(doc)!={"schema","version","consent","groups"} or doc["schema"]!=1 or doc["consent"]!="explicit session opt-in":raise ValueError("schema")
    if not isinstance(doc["version"],str) or not re.fullmatch(r"[A-Za-z0-9.-]{1,80}",doc["version"]):raise ValueError("version")
    groups=doc["groups"]
    if not isinstance(groups,list) or not 0<len(groups)<=64:raise ValueError("groups")
    seen=set()
    for r in groups:
        if not isinstance(r,dict) or set(r)!={"context","mean_ms",*COUNTERS}:raise ValueError("fields")
        k=r["context"]
        if not isinstance(k,list) or len(k)!=len(CONTEXT) or any(not isinstance(v,str) or v not in allowed for v,allowed in zip(k,CONTEXT)) or tuple(k) in seen:raise ValueError("context")
        seen.add(tuple(k))
        for f in (*COUNTERS,"mean_ms"):
            x=r[f]
            if type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1e12:raise ValueError("counter")
            if f not in ("sum_ms","max_ms","mean_ms") and type(x) is not int:raise ValueError("integer")
        if not 0<r["samples"]<=10_000_000 or r["segments"]>r["samples"] or r["over_100_ms"]>r["samples"]:raise ValueError("samples")
    return doc
def ingest(path,doc):
    validate(doc)
    with sqlite3.connect(path,timeout=5) as db:
        db.execute("CREATE TABLE IF NOT EXISTS aggregate(day TEXT, version TEXT, context TEXT, reports INTEGER, payload TEXT, PRIMARY KEY(day,version,context))")
        db.execute("BEGIN IMMEDIATE")
        day=time.strftime("%Y-%m-%d",time.gmtime())
        for r in doc["groups"]:
            ctx=json.dumps(r["context"],separators=(",",":"))
            old=db.execute("SELECT reports,payload FROM aggregate WHERE day=? AND version=? AND context=?",(day,doc["version"],ctx)).fetchone()
            c=json.loads(old[1]) if old else {k:0 for k in COUNTERS}
            for k in COUNTERS:c[k]=max(c[k],r[k]) if k=="max_ms" else c[k]+r[k]
            db.execute("INSERT OR REPLACE INTO aggregate VALUES (?,?,?,?,?)",(day,doc["version"],ctx,(old[0] if old else 0)+1,json.dumps(c,separators=(",",":"))))
        db.execute("DELETE FROM aggregate WHERE day < date('now','-90 days')")
class Receiver(BaseHTTPRequestHandler):
    # Deliberately suppress default HTTP request/IP log; proxy config must also do so.
    def log_message(self,*args):pass
    def do_POST(self):
        if self.path!="/v1/report":self.send_error(404);return
        try:
            if self.headers.get_content_type()!="application/json":raise ValueError("content")
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=MAX_BYTES:raise ValueError("length")
            data=json.loads(self.rfile.read(n))
            ingest(self.server.db_path,data)
        except (ValueError,TypeError,OverflowError):self.send_error(400);return
        except sqlite3.Error:self.send_error(503);return
        self.send_response(204);self.end_headers()
    def setup(self):
        super().setup();self.connection.settimeout(5)
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,required=True);p.add_argument("--port",type=int,default=8765);a=p.parse_args()
    a.db.parent.mkdir(parents=True,exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1",a.port),Receiver) as server:
        server.db_path=a.db;server.serve_forever()
if __name__=="__main__":main()
