"""One ring has 1..12 primitive occurrences. Shape is a visual convention;
semantic typed dependency links are separate from decorative star edges."""
from math import sin,cos,pi
MAX_NODES=12
STEPS=(0,0,1,1,1,2,2,3,3,4,4,5,5)
def geometry(n):
    if type(n) is not int or not 1<=n<=MAX_NODES:raise ValueError("每層限1至12術式")
    points=[(round(sin(2*pi*i/n),8),round(-cos(2*pi*i/n),8)) for i in range(n)]
    if n==1:points=[(0,0)]
    step=STEPS[n]
    edges=sorted({tuple(sorted((i,(i+step)%n))) for i in range(n)}) if n>1 else []
    return {"points":points,"edges":edges,"step":step}
def layout(nodes):
    from magic_physics import PRIMITIVES
    from magic_composition import NEW
    if not isinstance(nodes,(list,tuple)) or any(not isinstance(x,str) or x not in PRIMITIVES and x not in NEW for x in nodes):raise ValueError("須為基礎術式")
    return dict(geometry(len(nodes)),nodes=list(nodes))
