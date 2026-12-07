"""Persistent local object coordinates, allocated once per placement."""
WIDTH,HEIGHT=30,18
def assign_slots(objects,home,bounds=None):
    bounds=bounds or {}
    used={}
    for o in objects.values():
        loc=o["location"]
        if loc is None:
            o.pop("tile",None)
            continue
        p=o.get("tile")
        width,height=bounds.get(loc,(WIDTH,HEIGHT))
        if p is not None:
            if not isinstance(p,(list,tuple)) or len(p)!=2 or any(type(v) is not int for v in p) or not (0<=p[0]<width and 0<=p[1]<height):
                raise ValueError("Invalid object tile")
            used.setdefault(loc,set()).add(tuple(p))
    for o in objects.values():
        loc=o["location"]
        if loc is None or "tile" in o: continue
        occupied=used.setdefault(loc,set())
        if o["kind"]=="farm_plot":
            slots=[(7+i%6,6+i//6) for i in range(36)]
        else:
            left=15 if loc==home else 1
            slots=[(x,y) for y in range(1,12,2) for x in range(left,WIDTH-1,2)]
            slots += [(x,y) for y in range(1,13) for x in range(left,WIDTH-1) if (x,y) not in slots]
        p=next((p for p in slots if p not in occupied),slots[-1])
        o["tile"]=list(p)
        occupied.add(p)
