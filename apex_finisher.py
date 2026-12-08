"""Experimental finisher trial, isolated from full raid and old Apex mode.
Real damage, finite costs, telegraphs, object collision and confirmed FX events."""
import math
import apex_showcase as ap, spatial_combat as sc, arena_grid as grid, battle_terrain as bt
import endurance_raid as en, eclipse_raid as e, damage_falloff as falloff
import beast_magic as bm
MOB="abyss_0_0"
def configure(lab):
    ap.configure(lab)
    w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"];a=d["apex"]
    a["finisher"]={"wave":None,"ward":None,"decoy":None,"pounce":None,"impact":None,"charge":0,"events":[]}
    # A shorter, clearly designated training duel; full 20k boss unchanged elsewhere.
    b=w.characters[e.BOSS];b.combat_hp_cap=1800;b.hp=b.max_hp
    r["finished"]=True;r["channels"]={}
    e.spawn(lab)
    p=s["positions"]["a"]
    for i,cid in enumerate(("abyss_0_0","abyss_0_1","abyss_0_2")):
        c=w.characters[cid];c.combat_hp_cap=150 if i<2 else 240;c.hp=c.max_hp
        s["positions"][cid]=list(grid.near((p[0]+5+i*3,p[1]+(i-1)*3),en.blocked(w,s,cid),sc.dimensions(s)))
    d["next_attack"]=180;d["next_summon"]=1201;lab.scenario="apex_finisher"
    return lab
def emit(s,k,**kw):
    f=s["twenty"]["apex"]["finisher"];f["events"].append(dict(kind=k,tick=s["tick"],**kw));del f["events"][:-32]
def action(lab,k):
    w=lab.w;s=sc.state(w);a=s["twenty"]["apex"];f=a["finisher"];c=w.characters["a"];t=s["tick"];p=s["positions"].get("a")
    if p is None or c.hp<=0 or a["status"]!="ongoing" or a["cast"] or bm.active(s,"a","silence"):return False
    if k=="crescent":
        if f["wave"] or sc.busy(s,"a") or c.stamina<14 or c.mana<8:return False
        c.stamina-=14;c.mana-=8;s["ready"]["a"]=t+12
        facing=s["facing"]["a"][:];f["wave"]={"start":t,"due":t+5,"origin":p[:],"facing":facing,"step":0,"hit":[],"cells":[],"stopped":[]}
        emit(s,"swing",origin=p[:],facing=facing);return True
    if k=="barrier":
        if f["ward"] or sc.busy(s,"a") or c.mana<18 or c.stamina<8:return False
        c.mana-=18;c.stamina-=8;f["ward"]={"until":t+28,"facing":s["facing"]["a"][:],"origin":p[:],"capacity":420};s["ready"]["a"]=t+4
        emit(s,"ward",origin=p[:]);return True
    if k=="decoy":
        if f["decoy"] or sc.busy(s,"a") or c.mana<12 or c.stamina<8:return False
        dx,dy=s["facing"]["a"];choices=[(-dy,dx),(dy,-dx)]
        q=next(([p[0]+x*2,p[1]+y*2] for x,y in choices if grid.legal((p[0]+x,p[1]+y),en.blocked(w,s,"a"),sc.dimensions(s)) and grid.legal((p[0]+x*2,p[1]+y*2),en.blocked(w,s,"a"),sc.dimensions(s))),None)
        if q is None:return False
        c.mana-=12;c.stamina-=8;f["decoy"]={"tile":p[:],"until":t+35};s["positions"]["a"]=q;s["ready"]["a"]=t+4
        emit(s,"decoy",origin=p[:],target=q);return True
    return False
def absorb(w,s,attacker,victim,raw,origin):
    a=s["twenty"].get("apex",{});f=a.get("finisher")
    if not f or victim!="a" or attacker!=e.BOSS:return raw
    row=f["ward"];p=s["positions"].get("a");t=s["tick"]
    if not row or row["until"]<=t or p!=row["origin"]:return raw
    dx,dy=row["facing"]
    if dx*(origin[0]-p[0])+dy*(origin[1]-p[1])<=0:return raw
    amount=min(raw,row["capacity"]);row["capacity"]-=amount;f["charge"]=min(420,f["charge"]+amount)
    emit(s,"deflect",origin=origin[:],target=p[:],absorbed=amount)
    if not row["capacity"]:f["ward"]=None
    return raw-amount
def mob(lab,cid):
    w=lab.w;s=sc.state(w);f=s["twenty"]["apex"]["finisher"];t=s["tick"];p=s["positions"][cid]
    if "a" not in s["positions"] or w.characters["a"].hp<=0:return
    row=f["pounce"]
    if row:
        if t<row["due"]:return
        if t==row["due"] or t%2==0:
            path=row["path"]
            if row["step"]>=len(path):
                f["pounce"]=None;row["done"]=True;f["impact"]=t;emit(s,"pounce_end",origin=p[:]);return
            q=path[row["step"]];row["step"]+=1
            if tuple(q) in sc.terrain(w):f["pounce"]=None;return
            for target,pos in list(s["positions"].items()):
                if target==cid or target in s.get("multi_species",{}) or w.characters[target].hp<=0 or tuple(pos)!=tuple(q):continue
                if target not in row["hit"] and s["dodge"].get(target,0)<=t:
                    sc.human_hit(w,s,cid,target,"normal",1,direct_damage=85);row["hit"].append(target)
            if not any(tuple(v)==tuple(q) for k,v in s["positions"].items() if k!=cid):
                s["positions"][cid]=q[:]
        return
    if f.get("impact") is not None and t-f["impact"]<24:return
    q=s["positions"]["a"];dist=grid.distance(p,q)
    if dist>8:en.go(w,s,cid,q,True);return
    if dist<3:en.attack_target(w,s,cid,"a");return
    face=sc.direction_to(p,q);end=[q[0]+face[0]*3,q[1]+face[1]*3]
    path=[list(v) for v in bt.line(p,end) if grid.legal(v,set(),sc.dimensions(s)) and tuple(v)!=tuple(p)]
    f["pounce"]={"start":t,"due":t+14,"origin":p[:],"target":q[:],"path":path,"step":0,"hit":[]}
    emit(s,"pounce",origin=p[:],target=q[:],cells=path)
def tick(lab):
    w=lab.w;s=sc.state(w);a=s["twenty"]["apex"];f=a["finisher"];t=s["tick"];c=w.characters["a"]
    if f["ward"] and (t>=f["ward"]["until"] or s["positions"].get("a")!=f["ward"]["origin"]):f["ward"]=None
    if f["decoy"] and t>=f["decoy"]["until"]:f["decoy"]=None
    row=f["wave"]
    if not row or t<row["due"] or t%2:return
    if c.hp<=0:f["wave"]=None;return
    row["step"]+=1;dx,dy=row["facing"];x,y=row["origin"];n=row["step"];width=min(3,n//2)
    cells=[(x+dx*n-dy*j,y+dy*n+dx*j) for j in range(-width,width+1)]
    cells=[q for q in cells if grid.legal(q,set(),sc.dimensions(s))]
    blocked=sc.terrain(w);live=[]
    for q in cells:
        lane=(q[0]-x)*(-dy)+(q[1]-y)*dx
        if lane in row["stopped"]:continue
        if q in blocked:
            result=bt.damage(w,s,"a",q,round(c.effective("STR")*1.8))
            emit(s,"terrain",origin=list(q),result=result)
            if q in sc.terrain(w):row["stopped"].append(lane);continue
        live.append(q)
    row["cells"]=[list(q) for q in live]
    for cid,q in list(s["positions"].items()):
        if cid=="a" or cid in row["hit"] or w.characters[cid].hp<=0 or tuple(q) not in live or s["dodge"].get(cid,0)>t:continue
        raw=falloff.radial(round(470*c.effective("STR")/100),row["origin"],q,13)
        if raw:
            before=w.characters[cid].hp;sc.human_hit(w,s,"a",cid,"normal",1,direct_damage=raw);row["hit"].append(cid)
            emit(s,"crescent_hit",origin=q[:],target=cid,damage=before-w.characters[cid].hp)
    if n>=12:f["wave"]=None
def view(s):
    f=s["twenty"]["apex"]["finisher"]
    return {k:v for k,v in f.items()}
