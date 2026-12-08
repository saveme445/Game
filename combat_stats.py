"""Provisional RPG attribute model; lab opt-in preserves chapter saves."""
def clamp(x,a,b):return max(a,min(b,x))
def health(c):
    capacity=(.75*c.attributes["CON"]+.25*c.attributes["END"])/100
    return round(25+300*capacity**2)
def enable(c):
    c.combat_hp_cap=health(c);c.hp=c.max_hp
def attack(c):
    return 2+14*(c.effective("STR")/100)**1.5+4*c.effective("DEX")/100+.075*c.skills.get("blade",0)
def defense(c):return 110*(c.effective("CON")/100)**1.5+40*(c.effective("END")/100)**1.5
def mitigate(c):return 100/(100+defense(c))
def guard(c):
    return clamp(.9-.003*c.effective("STR")-.0025*c.effective("BAL")-.0015*c.effective("REF"),.2,.9)
def conceal(c):
    return .45*c.effective("AGI")+.30*c.effective("DEX")+.25*c.effective("MANA_CTL")+.2*c.skills.get("stealth",0)
def perception(c):
    return .45*c.effective("VIS")+.25*c.effective("PER")+.15*c.effective("HEA")+.15*c.effective("MANA_SEN")+.25*c.skills.get("tracking",0)
def detection_radius(subject,observer):
    return clamp(round(10+(perception(observer)-conceal(subject))*.65),3,70)
def movement_ticks(c,sprint=False):
    mobility=(.65*c.effective("SPD")+.35*c.effective("AGI"))/100
    return max(1,round((5 if sprint else 6)-(4 if sprint else 5)*mobility))
def shadow_steps(c):return 1+int(c.effective("AGI")>=45)+int(c.effective("AGI")>=60 and c.effective("SPD")>=75)
def summary(c):return {"max_hp":c.max_hp,"attack":round(attack(c),2),"defense":round(defense(c),2),"guard_multiplier":round(guard(c),3),"conceal":round(conceal(c),1),"perception":round(perception(c),1)}

def perfect_window(c):return clamp(round(1+(c.effective("REF")+c.effective("BAL")-100)/50),1,3)
def ranged_attack(c):return 2+5*c.effective("STR")/100+15*(c.effective("DEX")/100)**1.5+.065*c.skills.get("archery",0)
