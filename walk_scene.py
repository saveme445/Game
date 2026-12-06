"""Local tile navigation adapter. Not yet authoritative multiplayer spatial physics."""
from game import HOME
from map_world import LINKS, FARM_CAPACITY, FARM_GROW_MINUTES

WIDTH, HEIGHT = 30, 18
FIELD_GATE = (13, 11)
SPAWN = (15, 16)
DIRECTIONS = {"up":(0,-1),"down":(0,1),"left":(-1,0),"right":(1,0)}


def adjacent(a,b):
    return a is not None and b is not None and abs(a[0]-b[0])+abs(a[1]-b[1])<=1


def layout(world, location):
    """Derive deterministic local tiles from the existing scene and object identities."""
    doors={dest:(3+6*i,HEIGHT-1) for i,dest in enumerate(LINKS[location])}
    people={cid:(2+4*(i%7),14-(i//7)) for i,cid in enumerate(world.characters)
            if world.characters[cid].location==location and world.characters[cid].hp>0}
    objs=sorted((o for o in world.objects.values() if o["location"]==location),
                key=lambda o:int(o["id"][1:]))
    fields=[o for o in objs if o["kind"]=="farm_plot"]
    positions={o["id"]:(7+i%6,6+i//6) for i,o in enumerate(fields)}
    others=[o for o in objs if o["kind"]!="farm_plot"]
    left=15 if location==HOME else 1
    spaced=[(x,y) for y in range(1,12,2) for x in range(left,WIDTH-1,2)]
    extra=[(x,y) for y in range(1,13) for x in range(left,WIDTH-1) if (x,y) not in spaced]
    slots=spaced+extra
    for i,o in enumerate(others):
        positions[o["id"]]=slots[i%len(slots)]
    return {"doors":doors,"objects":positions,"people":people,
            "field_gate":FIELD_GATE if location==HOME and world.survival else None}


def spawn_for(world, actor, previous=None):
    scene=layout(world,world.characters[actor].location)
    if previous in scene["doors"]:
        x,y=scene["doors"][previous]
        return x,y-1
    return SPAWN


def step(position,direction,blocked=()):
    if direction not in DIRECTIONS: raise ValueError("Unknown direction")
    dx,dy=DIRECTIONS[direction]
    target=(position[0]+dx,position[1]+dy)
    if not (0<=target[0]<WIDTH and 0<=target[1]<HEIGHT) or target in blocked:
        return position
    return target


def interaction_tile(scene, action):
    verb=action.get("action")
    if verb=="move": return scene["doors"].get(action.get("destination"))
    if verb in ("inspect","gather","pick_up","use"): return scene["objects"].get(action.get("object_id"))
    if verb in ("talk","promise","give","seize_food"): return scene["people"].get(action.get("target"))
    if verb in ("farm","harvest"): return scene["field_gate"]
    return None


def reachable(scene, position, action, world=None):
    verb=action.get("action")
    if verb in ("farm","harvest"):
        if verb=="harvest" and action.get("object_id") is not None:
            return adjacent(position,scene["objects"].get(action["object_id"]))
        if adjacent(position,scene["field_gate"]): return True
        if world is not None:
            return any(adjacent(position,tile) and world.objects[oid]["kind"]=="farm_plot"
                       for oid,tile in scene["objects"].items())
        return False
    if verb in ("move","inspect","gather","pick_up","use","talk","promise","give","seize_food"):
        return adjacent(position,interaction_tile(scene,action))
    return True


def seed_existing_crops(world, count=9):
    """Local playable fixture, not an import of the regional prehistory."""
    if not world.survival or any(o["kind"]=="farm_plot" for o in world.objects.values()):
        return
    if type(count) is not int or not 0<=count<=FARM_CAPACITY:
        raise ValueError("Invalid initial fields")
    for i in range(count):
        oid=world.add("farm_plot",HOME,"furniture",label="農田")
        # Established fields at different growth phases: never start with all fields empty.
        world.objects[oid]["ready_minute"]=world.minute+(i%3)*(FARM_GROW_MINUTES//3)
    world.sync()


def interaction_choices(world,scene,position,actor,selected=None):
    """Single source for E prompt and actual nearby action, in display priority order."""
    if actor not in world.characters or world.characters[actor].hp<=0: return []
    options=[]
    if adjacent(position,scene["field_gate"]):
        options.append({"kind":"field","tile":scene["field_gate"],"label":"農田管理"})
    ids=list(scene["objects"])
    if selected in ids: ids.remove(selected); ids.insert(0,selected)
    for oid in ids:
        tile=scene["objects"][oid]
        if not adjacent(position,tile): continue
        o=world.objects[oid]
        if o["kind"]=="farm_plot":
            verb="inspect"
        else:
            verb={"natural":"gather","dropped":"pick_up"}.get(o["state"],
                         "use" if o["use"]=="rest" else "inspect")
        name={"gather":"採集","pick_up":"撿拾","use":"使用","inspect":"查看","harvest":"收成"}[verb]
        options.append({"kind":"object","tile":tile,"id":oid,"verb":verb,"label":name+" "+o["label"]})
    from map_world import PLACES
    for dest,tile in scene["doors"].items():
        if adjacent(position,tile):
            options.append({"kind":"door","tile":tile,"id":dest,"label":"前往 "+PLACES[dest]})
    for cid,tile in scene["people"].items():
        if cid!=actor and adjacent(position,tile):
            options.append({"kind":"person","tile":tile,"id":cid,"label":"交談 "+world.characters[cid].name})
    # A selected or stood-on crop is the precise target, before the farm gate.
    if selected is not None or position is not None:
        options.sort(key=lambda o: 0 if o["kind"]=="object" and (o["id"]==selected or o["tile"]==position) else 1)
    return options


def still_feasible(world,snapshot,actor,action,human):
    """Permit unrelated player changes while protecting engine-owned targets."""
    import json
    from agent import grounded_choices
    if actor==human or actor not in world.characters or world.characters[actor].hp<=0:
        return False
    previous=next((c for c in json.loads(snapshot)["characters"] if c["id"]==actor),None)
    if previous is None or previous["location"]!=world.characters[actor].location:
        return False
    proposal=dict(action)
    if proposal.get("action") in ("talk","promise","propose"):
        text=proposal.pop("text",None)
        if not isinstance(text,str) or not text.strip() or len(text)>240: return False
    return any(entry["action"]==proposal for entry in grounded_choices(world.observe(actor)))


def walkable_blocks(world,scene,actor):
    return ({p for oid,p in scene["objects"].items() if world.objects[oid]["kind"]!="farm_plot"}
            |set(scene["doors"].values())
            |{p for cid,p in scene["people"].items() if cid!=actor}
            |({scene["field_gate"]} if scene["field_gate"] is not None else set()))


def next_step_toward(start,target,blocked=()):
    """Breadth-first path to a neighboring tile; no stepping through solid objects."""
    from collections import deque
    if target is None or start is None or adjacent(start,target): return start
    blocked=set(blocked)
    q=deque([(start,None)])
    seen={start}
    while q:
        pos,first=q.popleft()
        for direction in DIRECTIONS:
            p=step(pos,direction,blocked)
            if p in seen: continue
            move=first or p
            if adjacent(p,target): return move
            seen.add(p); q.append((p,move))
    return start
