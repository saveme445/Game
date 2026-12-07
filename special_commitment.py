"""Opt-in laboratory techniques. Normal attack inputs never enter this recognizer."""
import spatial_combat as sc
from parallel_magic import allow_physical
PATTERNS={"sequence":("J","K","L"),"rhythm":("J","L","K")}
def eligible(w,s,cid):
    if __import__("ranged_combat").equipped(w,s,cid):return False
    if cid not in s["positions"] or sc.busy(s,cid) or cid in s.get("special_attempt",{}) or w.characters[cid].stamina<20 or not allow_physical(w,s,cid,"hunt_heavy"):return False
    p=s["positions"][cid]
    return (w.settlement["hunt"]["beast_hp"]>0 and s.get("beast") is not None and sc.distance(p,s["beast"])<=3) or any(k!=cid and sc.distance(p,q)<=3 for k,q in s["positions"].items())
def begin(w,s,cid,mode):
    if mode not in PATTERNS or not eligible(w,s,cid):return False
    t=s["tick"];w.characters[cid].stamina-=20
    s.setdefault("special_attempt",{})[cid]={"mode":mode,"index":0,"start":t,"deadline":t+(20 if mode=="sequence" else 32),"pattern":list(PATTERNS[mode])}
    s["ready"][cid]=t+33;s["buffer"].pop(cid,None)
    sc.presentation.emit(s,"commit_start",cid,origin=list(s["positions"][cid]),mode=mode);return True
def fail(s,cid):
    s.setdefault("special_attempt",{}).pop(cid,None)
    s["ready"][cid]=s["tick"]+12;s["stagger"][cid]=s["tick"]+12
    sc.flash(s,cid,"戰技失敗・硬直")
    sc.presentation.emit(s,"commit_fail",cid,origin=s["positions"].get(cid))
def press(w,s,cid,key):
    a=s.get("special_attempt",{}).get(cid)
    if not a:return False
    t=s["tick"];i=a["index"]
    if not allow_physical(w,s,cid,"hunt_heavy") or key!=a["pattern"][i] or t>a["deadline"] or (a["mode"]=="rhythm" and abs(t-(a["start"]+8+10*i))>2):
        fail(s,cid);return False
    a["index"]+=1
    sc.presentation.emit(s,"commit_beat",cid,origin=list(s["positions"][cid]),index=a["index"],mode=a["mode"])
    if a["index"]==len(a["pattern"]):
        s["special_attempt"].pop(cid)
        p=s["positions"][cid]
        s["pending"][cid]={"due":t+3,"style":"heavy","origin":list(p),"facing":list(s["facing"].get(cid,[1,0])),"reach":2,"power":1.5,"wide":True,"special":True,"chain":0}
        s["ready"][cid]=t+12;sc.flash(s,cid,"戰技成功")
        sc.presentation.emit(s,"commit_release",cid,origin=list(p),mode=a["mode"])
    return True
def tick(w,s):
    for cid,a in list(s.get("special_attempt",{}).items()):
        t=s["tick"]
        if cid not in s["positions"] or w.characters[cid].hp<=0 or t<s["stagger"].get(cid,0) or t>a["deadline"] or (a["mode"]=="rhythm" and t>a["start"]+8+10*a["index"]+2):
            fail(s,cid)
