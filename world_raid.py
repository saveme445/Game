"""World-space endurance expedition and interchangeable profession rosters."""
import endurance_raid as en, arena_grid as grid, battle_terrain as bt, spatial_combat as sc
import lab_builds as builds, parallel_magic as magic
from math import hypot
WORLD=grid.HUGE
OFFSET=(1202,968)
FIELD=(1202,968,96,64)
CENTER=(1250,1000)
RANGE=80
ROSTERS={
 "shield":("vanguard","vanguard","vanguard","vanguard","vanguard","vanguard","archer","priest"),
 "mixed":("vanguard","vanguard","lancer","spellblade","scout","sniper","archer","bishop"),
 "ranged":("vanguard","vanguard","archer","sniper","archer","lancer","priest","bishop"),
 "mobile":("vanguard","lancer","skirmisher","scout","spellblade","spellblade","sniper","priest"),
 "hybrid":("vanguard","vanguard","lancer","skirmisher","scout","archer","sniper","bishop")
}
SUPPORT=en.GUARDS+en.SUPPORT
CLERGY={"priest","bishop"}
def shift(p):return [p[0]+OFFSET[0],p[1]+OFFSET[1]]
def configure(lab,roster="mixed"):
    if roster not in ROSTERS:raise ValueError("unknown roster")
    en.configure(lab);w=lab.w;s=sc.state(w);d=s["twenty"];r=s["raid_ritual"]
    d["world_raid"]=True;d["roster"]=roster;d["field"]=list(FIELD);d["center"]=list(CENTER);d["shelters"]=[shift(p) for p in en.SHELTERS]
    d["home"]=shift(d["home"]);d["medic_casts"]={}
    for cid,p in list(s["positions"].items()):s["positions"][cid]=shift(p)
    r["center"]=shift(r["center"]);r["nodes"]=[shift(p) for p in r["nodes"]]
    local=[shift(p) for p in s["arena_terrain"]]
    s["arena_size"]=list(WORLD);s["arena_terrain"]=grid.obstacles(WORLD)+local
    bt.setup(s);bt.invalidate(s)
    # Same twelve ritual specialists; eight support slots are real, distinct builds.
    d["roles"]={cid:"arcanist" for cid in r["participants"]};d["shield"]={}
    for cid,role in zip(SUPPORT,ROSTERS[roster]):
        c=w.characters[cid];d["roles"][cid]=role
        template="arcanist" if role in CLERGY else role
        c.attributes.update({k:50 for k in c.attributes});builds.apply(c,builds.PRESETS[template])
        if role in CLERGY:
            c.attributes.update(CON=70,END=75,AGI=75,SPD=80,MANA_CAP=100,MANA_OUT=95,MANA_REC=95 if role=="bishop" else 80);__import__("combat_stats").enable(c);c.mana=c.attributes["MANA_CAP"];c.stamina=c.max_stamina
        c.name=({"priest":"神官","bishop":"主教"}.get(role) or builds.LABELS[role])+"・"+cid
        lab.duel["builds"][cid]=template
        kit={"priest":"staff","bishop":"staff","vanguard":"short_sword","lancer":"spear","skirmisher":"dagger","scout":"dagger","spellblade":"short_sword","sniper":"bow","archer":"bow"}[role]
        builds.kit(w,s,cid,kit)
        magic.init(s)["known"][cid]=[] if role not in ("spellblade","priest","bishop") else [k for k in magic.SPELLS if k not in ("ward","counter_shell")]
        if role=="vanguard":d["shield"][cid]={"durability":1800,"max":1800,"until":0,"facing":[1,0]}
    s["sniper_actors"]=[cid for cid,role in d["roles"].items() if role=="sniper"];s["scout_actors"]=[cid for cid,role in d["roles"].items() if role=="scout"]
    d["guards"]=list(d["shield"]);d["preparation"]["physical_shields"]=len(d["shield"]);d["preparation"]["shield_durability"]=1800*len(d["shield"])
    # Hybrid uses qualified cross-profession casters rather than twelve pure arcanists.
    if roster=="hybrid":
        for cid,role in zip(r["participants"][-4:],("spellblade","spellblade","priest","bishop")):
            c=w.characters[cid];d["roles"][cid]=role;template="arcanist" if role in CLERGY else role
            builds.apply(c,builds.PRESETS[template]);c.attributes.update(CON=80,END=80,AGI=75,SPD=80,MANA_CAP=100,MANA_OUT=80 if role=="spellblade" else 90,MANA_CTL=90,MANA_REC=95)
            __import__("combat_stats").enable(c);c.mana=c.attributes["MANA_CAP"];c.stamina=c.max_stamina
            c.name=({"priest":"儀式神官","bishop":"儀式主教","spellblade":"儀式魔劍士"}[role])+"・"+cid
            lab.duel["builds"][cid]=template;builds.kit(w,s,cid,"short_sword" if role=="spellblade" else "staff")
            magic.init(s)["known"][cid]=[k for k in magic.SPELLS if k not in ("ward","counter_shell")]
    # The 12 anchors require qualified spellcasters, not a fixed profession.
    w.sync();sc.ensure(w);return lab

def full_zone(w,s,z,p):
    if z["kind"]!="cataclysm":return tuple(p) in set(map(tuple,z["cells"]))
    d=s["twenty"]
    return hypot(p[0]-z["origin"][0],p[1]-z["origin"][1])<=RANGE and not any(grid.distance(p,q)<=4 for q in d["shelters"]) and tuple(p) not in sc.terrain(w)
def global_preview(w,s,origin):
    # Only display tiles in tactical viewport. Actual damage checks full 80-tile disk.
    x,y,width,height=s["twenty"]["field"]
    blocked=sc.terrain(w);shelters=s["twenty"]["shelters"]
    return {(i,j) for i in range(x,x+width) for j in range(y,y+height) if hypot(i-origin[0],j-origin[1])<=RANGE and (i,j) not in blocked and not any(grid.distance((i,j),q)<=4 for q in shelters)}
def damage(z,p):
    import damage_falloff as f
    kind=z["kind"]
    if kind=="cataclysm":return f.radial(z["damage"],z["origin"],p,RANGE)
    if kind=="lance":
        reach=max(1,f.distance(z["origin"],z["center"])+1)
        return f.radial(z["damage"],z["origin"],p,reach)
    return f.radial(z["damage"],z["center"],p,max(1,en.ATTACKS[kind][0]))
