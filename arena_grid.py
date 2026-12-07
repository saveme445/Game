"""Dimension-aware sparse grid and bounded A* for laboratory expansion."""
from heapq import heappop,heappush
SMALL=(30,18)
LARGE=(500,250)
DIRS=((1,0),(-1,0),(0,1),(0,-1))
def dimensions(s):return LARGE if s and s.get("arena_size")==list(LARGE) and s.get("lab_training") else SMALL
def legal(p,blocked,size=SMALL):return 0<=p[0]<size[0] and 0<=p[1]<size[1] and tuple(p) not in blocked
def distance(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def step(start,target,blocked,size,limit=4096):
    start=tuple(start);target=tuple(target)
    if distance(start,target)<=1:return start
    queue=[(distance(start,target),distance(start,target),0,start,None)]
    seen={start:0};best=(distance(start,target),start);expanded=0
    while queue and expanded<limit:
        _,h,g,p,first=heappop(queue)
        if g!=seen[p]:continue
        expanded+=1
        if h<best[0]:best=(h,first or start)
        if h<=1:return first or start
        for dx,dy in DIRS:
            n=(p[0]+dx,p[1]+dy)
            if not legal(n,blocked,size) or g+1>=seen.get(n,10**9):continue
            seen[n]=g+1;nh=distance(n,target)
            heappush(queue,(g+1+nh,nh,g+1,n,first or n))
    return best[1]
def near(p,blocked,size):
    p=(max(0,min(size[0]-1,p[0])),max(0,min(size[1]-1,p[1])))
    for radius in range(sum(size)):
        cells=[]
        for dx in range(-radius,radius+1):
            dy=radius-abs(dx)
            for sign in (-1,1):
                q=(p[0]+dx,p[1]+sign*dy)
                if legal(q,blocked,size):cells.append(q)
        if cells:return min(cells)
    return p
def obstacles():
    # Sparse deterministic groves and corridors, leave central ritual clearing.
    return [[x,y] for x in range(15,490,17) for y in range(10,240,13) if not (210<=x<=290 and 85<=y<=165)]
