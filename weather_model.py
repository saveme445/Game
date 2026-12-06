"""Seeded fictional weather weights conditioned on private local luck, not a forecast."""
import math


def luck_signal(lucks, neutral_prior=2):
    values=list(lucks)
    if type(neutral_prior) is not int or neutral_prior<0:
        raise ValueError("Invalid prior")
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=100 for v in values):
        raise ValueError("Luck must be in [0,100]")
    n=len(values)+neutral_prior
    return sum((v-50)/50 for v in values)/n if n else 0.0


def weather_probabilities(events,lucks=(),strength=.8):
    """events: (name, yield multiplier, base weight). Return normalized weights."""
    if not math.isfinite(strength) or not 0<=strength<=2:
        raise ValueError("Invalid luck strength")
    signal=luck_signal(lucks)
    weights=[]
    for name,multiplier,weight in events:
        if not math.isfinite(weight) or weight<0: raise ValueError("Invalid weather weight")
        direction=1 if multiplier>1 else -1 if multiplier<1 else 0
        weights.append(weight*math.exp(strength*signal*direction))
    total=sum(weights)
    if total<=0: raise ValueError("Empty weather distribution")
    return [v/total for v in weights]
