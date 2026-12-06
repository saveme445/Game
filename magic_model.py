"""Experimental magic balance calculations, not the live spell engine."""
import math


def unit(value):
    value = float(value)
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Expected a value in [0, 1]")
    return value


def faith_components(divine_faith, tested_faith):
    """Additive faith potential and multiplicative adversity modifier."""
    f, a = map(unit, (divine_faith, tested_faith))
    faith_bonus = .60 * f
    adversity_multiplier = 1 + (2/3) * a**3
    return faith_bonus, adversity_multiplier


def miracle_probability(luck, divine_faith, tested_faith, item=0):
    """Return overall potential R>50 probability and conditional low-luck mass."""
    l, f, a, d = map(unit, (luck, divine_faith, tested_faith, item))
    t = max(0, min(1, (100*l-10)/70))
    w = t*t*(3-2*t)
    faith_bonus, adversity_multiplier = faith_components(f, a)
    qf = .001 + .349 * faith_bonus * adversity_multiplier
    q = qf + (.6-qf)*d
    return (1-w)*q, q


def miracle_peak(luck, frequency, proficiency, resolve, interest):
    l, u, p, c, i = map(unit, (luck, frequency, proficiency, resolve, interest))
    t = (.7+.3*(1-l))*(.3*u+.3*p+.2*c+.2*i)
    return max(50.01, 50*100**t)


def seal_amplification(price_ratio):
    """Draft curve: 1x payment -> 1x effect; 3x -> 10x. Max ratio 5 in lab."""
    r = float(price_ratio)
    if not math.isfinite(r) or not 1 <= r <= 5:
        raise ValueError("Price ratio must be between 1 and 5")
    return r**(math.log(10)/math.log(3))


def seal_integrity(current_max_hp, price_ratio):
    """Illustrative one-cast persistent max-HP loss; not applied to game state."""
    hp = float(current_max_hp)
    r = float(price_ratio)
    seal_amplification(r)
    if not math.isfinite(hp) or hp <= 0:
        raise ValueError("Maximum HP must be positive")
    return hp*(1-.05*(r-1))


def opposing_multiplier(source, target):
    """Tags of directly interacting effects, never tags of their owners."""
    return 3 if (source, target) in (("divinity", "seal"), ("seal", "divinity")) else 1
