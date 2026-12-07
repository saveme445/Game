"""Sparse laboratory terrain, meters above datum. No canonical world mutation."""
import math
import arena_grid
from functools import lru_cache

def key(p):return f"{p[0]},{p[1]}"
def setup(s):
    s["terrain_v2"]=True
    s["terrain_features"]=[{"kind":"hill","center":[195,125],"radius":30,"height":24},{"kind":"hill","center":[305,125],"radius":25,"height":18},{"kind":"mud","center":[250,105],"radius":14,"height":0},{"kind":"shallow_water","center":[250,145],"radius":12,"height":0}]
    s["terrain_objects"]={key(p):{"tile":p,"kind":"tree" if i%3 else "rock","hp":60 if i%3 else 120,"height":6 if i%3 else 4} for i,p in enumerate(s["arena_terrain"])}
    s["terrain_delta"]={};s["terrain_rev"]=0;s["terrain_debris"]={};s["terrain_damage"]={}

def surface(s,p):
    z=0;kind="grass"
    for f in s.get("terrain_features",[]):
        d=math.hypot(p[0]-f["center"][0],p[1]-f["center"][1])
        if d>=f["radius"]:continue
        if f["kind"]=="hill":z=max(z,round(f["height"]*(1-d/f["radius"])/2)*2);kind="hill"
        else:kind=f["kind"]
    return max(0,z+s.get("terrain_delta",{}).get(key(p),0)),s.get("terrain_debris",{}).get(key(p),kind)

def elevation(s,p):return surface(s,p)[0]
def top(s,p):return elevation(s,p)+s.get("terrain_objects",{}).get(key(p),{}).get("height",0)
def line(a,b):
    x,y=a;xx,yy=b;dx=abs(xx-x);dy=-abs(yy-y);sx=1 if x<xx else -1;sy=1 if y<yy else -1;err=dx+dy
    while (x,y)!=(xx,yy):
        e=2*err
        if e>=dy:err+=dy;x+=sx
        if e<=dx:err+=dx;y+=sy
        yield (x,y)

def visible(s,a,b,vis=50):
    dist=math.hypot(b[0]-a[0],b[1]-a[1])
    if dist>20+1.6*vis:return False
    if dist<=1:return True
    za=elevation(s,a)+1.7;zb=elevation(s,b)+1.7
    for p in line(a,b):
        if p==tuple(b):break
        u=math.hypot(p[0]-a[0],p[1]-a[1])/dist
        if top(s,p)>=za+(zb-za)*u:return False
    return True

def move_extra(s,a,b):
    za,_=surface(s,a);zb,kind=surface(s,b)
    if abs(zb-za)>4:return None
    return (1 if zb>za else 0)+({"mud":2,"shallow_water":1,"fallen_tree":1,"rubble":2}.get(kind,0))

def range_at_height(base,delta):
    # Abstract game arc with flat range normalized to base; clamp extreme terrain.
    return max(1,min(round(base*1.8),round(base*.5*(1+math.sqrt(max(0,1+4*delta/(2*base)))))))

def contact(s,origin,cells):
    hits=set();blocked=set()
    for q in cells:
        for p in line(origin,q):
            if key(p) in s.get("terrain_objects",{}) or elevation(s,p)>elevation(s,origin)+3:
                blocked.add(p);break
        else:hits.add(q)
    return hits,blocked

def damage(w,s,cid,p,amount):
    obj=s.get("terrain_objects",{}).get(key(p))
    if obj:
        obj["hp"]-=amount
        if obj["hp"]<=0:
            s.setdefault("terrain_debris",{})[key(p)]="fallen_tree" if obj.get("kind")=="tree" else "rubble"
            del s["terrain_objects"][key(p)]
            s["arena_terrain"]=[q for q in s["arena_terrain"] if tuple(q)!=tuple(p)]
            s["terrain_rev"]+=1
            return "障礙破壞"
        obj["stage"]="damaged" if obj["hp"]<30 else "intact"
        return "武器撞擊"
    if elevation(s,p)>0:
        damage=s.setdefault("terrain_damage",{});damage[key(p)]=damage.get(key(p),0)+amount
        if damage[key(p)]>=100:
            z=elevation(s,p);cut=min(z,2*(damage[key(p)]//100));damage[key(p)]%=100
            s.setdefault("terrain_delta",{})[key(p)]=s.get("terrain_delta",{}).get(key(p),0)-cut;s["terrain_rev"]=s.get("terrain_rev",0)+1
            return "地表削切"
    return "地形阻擋"

def perceive(w,s,cid,v):
    if not s.get("terrain_v2") or cid not in s["positions"]:return v
    p=s["positions"][cid];vis=w.characters[cid].effective("VIS")
    memory=s.setdefault("last_seen",{}).setdefault(cid,{})
    rows=[];hidden=set()
    for row in v["people"]:
        if row["id"]==cid or visible(s,p,row["tile"],vis):
            rows.append(row)
            if row["id"]!=cid:memory[row["id"]]=list(row["tile"])
        else:hidden.add(row["id"])
    v["people"]=rows
    if v.get("beast") is not None and v["beast_hp"]>0:
        if visible(s,p,v["beast"],vis):memory["beast"]=list(v["beast"])
        else:v["beast"]=None;v["beast_hp"]=0;v["swing"]=None;hidden.add("beast")
    v["attack_preview"]=[r for r in v["attack_preview"] if r["actor"] not in hidden]
    v["visual_events"]=[r for r in v["visual_events"] if r["actor"] not in hidden]
    v["projectiles"]=[r for r in v.get("projectiles",[]) if visible(s,p,r["tile"],vis)]
    v["last_seen"]={**v.get("last_seen",{}),**{k:list(q) for k,q in memory.items() if k in hidden}}
    return v

def arc_height(profile,step):
    u=max(0,min(1,step/max(1,profile["length"])))
    return profile["start_z"]+(profile["end_z"]-profile["start_z"])*u+4*profile["arc"]*u*(1-u)

def view(s,p):
    # Compact viewport metadata; no 125k-cell serialization.
    width,height=arena_grid.dimensions(s)
    x=max(0,min(width-30,p[0]-15));y=max(0,min(height-18,p[1]-9))
    return {"height":elevation(s,p),"origin":[x,y],"cells":[[xx,yy,*surface(s,(xx,yy))] for yy in range(y,y+18) for xx in range(x,x+30)],"objects":list(s.get("terrain_objects",{}).values()),"revision":s.get("terrain_rev",0)}
