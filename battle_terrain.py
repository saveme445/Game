"""Sparse laboratory terrain, meters above datum. No canonical world mutation."""
import math
import arena_grid
from collections import OrderedDict
# Runtime-only bounded cache, never serialized to a save or sent to clients.
_CACHE=OrderedDict()
CHUNK=16
def invalidate(s):_CACHE.pop(id(s),None)
def cache(s):
    if not s.get('terrain_v2'):return None
    # Include feature geometry and object container identity to support replaced fixtures.
    stamp=(s.get('terrain_rev',0),id(s.get('terrain_features')),id(s.get('terrain_objects')),len(s.get('terrain_objects',{})))
    k=id(s);c=_CACHE.get(k)
    if c is None or c['stamp']!=stamp:
        c={'state':s,'stamp':stamp,'chunks':OrderedDict(),'visibility':OrderedDict(),'views':OrderedDict()};_CACHE[k]=c
    _CACHE.move_to_end(k)
    while len(_CACHE)>4:_CACHE.popitem(last=False)
    return c
def bounded(d,k,value,limit):
    d[k]=value;d.move_to_end(k)
    while len(d)>limit:d.popitem(last=False)
    return value

def key(p):return f"{p[0]},{p[1]}"
def setup(s):
    invalidate(s)
    s["terrain_v2"]=True
    s["terrain_features"]=[{"kind":"hill","center":[195,125],"radius":30,"height":24},{"kind":"hill","center":[305,125],"radius":25,"height":18},{"kind":"mud","center":[250,105],"radius":14,"height":0},{"kind":"shallow_water","center":[250,145],"radius":12,"height":0}]
    if arena_grid.dimensions(s)==arena_grid.HUGE:
        cx,cy=1250,1000
        for f in s["terrain_features"]:f["center"]=[f["center"][0]-250+cx,f["center"][1]-125+cy]
        s["terrain_features"] += [{"kind":"hill","center":[700,650],"radius":120,"height":70},{"kind":"hill","center":[1800,1400],"radius":160,"height":90},{"kind":"mud","center":[900,1100],"radius":60,"height":0},{"kind":"shallow_water","center":[1500,650],"radius":70,"height":0}]
    s["terrain_objects"]={key(p):{"tile":p,"kind":"tree" if i%3 else "rock","hp":60 if i%3 else 120,"height":6 if i%3 else 4} for i,p in enumerate(s["arena_terrain"])}
    s["terrain_delta"]={};s["terrain_rev"]=0;s["terrain_debris"]={};s["terrain_damage"]={}

def _surface(s,p):
    z=0;kind="grass"
    for f in s.get("terrain_features",[]):
        d=math.hypot(p[0]-f["center"][0],p[1]-f["center"][1])
        if d>=f["radius"]:continue
        if f["kind"]=="hill":z=max(z,round(f["height"]*(1-d/f["radius"])/2)*2);kind="hill"
        else:kind=f["kind"]
    return max(0,z+s.get("terrain_delta",{}).get(key(p),0)),s.get("terrain_debris",{}).get(key(p),kind)

def surface(s,p):
    c=cache(s)
    if c is None:return _surface(s,p)
    p=tuple(p);k=(p[0]//CHUNK,p[1]//CHUNK);chunks=c["chunks"]
    if k not in chunks:bounded(chunks,k,{},256)
    else:chunks.move_to_end(k)
    block=chunks[k]
    if p not in block:block[p]=_surface(s,p)
    return block[p]

def elevation(s,p):return surface(s,p)[0]
def top(s,p):return elevation(s,p)+s.get("terrain_objects",{}).get(key(p),{}).get("height",0)
def line(a,b):
    x,y=a;xx,yy=b;dx=abs(xx-x);dy=-abs(yy-y);sx=1 if x<xx else -1;sy=1 if y<yy else -1;err=dx+dy
    while (x,y)!=(xx,yy):
        e=2*err
        if e>=dy:err+=dy;x+=sx
        if e<=dx:err+=dx;y+=sy
        yield (x,y)

def _visible(s,a,b,vis=50):
    dist=math.hypot(b[0]-a[0],b[1]-a[1])
    if dist>20+1.6*vis:return False
    if dist<=1:return True
    za=elevation(s,a)+1.7;zb=elevation(s,b)+1.7
    for p in line(a,b):
        if p==tuple(b):break
        u=math.hypot(p[0]-a[0],p[1]-a[1])/dist
        if top(s,p)>=za+(zb-za)*u:return False
    return True

def visible(s,a,b,vis=50):
    c=cache(s)
    if c is None:return _visible(s,a,b,vis)
    k=(tuple(a),tuple(b),vis);d=c["visibility"]
    if k in d:d.move_to_end(k);return d[k]
    return bounded(d,k,_visible(s,a,b,vis),16384)

def sight_range(w,s,cid):
    vis=w.characters[cid].effective("VIS")
    return (20+1.6*vis)*(2.5 if cid in s.get("sniper_actors",[]) else 1)
def actor_visible(w,s,cid,q):
    p=s["positions"][cid];dx=q[0]-p[0];dy=q[1]-p[1];d=math.hypot(dx,dy)
    if cid in s.get("sniper_actors",[]) and d>0:
        fx,fy=s["facing"].get(cid,[1,0])
        if dx*fx+dy*fy<d*math.cos(math.radians(75)):return False
    return visible(s,p,q,(sight_range(w,s,cid)-20)/1.6)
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
    import shadow_ultimate as su
    v["vision_range"]=sight_range(w,s,cid);v["vision_angle"]=150 if cid in s.get("sniper_actors",[]) else 360
    v["vision_facing"]=list(s["facing"].get(cid,[1,0]))
    r=s.get("laser_pursuit",{}).get(cid,{})
    v["pursuit"]=dict(r) if r.get("until",0)>s["tick"] else {}
    for row in v["people"]:
        if row["id"]==cid or su.marked(s,cid,row["id"]) or actor_visible(w,s,cid,row["tile"]):
            rows.append(row)
            if row["id"]!=cid:memory[row["id"]]=list(row["tile"])
        else:hidden.add(row["id"])
    v["people"]=rows
    if v.get("beast") is not None and v["beast_hp"]>0:
        if actor_visible(w,s,cid,v["beast"]):memory["beast"]=list(v["beast"])
        else:v["beast"]=None;v["beast_hp"]=0;v["swing"]=None;hidden.add("beast")
    v["attack_preview"]=[r for r in v["attack_preview"] if r["actor"] not in hidden]
    v["visual_events"]=[r for r in v["visual_events"] if r["actor"] not in hidden]
    v["projectiles"]=[r for r in v.get("projectiles",[]) if actor_visible(w,s,cid,r["tile"])]
    v["last_seen"]={**v.get("last_seen",{}),**{k:list(q) for k,q in memory.items() if k in hidden}}
    v["visual_events"]=[r for r in v["visual_events"] if r.get("origin") is not None and (r.get("actor")==cid or su.marked(s,cid,r.get("actor")) or actor_visible(w,s,cid,r["origin"]))]
    # Do not pass exact offscreen enemy trap/field positions to the controller.
    for field in ("traps","support_zones","fusion_fields","typed_magic_fields","physical_fields"):
        v[field]=[r for r in v.get(field,[]) if r.get("actor")==cid or (r.get("tile") is not None and actor_visible(w,s,cid,r["tile"]))]
    return v

def arc_height(profile,step):
    u=max(0,min(1,step/max(1,profile["length"])))
    return profile["start_z"]+(profile["end_z"]-profile["start_z"])*u+4*profile["arc"]*u*(1-u)

def view(s,p):
    # Compact viewport metadata; no 125k-cell serialization.
    width,height=arena_grid.dimensions(s)
    x=max(0,min(width-30,p[0]-15));y=max(0,min(height-18,p[1]-9))
    c=cache(s);k=(x,y)
    cells=c["views"].get(k) if c else None
    if cells is None:
        cells=[[xx,yy,*surface(s,(xx,yy))] for yy in range(y,y+18) for xx in range(x,x+30)]
        if c:bounded(c["views"],k,cells,32)
    return {"height":elevation(s,p),"origin":[x,y],"cells":cells,"objects":[o for o in s.get("terrain_objects",{}).values() if x<=o["tile"][0]<x+30 and y<=o["tile"][1]<y+18],"revision":s.get("terrain_rev",0)}
