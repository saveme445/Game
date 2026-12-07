"""Bounded fictional field model. Energy units are game units, not SI.
Seven independently callable operations; a recipe is a validated ordered
composition over the same data. No real fluid or combustion solver.
"""
import math
PRIMITIVES={
 "fire_source":{"name":"火源產生","mana":2,"ticks":4,"focus":18,"hands":False,"detail":"在前方建立短暫熱能場。支付魔力轉成熱能。"},
 "gas_flow":{"name":"氣體流動","mana":1,"ticks":4,"focus":16,"hands":False,"detail":"在前方建立有方向的氣流場。可在沒有火源時使用。"},
 "energy_transfer":{"name":"能量傳導","mana":1,"ticks":4,"focus":18,"hands":False,"detail":"把前方熱場傳導到再前一格；有損耗，不複製能量。"},
 "magic_circle":{"name":"魔法陣構成","mana":1,"ticks":5,"focus":20,"hands":True,"detail":"建立可連接術式的基礎陣列。單獨不產生火焰。"},
 "amplify":{"name":"增幅魔法","mana":2,"ticks":5,"focus":22,"hands":False,"detail":"向前方既有熱場注入額外魔力能量，不憑空倍增。"},
 "compress":{"name":"濃縮魔法","mana":1,"ticks":4,"focus":22,"hands":False,"detail":"縮小既有熱場的有效體積，提高能量密度。"},
 "reshape":{"name":"形變魔法","mana":1,"ticks":5,"focus":22,"hands":False,"detail":"將既有熱場塑成能量束；不增加熱能總量。"}}
FIRE_ARROW=("fire_source","gas_flow","energy_transfer","magic_circle","amplify","compress","reshape")
MAX_HEAT=32.0
def blank():return {"heat":0.0,"volume":1.0,"flow":[0,0],"shape":"diffuse","circle":False}
def validate_field(p):
    if not isinstance(p,dict) or set(p)!=set(blank()):raise ValueError("invalid field")
    for k,lo,hi in (("heat",0,MAX_HEAT),("volume",.125,1)):
        v=p[k]
        if type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError("invalid "+k)
    if not isinstance(p["flow"],list) or tuple(p["flow"]) not in ((0,0),(1,0),(-1,0),(0,1),(0,-1)) or any(type(v) is not int for v in p["flow"]):raise ValueError("invalid flow")
    if p["shape"] not in ("diffuse","arrow") or type(p["circle"]) is not bool:raise ValueError("invalid geometry")
def operation(op,p,direction=(1,0)):
    validate_field(p)
    if op not in PRIMITIVES or tuple(direction) not in ((1,0),(-1,0),(0,1),(0,-1)):raise ValueError("invalid operation")
    q=dict(p,flow=list(p["flow"]))
    # Explicit thermal accounting. Mana for control work is dissipated,
    # not counted as retained thermal energy.
    if op=="fire_source":q["heat"]=min(MAX_HEAT,p["heat"]+4)
    elif op=="gas_flow":q["flow"]=list(direction)
    elif op=="magic_circle":q["circle"]=True
    elif p["heat"]<=0:raise ValueError("requires a thermal target")
    elif op=="energy_transfer":q["heat"]=p["heat"]*.75
    elif op=="amplify":q["heat"]=min(MAX_HEAT,p["heat"]+4)
    elif op=="compress":q["volume"]=max(.125,p["volume"]*.5)
    elif op=="reshape":q["shape"]="arrow"
    validate_field(q);return q
def recipe_cost(recipe):return sum(PRIMITIVES[op]["mana"] for op in recipe)
def compile_fire_arrow(known,direction=(1,0),recipe=FIRE_ARROW):
    # First certified topology only. Future editor validates arbitrary port graphs.
    if tuple(recipe)!=FIRE_ARROW or not set(recipe)<=set(known):raise ValueError("incomplete or invalid topology")
    p=blank();trace=[]
    for op in recipe:
        p=operation(op,p,direction)
        trace.append({"spell":op,"heat":p["heat"],"volume":p["volume"],"density":p["heat"]/p["volume"]})
    if not p["circle"] or p["shape"]!="arrow" or p["flow"]==[0,0]:raise ValueError("unresolved structure")
    return {"field":p,"mana":recipe_cost(recipe),"trace":trace}
def arrow_damage(result):
    p=result["field"]
    # Density changes coupling, not total energy; finite bounded response.
    return max(1,round(p["heat"]*(1+.25*(1/p["volume"]-1))))
def fields(s):return s.setdefault("physical_fields",{})
def location_key(s):return s.get("scene_location","laboratory")
def tile_key(s,p):return location_key(s)+":"+str(p[0])+","+str(p[1])
def tick_fields(s):
    for key,row in list(fields(s).items()):
        if row["until"]<=s["tick"]:del fields(s)[key]
def view(s):
    prefix=location_key(s)+":"
    return [dict(row["field"],tile=row["tile"],until=row["until"]) for key,row in fields(s).items() if key.startswith(prefix) and row["until"]>s["tick"]]
def cast_primitive(w,s,cid,op):
    import spatial_combat as sc
    if cid not in s["positions"] or op not in PRIMITIVES:return False
    x,y=s["positions"][cid];dx,dy=s["facing"].get(cid,[1,0]);p=(x+dx,y+dy)
    if not sc.legal(p,sc.terrain(w),sc.dimensions(s)):return False
    tick_fields(s)
    data=fields(s);key=tile_key(s,p);row=data.get(key)
    old=row["field"] if row else blank()
    try:new=operation(op,old,(dx,dy))
    except ValueError:return False
    if op=="energy_transfer":
        target=(p[0]+dx,p[1]+dy)
        if not sc.legal(target,sc.terrain(w),sc.dimensions(s)):return False
        dest_key=tile_key(s,target)
        dest=dict(data.get(dest_key,{"field":blank()})["field"])
        if dest["heat"]+new["heat"]>MAX_HEAT:return False
        dest["heat"]+=new["heat"]
        new=dict(old,heat=0.0)
        data[dest_key]={"tile":list(target),"field":dest,"until":s["tick"]+100}
    data[key]={"tile":list(p),"field":new,"until":s["tick"]+100}
    return True
def place_composite_field(w,s,cid,field):
    import spatial_combat as sc
    x,y=s["positions"][cid];dx,dy=s["facing"].get(cid,[1,0]);pos=(x+dx,y+dy)
    if not sc.legal(pos,sc.terrain(w),sc.dimensions(s)):return False
    q=dict(field,flow=[dx,dy] if field["flow"]!=[0,0] else [0,0])
    validate_field(q);tick_fields(s)
    # Refuse to overwrite another existing thermal field; no energy duplication.
    key=tile_key(s,pos)
    if key in fields(s) and fields(s)[key]["field"]["heat"]>0:return False
    fields(s)[key]={"tile":list(pos),"field":q,"until":s["tick"]+100}
    return True
def validate(s):
    data=s.get("physical_fields",{})
    if not isinstance(data,dict) or len(data)>4096:raise ValueError("invalid field collection")
    for key,row in data.items():
        if not isinstance(key,str) or not isinstance(row,dict) or set(row)!={"tile","field","until"}:raise ValueError("invalid field row")
        p=row["tile"]
        if not isinstance(p,list) or len(p)!=2 or any(type(v) is not int for v in p) or not __import__("arena_grid").legal(p,set(),__import__("arena_grid").dimensions(s)) or type(row["until"]) is not int or row["until"]<0:raise ValueError("invalid field position")
        if not key.endswith(":"+str(p[0])+","+str(p[1])):raise ValueError("invalid field key")
        validate_field(row["field"])
