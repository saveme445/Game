"""Experimental skill/attribute bridge; pure calculations, not live action execution."""
import math
from magic_model import miracle_probability

def unit(x):
    x=float(x)
    if not math.isfinite(x) or not 0<=x<=1: raise ValueError("Expected [0,1]")
    return x

def aptitude(character, weights):
    if not weights or any(not math.isfinite(w) or w<0 for w in weights.values()) or sum(weights.values())<=0:
        raise ValueError("Invalid aptitude weights")
    return sum(character.effective(k)*w for k,w in weights.items())/(100*sum(weights.values()))

def practice_gain(character, skill, minutes, quality=1, effort=1, *, outcome_draw=None):
    """Bounded prospective gain; caller must validate real practice and commit result."""
    if not math.isfinite(minutes) or minutes<0: raise ValueError("Invalid duration")
    q,e=unit(quality),unit(effort)
    p=character.skills.get(skill,0)/100
    a=aptitude(character,{"LRN":.4,"FOC":.3,"MEM":.2,"ADP":.1})
    factor=practice_luck_factor(character.luck,outcome_draw)
    return 100*(1-p)*(1-math.exp(-.002*(minutes/60)*a*q*e*factor))

def performance(character, skill, weights, effort=1, state=1):
    """Illustrative normalized work quality; skill and interest are distinct."""
    a=aptitude(character,weights)
    p=character.skills.get(skill,0)/100
    return (.4*a+.6*p)*unit(effort)*unit(state)

def spell_readiness(character, proficiency, concepts, required, mana_cost, min_output=0):
    """Separate hard feasibility from potential intensity/precision. No actual casting."""
    if not math.isfinite(mana_cost) or mana_cost<0 or not math.isfinite(min_output) or min_output<0:
        raise ValueError("Invalid costs")
    p=unit(proficiency)
    known={k:unit(v) for k,v in concepts.items()}
    gates={k:unit(v) for k,v in required.items()}
    coverage=min(known.values(),default=0)
    feasible=(character.hp>0 and character.mana>=mana_cost
              and character.effective("MANA_OUT")>=min_output
              and all(known.get(k,0)>=v for k,v in gates.items()))
    control=character.effective("MANA_CTL")/100
    output=character.effective("MANA_OUT")/100
    return {"feasible":feasible,"coverage":coverage,
            "intensity_factor":coverage*(.4*output+.6*p) if feasible else 0,
            "precision_factor":coverage*(.6*control+.4*p) if feasible else 0}


# Prospective progression gates. Engine integration and verified achievement ledger are pending.
# The caller must supply actual audited practice/achievement counts; no model self-certification.
def progression_tier(proficiency, hours, achievements=0, expert_trial=False):
    p=unit(proficiency/100)*100
    if not math.isfinite(hours) or hours<0 or type(achievements) is not int or achievements<0:
        raise ValueError("Invalid progression evidence")
    if p>=98 and hours>=3000 and achievements>=3 and expert_trial is True:
        return "advanced"
    if p>=90 and hours>=1500:
        return "ordinary"
    return "learning"


def ordinary_weight(luck):
    l=unit(luck/100)
    t=max(0,min(1,(100*l-10)/70))
    return t*t*(3-2*t)


def practice_luck_factor(luck, draw=None):
    """Ordinary learning only. Low luck usually fails; high luck learns rapidly.
    None returns the mean factor, for deterministic estimates, not a live event.
    A supplied uniform draw samples a mixture; miracles are evaluated separately."""
    w=ordinary_weight(luck)
    if draw is None: return (1-w)*.12+w*3.0
    u=unit(draw)
    if u<w:
        return 2+2*u/w
    v=(u-w)/(1-w) if w<1 else 1
    return 0 if v<.6 else .6*(v-.6)/.4


def rare_realm_probability(luck, faith=0, tested_faith=0, conversion=0):
    """Same low-luck branch and faith bonus as magic, no high-luck miracle by default.
    conversion is an explicitly unlocked special skill, not a default ability."""
    l=unit(luck/100)
    c=unit(conversion)
    natural,conditional=miracle_probability(l,faith,tested_faith)
    return natural+ordinary_weight(luck)*c*conditional


def realm_breakthrough(tier, luck, *, verified_opportunity=False, verified_trial=False,
                       faith=0, tested_faith=0, conversion=0, draw=None):
    """Evaluate one unique qualified opportunity; not a lottery per action."""
    if tier not in ("learning","ordinary","advanced","realm"):
        raise ValueError("Invalid tier")
    q=rare_realm_probability(luck,faith,tested_faith,conversion)
    if tier=="realm": return tier
    if tier=="advanced" and verified_trial is True: return "realm"
    if verified_opportunity is True and draw is not None and unit(draw)<q: return "realm"
    return tier
