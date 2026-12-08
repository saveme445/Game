"""Common spatial falloff. Geometry still determines whether a hit occurs.
Radius/trajectory distances use Euclidean tiles; 100% at zero, 5% at range.
Beyond range: no hit. Other curves can be configured by skill."""
from math import hypot,isfinite
def factor(distance,reach,edge=.05,exponent=2):
    if not all(isfinite(x) for x in (distance,reach,edge,exponent)) or distance<0 or reach<=0 or not 0<=edge<=1 or exponent<=0:raise ValueError("invalid falloff")
    if distance>reach:return 0.0
    return 1-(1-edge)*(distance/reach)**exponent
def distance(a,b):return hypot(a[0]-b[0],a[1]-b[1])
def damage(raw,d,reach,edge=.05,exponent=2):
    f=factor(d,reach,edge,exponent)
    return max(1,round(raw*f)) if raw>0 and f>0 else 0
def radial(raw,origin,target,reach,edge=.05,exponent=2):
    return damage(raw,distance(origin,target),reach,edge,exponent)
