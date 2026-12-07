"""Offline CPU timing probe; not a minimum PC specification or population stress test."""
import json,platform,time,statistics
from godot_bridge import Lab
from godot_chapter import Chapter
import pvp_duel
def quant(values,p):
    a=sorted(values);return round(a[int((len(a)-1)*p)],3)
def probe(name,session,steps=160):
    phases={"step":[],"snapshot":[],"serialization":[],"total":[]};sizes=[];npc=len(session.w.characters)-1
    from snapshot_delta import Stream
    stream=Stream();delta_sizes=[]
    for _ in range(steps):
        t=time.perf_counter_ns();session.step();t1=time.perf_counter_ns()
        v=session.snapshot(render=True) if isinstance(session,Lab) else session.snapshot()
        t2=time.perf_counter_ns();payload=json.dumps(v,ensure_ascii=True,separators=(",",":")).encode();t3=time.perf_counter_ns()
        for k,d in (("step",t1-t),("snapshot",t2-t1),("serialization",t3-t2),("total",t3-t)):phases[k].append(d/1e6)
        sizes.append(len(payload));delta_sizes.append(len(json.dumps(stream.encode(v),ensure_ascii=True,separators=(",",":")).encode()))
    return {"case":name,"world_npc_count":npc,"samples":steps,"ms":{k:{"median":quant(v,.5),"p95":quant(v,.95),"max":round(max(v),3)} for k,v in phases.items()},"snapshot_bytes_median":int(statistics.median(sizes)),"delta_bytes_median":int(statistics.median(delta_sizes)),"wire_reduction":round(1-sum(delta_sizes)/sum(sizes),4),"over_100ms":sum(x>100 for x in phases["total"])}
def main():
    rows=[probe("chapter_basic",Chapter())]
    l=Lab(lobby=True);l.enter("large");rows.append(probe("manual_large",l))
    l=Lab(lobby=True);l.enter("rival");pvp_duel.configure(l,"sniper","lancer","bt","utility","long");rows.append(probe("duel_large",l))
    print("PERF_PROBE "+json.dumps({"platform":platform.system(),"python":platform.python_version(),"rows":rows}),flush=True)
if __name__=="__main__":main()
