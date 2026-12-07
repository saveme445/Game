"""Seeded fictional weather weights conditioned on private local luck, not a forecast."""
import math


def luck_signal(lucks):
    values=list(lucks)
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=100 for v in values):
        raise ValueError("Luck must be in [0,100]")
    n=len(values)
    return sum((v-50)/50 for v in values)/n if n else 0.0


def weather_probabilities(events,lucks=(),strength=3.0,*,residue=0):
    """events: (name, yield multiplier, base weight). Return normalized weights."""
    if not math.isfinite(strength) or not 0<=strength<=4:
        raise ValueError("Invalid luck strength")
    if not math.isfinite(residue) or not 0<=residue<=1: raise ValueError('Invalid residue')
    signal=max(-1,luck_signal(lucks)-residue)
    weights=[]
    for name,multiplier,weight in events:
        if not math.isfinite(weight) or weight<0: raise ValueError("Invalid weather weight")
        direction=1 if multiplier>1 else -1 if multiplier<1 else 0
        weights.append(weight*math.exp(strength*signal*direction))
    total=sum(weights)
    if total<=0: raise ValueError("Empty weather distribution")
    return [v/total for v in weights]


MIN_RESIDENCE=180
MAX_RESIDENCE=100*365*24*60

def residue_duration(negative_emotion):
    n=float(negative_emotion)
    if not math.isfinite(n) or not 0<=n<=1: raise ValueError("Expected emotion in [0,1]")
    return round(MIN_RESIDENCE*(MAX_RESIDENCE/MIN_RESIDENCE)**n)

def leave_trace(luck,negative_emotion,minute):
    if type(minute) is not int or minute<0: raise ValueError("Invalid departure time")
    signal=luck_signal([luck])
    if signal>=0: return None
    return {"start":minute,"duration":residue_duration(negative_emotion),"strength":-signal}

def trace_strength(trace,minute):
    if trace is None: return 0.
    age=minute-trace["start"]
    if age<0 or age>=trace["duration"]: return 0.
    return trace["strength"]*(1-age/trace["duration"])**2

def regional_residue(traces,minute,present=()):
    """traces maps source ID to latest departure trace. No double count of residents.
    Strongest lingering trace controls the residual term; no unbounded accumulation."""
    return max((trace_strength(t,minute) for cid,t in traces.items() if cid not in present),default=0.)
