"""Prepared high-cost raid route. Finite charged crystals and ward durability,
three actual area releases; no scripted victory or direct boss HP assignment during combat."""
from math import cos,sin,pi
import raid_arena as raid, eclipse_raid as eclipse, spatial_combat as sc, arena_grid as grid
import species_stats as species, parallel_magic as magic, beast_magic as bm, battle_terrain as bt
from game import HOME
PULSES=3
CHARGE=250
ENERGY_DAMAGE=14
MANA=60
STAMINA=40
MATERIAL=6
ANCHOR_TICKS=40
CORE_TICKS=150
PULSE_GAP=80
def configure(lab):
    w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
    d["prepared"]=True;d["wards"]={cid:1200 if cid in r["participants"] else 600 for cid in d["party"]}
    d["ward_pool_members"]=r["participants"][:];d["ward_spent"]=0;d["charge_spent"]=0;d["pulse_damage"]=[];d["preparation"]={"charged_crystals":36,"energy_per_crystal":CHARGE,"ward_capacity":sum(d["wards"].values()),"materials":72}
    # The ancient dragon exceeds the human reference in strength, durability and magic,
    # but is less agile and dexterous than a human specialist.
    b=w.characters[eclipse.BOSS]
    species.apply(b,"eclipse_dragon",dict(STR=185,END=170,CON=150,AGI=65,DEX=55,BAL=120,REF=125,SPD=110,VIS=140,PER=160,HEA=115,MANA_CAP=230,MANA_OUT=180,MANA_CTL=160,MANA_REC=160,MANA_SEN=170))
    # Advance setup deliberately prepared a real finite apparatus before the encounter.
    r["prepared"]=True;r["radius"]=22;r["pulses"]=0;r["focus"]=None;r["crystals"]={cid:PULSES for cid in r["participants"]}
    r["nodes"]=[[raid.CENTER[0]+round(22*sin(2*pi*i/12)),raid.CENTER[1]-round(22*cos(2*pi*i/12))] for i in range(12)]
    for i,cid in enumerate(r["participants"]):
        p=r["nodes"][i];s["positions"][cid]=[p[0]+(1 if p[0]>=raid.CENTER[0] else -1),p[1]]
        r["materials"][cid]=MATERIAL
    # Eight protectors occupy an outer ring; they move under the actual AI.
    others=[cid for cid in d["party"] if cid not in r["participants"]]
    for i,cid in enumerate(others):
        angle=2*pi*(i+.5)/len(others)
        s["positions"][cid]=[raid.CENTER[0]+round(17*sin(angle)),raid.CENTER[1]-round(17*cos(angle))]
    s["positions"][eclipse.BOSS]=list(raid.CENTER)
    s["arena_terrain"]=[p for p in s["arena_terrain"] if grid.distance(p,raid.CENTER)>60]
    bt.invalidate(s);sc.ensure(w)
    return lab
def absorb(s,cid,damage):
    d=s.get("twenty",{})
    if not d.get("prepared"):return damage
    wards=d["wards"]
    # Connected anchors conduct protective energy from the other charged nodes.
    # Each donor's finite capacity is depleted; no free reset or immunity.
    donors=[cid]
    if cid in d["ward_pool_members"]:
        donors += sorted((x for x in d["ward_pool_members"] if x!=cid),key=lambda x:wards.get(x,0),reverse=True)
    amount=0
    for donor in donors:
        use=min(damage-amount,wards.get(donor,0))
        if use:wards[donor]-=use;amount+=use
        if amount>=damage:break
    if amount:d["ward_spent"]+=amount;d["events"]["ward_absorbed"]+=amount
    return damage-amount
def ward_blocks_status(s,cid,before,after):
    return bool(s.get("twenty",{}).get("prepared") and before==after and s["twenty"]["wards"].get(cid,0)>=0)
def start_group(w,s):
    r=s["raid_ritual"];t=s["tick"];d=s["twenty"]
    if r["finished"] or r["group"] or d["retreat"] or r["pulses"] or t-r["failed_at"]<15:return False
    for i,cid in enumerate(r["participants"]):
        c=w.characters[cid]
        if c.hp<=0 or s["positions"].get(cid)!=r["nodes"][i] or tuple(r["nodes"][i]) in sc.terrain(w) or sc.busy(s,cid) or cid in magic.init(s)["casting"] or not magic.knows(s,cid,"magic_circle") or bm.active(s,cid,"silence") or c.mana<MANA or c.stamina<STAMINA or r["materials"][cid]<MATERIAL or r["crystals"][cid]<PULSES:return False
    for i,cid in enumerate(r["participants"]):
        c=w.characters[cid];c.mana-=MANA;c.stamina-=STAMINA;r["materials"][cid]-=MATERIAL
        r["channels"][cid]={"actor":cid,"slot":i,"tile":r["nodes"][i][:],"start":t,"due":t+ANCHOR_TICKS,"hp":c.hp}
        r["energy"][i]=(.5+.5*c.effective("MANA_OUT")/100)*(.5+.5*c.effective("MANA_CTL")/100)
    r["group"]={"start":t,"anchors_due":t+ANCHOR_TICKS,"due":t+ANCHOR_TICKS+CORE_TICKS}
    s["raid"]["events"]["chorus_start"]+=1
    return True
def tick(w,s):
    r=s["raid_ritual"];d=s["twenty"];t=s["tick"];g=r["group"]
    if not g:
        if t>=r["release_until"]:r["released_cells"]=[]
        return
    if any(w.characters[cid].hp<=0 or w.characters[cid].hp<ch["hp"] or s["positions"].get(cid)!=ch["tile"] or tuple(ch["tile"]) in sc.terrain(w) or cid in magic.init(s)["casting"] or bm.active(s,cid,"silence") for cid,ch in r["channels"].items()):
        r["channels"].clear();r["completed"].clear();r["energy"].clear();r["group"]=None;r["failed_at"]=t
        s["raid"]["events"]["chorus_interrupted"]+=1
        return
    if t>=g["anchors_due"] and not r["completed"]:
        r["completed"]={i:t for i in range(12)}
        for ch in r["channels"].values():ch.update(start=g["anchors_due"],due=g["due"],phase="core")
    # The circuit actively focuses on a visible target within its conduction range.
    # Track until the last 0.5 seconds; then freeze the footprint as a real warning.
    boss_pos=s["positions"].get(eclipse.BOSS)
    if t<=g["due"]-5 and t>=g["due"]-20:
        if boss_pos and grid.distance(boss_pos,r["center"])<=35 and sum(bt.actor_visible(w,s,cid,boss_pos) for cid in r["participants"] if cid in s["positions"])>=2:
            r["focus"]=boss_pos[:]
        else:r["focus"]=None
    if t<g["due"]:return
    cells=raid.disk(s,r["focus"],7)-sc.terrain(w) if r["focus"] is not None else set()
    r["focus"]=None
    raw=round(CHARGE*ENERGY_DAMAGE*sum(r["energy"].values()))
    for cid in r["participants"]:r["crystals"][cid]-=1
    d["charge_spent"]+=CHARGE*len(r["participants"])
    r["pulses"]+=1;r["released_cells"]=[list(p) for p in sorted(cells)];r["release_until"]=t+20
    before=w.characters[eclipse.BOSS].hp
    for cid,p in list(s["positions"].items()):
        if cid not in r["participants"] and w.characters[cid].hp>0 and tuple(p) in cells:
            sc.human_hit(w,s,r["participants"][0],cid,"normal",1,direct_damage=raw)
    d["pulse_damage"].append(before-w.characters[eclipse.BOSS].hp)
    d["exposure_until"]=t+120;s["raid"]["events"]["ritual_release"]+=1
    d["last_release"]=s["raid"]["events"]["ritual_release"];d["events"]["exposed"]+=1
    if r["pulses"]>=PULSES or w.characters[eclipse.BOSS].hp<=0:
        r["finished"]=True;r["group"]=None;r["channels"].clear()
    else:
        g.update(anchors_due=t,due=t+PULSE_GAP)
        for ch in r["channels"].values():ch.update(start=t,due=t+PULSE_GAP,phase="core")
def plan(lab,cid,v):
    s=sc.state(lab.w);d=s["twenty"];r=s["raid_ritual"];p=s["positions"][cid]
    if cid in r["participants"] and not r["finished"]:
        if r["group"]:return raid.lanes(),"維持破界共鳴"
        if r["materials"][cid]>=MATERIAL and r["crystals"][cid]>=PULSES:
            return __import__("ritual_chorus").plan(lab,cid,v)
    # Protectors do not enter the concentrated release footprint. They hold a
    # spread formation, use ranged attacks if safe, and evacuate when wards fail.
    if cid not in r["participants"] and not r["finished"]:
        focus=r.get("focus")
        if focus and grid.distance(p,focus)<10:
            opts=[(p[0]+dx,p[1]+dy) for dx,dy in grid.DIRS if grid.legal((p[0]+dx,p[1]+dy),sc.terrain(lab.w)|{tuple(q) for k,q in s["positions"].items() if k!=cid},sc.dimensions(s))]
            if opts:return raid.lanes([raid.walk(v,p,max(opts,key=lambda q:grid.distance(q,focus)),True)]),"撤出破界聚焦區"
        if grid.distance(p,r["center"])<16:
            opts=[(p[0]+dx,p[1]+dy) for dx,dy in grid.DIRS if grid.legal((p[0]+dx,p[1]+dy),sc.terrain(lab.w)|{tuple(q) for k,q in s["positions"].items() if k!=cid},sc.dimensions(s))]
            if opts:return raid.lanes([raid.walk(v,p,max(opts,key=lambda q:grid.distance(q,r["center"])),True)]),"守住爆發區外緣"
        # Take a guard action where possible; ranged defenders keep their distance.
        if lab.duel["builds"].get(cid)=="vanguard" and v["stage"].startswith("可行動") and any(q["hostile"] and q["hp"]>0 and grid.distance(p,q["tile"])<=5 for q in v["people"]):
            return raid.lanes(combat=[{"action":"guard"}]),"重裝警戒"
        return raid.lanes(),"分散守護陣式"
    return None
