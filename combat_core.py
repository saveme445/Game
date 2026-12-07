"""First encounter combat kernel. Fixed game-minute substeps, not real-time spatial physics."""
from skill_model import practice_gain
import random

def threat(c):
    physical=.22*c.effective("STR")+.15*c.effective("DEX")+.13*c.effective("REF")+.10*c.effective("AGI")+.10*c.effective("CON")
    skill=.22*max(c.skills.get("blade",0),c.skills.get("unarmed",0))
    magic=.08*c.effective("MANA_OUT")*min(1,c.mana/max(1,c.attributes["MANA_CAP"]))
    return (physical+skill+magic)*(.5+.5*c.hp/100)*(.6+.4*c.stamina/c.max_stamina)

def choose_target(w,candidates):
    return max(candidates,key=lambda cid:(threat(w.characters[cid]),cid),default=None)

def hit(w,s,cid):
    c=w.characters[cid]
    if c.hp<=0 or c.location!="World/Wilderness": return 0
    evade=s["evade_until"].get(cid,0)>w.minute
    guard=w.settlement["guard_until"].get(cid,0)>w.minute
    damage=0 if evade else max(1,round((10-.055*c.effective("CON"))*(.5 if guard else 1)))
    c.hp=max(0,c.hp-damage)
    c.stress=min(100,c.stress+3)
    if damage:
        from daily_life import interrupt
        interrupt(w.daily[cid],w.minute)
    w.life_events.append({"type":"beast_encounter","minute":w.minute,"actor":cid,"damage":damage})
    return damage

def strike(w,s,cid):
    c=w.characters[cid]
    # Real skill, stamina and damage, never a protagonist bonus.
    damage=max(1,round(.08*c.effective("STR")+.04*c.effective("DEX")+.18*c.skills.get("blade",0)))
    s["beast_hp"]=max(0,s["beast_hp"]-damage)
    seed=w.settlement["night_world"]["seed"]+w.minute+sum(map(ord,cid))
    c.skills["blade"]=min(100,c.skills.get("blade",0)+practice_gain(c,"blade",5,outcome_draw=random.Random(seed).random()))
    w.life_events.append({"type":"beast_strike","minute":w.minute,"actor":cid,"damage":damage})
    return damage
