"""Role/weapon commitment: earned by confirmed events, or once at low HP.
Timing enforced by authoritative ticks for humans and AI alike.
"""
import spatial_combat as sc
from parallel_magic import allow_physical
# label, evidence, threshold, reach, multiplier, shape, sequence
PROFILES={
 "greatsword":("不屈斷岳","perfect_guard",3,4,2.8,"cleave",("J","L","K","J")),
 "dagger":("無影終刃","backstab",3,1,2.4,"rear",("L","J","K","J","L")),
 "spear":("貫星槍勢","interrupt_hit",3,5,2.5,"lance",("J","K","J","L")),
 "short_sword":("魔刃共鳴","enchanted_hit",3,3,2.5,"wide",("J","L","J","K","L")),
 "staff":("星環解放","magic_success",4,0,1.0,"magic",("L","J","K","L","J")),
 "bow":("穿雲決射","arrow_hit",4,0,2.3,"ranged",("J","L","K","J")),
 "sniper":("斷界極光","shadow_break",5,220,.60,"laser",("L","J","L","K","J","K")),
 "unarmed":("絕境反擊","perfect_dodge",3,1,2.0,"line",("J","K","L","J"))}
PATTERNS={"sequence":("J","K","L"),"rhythm":("J","L","K")} # legacy import compatibility
def profile(w,s,cid):
    import equipment_model as gear
    kind=(gear.object_for(w,s,cid,"weapon") or {}).get("kind","unarmed")
    if kind=="bow" and cid in s.get("sniper_actors",[]):kind="sniper"
    return PROFILES.get(kind,PROFILES["unarmed"])
def credit(s,cid,kind):
    if not s.get("lab_training"):return
    rows=s.setdefault("commit_credit",{}).setdefault(cid,{})
    rows[kind]=min(10,rows.get(kind,0)+1)
def status(w,s,cid):
    p=profile(w,s,cid);c=w.characters[cid];n=s.get("commit_credit",{}).get(cid,{}).get(p[1],0)
    desperate=p[5]!="laser" and 0<c.hp<=.25*c.max_hp and cid not in s.get("commit_desperate",[])
    import shadow_ultimate as su
    prepared=p[5]!="laser" or (su.charge(s,cid)>=su.CHARGE_TICKS and su.distant(w,s,cid))
    return {"name":p[0],"evidence":p[1],"count":n,"required":p[2],"desperate":desperate,"cooldown":max(0,s.get("commit_ready",{}).get(cid,0)-s["tick"]),"earned":(n>=p[2] or desperate) and prepared,"charge":su.charge(s,cid) if p[5]=="laser" else 0,"charge_required":su.CHARGE_TICKS if p[5]=="laser" else 0}
def eligible(w,s,cid):
    if not s.get("lab_training") or cid not in s["positions"] or sc.busy(s,cid) or cid in s.get("special_attempt",{}) or w.characters[cid].stamina<20:return False
    if profile(w,s,cid)[5]=="magic" and w.characters[cid].mana<26:return False
    if not allow_physical(w,s,cid,"hunt_heavy"):return False
    if profile(w,s,cid)[5]=="laser" and not s.get("range_v2"):return False
    st=status(w,s,cid);return st["earned"] and st["cooldown"]==0
def begin(w,s,cid,mode):
    if mode not in PATTERNS or not eligible(w,s,cid):return False
    p=profile(w,s,cid);t=s["tick"];st=status(w,s,cid);w.characters[cid].stamina-=20
    if st["count"]>=p[2]:s["commit_credit"][cid][p[1]]-=p[2]
    else:s.setdefault("commit_desperate",[]).append(cid)
    # Failure consumes the opportunity too. No invulnerability or automatic target tracking.
    pattern=list(p[6]);step=6 if mode=="sequence" else 8
    s.setdefault("special_attempt",{})[cid]={"mode":mode,"index":0,"start":t,"deadline":t+step*len(pattern)+3,"pattern":pattern,"step":step,"first":step,"name":p[0],"weapon":p[5],"last":t}
    s["commit_ready"]=s.get("commit_ready",{});s["commit_ready"][cid]=t+100
    s["ready"][cid]=t+step*len(pattern)+4;s["buffer"].pop(cid,None)
    sc.presentation.emit(s,"commit_start",cid,origin=list(s["positions"][cid]),mode=mode,name=p[0]);return True
def fail(s,cid):
    s.setdefault("special_attempt",{}).pop(cid,None)
    s.get("shadow_charge",{}).pop(cid,None)
    s["ready"][cid]=s["tick"]+12;s["stagger"][cid]=s["tick"]+12
    sc.flash(s,cid,"戰技中斷")
    sc.presentation.emit(s,"commit_fail",cid,origin=s["positions"].get(cid))
def press(w,s,cid,key):
    a=s.get("special_attempt",{}).get(cid)
    if not a:return False
    t=s["tick"];i=a["index"];p=profile(w,s,cid);due=a["start"]+a["first"]+a["step"]*i
    if p[0]!=a["name"] or not allow_physical(w,s,cid,"hunt_heavy") or key!=a["pattern"][i] or t>a["deadline"] or t-a["last"]<3 or (a["mode"]=="rhythm" and abs(t-due)>2):
        fail(s,cid);return False
    a["index"]+=1;a["last"]=t
    sc.presentation.emit(s,"commit_beat",cid,origin=list(s["positions"][cid]),index=a["index"],mode=a["mode"])
    if a["index"]==len(a["pattern"]):
        s["special_attempt"].pop(cid);pos=s["positions"][cid]
        if p[5]=="laser":
            import shadow_ultimate as su
            if su.charge(s,cid)<su.CHARGE_TICKS or not su.distant(w,s,cid):fail(s,cid);return False
            s.get("conceal_until",{}).pop(cid,None)
            s.setdefault("revealed_until",{})[cid]=t+su.REVEAL_TICKS+12
            s["pending"][cid]={"due":t+12,"style":"heavy","origin":list(pos),"facing":list(s["facing"].get(cid,[1,0])),"reach":su.REACH,"power":1,"wide":True,"special":True,"laser":True,"commit_mode":a["mode"],"commit_name":p[0],"chain":0}
            s["ready"][cid]=t+35
        elif p[5]=="ranged":
            import ranged_combat as r
            s["ready"][cid]=t
            verb="sniper_shot" if cid in s.get("sniper_actors",[]) else "bow_power"
            if not sc.execute(w,cid,verb,s["facing"].get(cid)):fail(s,cid);return False
            s["pending"][cid].update(power=s["pending"][cid]["power"]*p[4],special=True,commit_mode=a["mode"],commit_name=p[0])
            if p[0]=="穿雲決射":s["pending"][cid]["pierce_arrow"]=True
        elif p[5]=="magic":
            import cast_modes
            s["ready"][cid]=t
            if not cast_modes.submit(w,s,cid,"fire_fan","normal",9):fail(s,cid);return False
            __import__("parallel_magic").init(s)["casting"][cid]["commit_name"]=p[0]
        else:
            s["pending"][cid]={"due":t+3,"style":"heavy","origin":list(pos),"facing":list(s["facing"].get(cid,[1,0])),"reach":p[3],"power":p[4],"wide":p[5] in ("wide","cleave"),"special":True,"commit_shape":p[5],"commit_mode":a["mode"],"commit_name":p[0],"chain":0}
            s["ready"][cid]=t+(24 if p[5]=="cleave" else 18 if p[5]=="lance" else 12)
        sc.presentation.emit(s,"commit_release",cid,origin=list(pos),mode=a["mode"],name=p[0],reach=p[3]);return True
    return True
def tick(w,s):
    for cid,a in list(s.get("special_attempt",{}).items()):
        t=s["tick"];due=a["start"]+a["first"]+a["step"]*a["index"]
        if (a.get("weapon")=="laser" and not __import__("shadow_ultimate").distant(w,s,cid)) or cid not in s["positions"] or w.characters[cid].hp<=0 or t<s["stagger"].get(cid,0) or t>a["deadline"] or (a["mode"]=="rhythm" and t>due+2):fail(s,cid)
