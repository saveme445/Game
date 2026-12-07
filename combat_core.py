"""First encounter combat kernel. Fixed game-minute substeps, not real-time spatial physics."""
from skill_model import practice_gain
import random
from game import WILD

ATTACKS={"normal":{"cost":8,"windup":5,"recovery":10,"power":1.0},"heavy":{"cost":14,"windup":10,"recovery":20,"power":1.65}}

def hit(w,s,cid,multiplier=1.0):
    c=w.characters[cid]
    if c.hp<=0 or c.location!=WILD: return 0
    evade=s["evade_until"].get(cid,0)>w.minute
    guard=w.settlement["guard_until"].get(cid,0)>w.minute
    damage=0 if evade else max(1,round((10-.055*c.effective("CON"))*(.5 if guard else 1)*multiplier))
    c.hp=max(0,c.hp-damage)
    c.stress=min(100,c.stress+3)
    if damage:
        # A heavy attack can be interrupted by a hit before completion.
        if s.get("strike_styles",{}).get(cid)=="heavy":
            s["strikes"].pop(cid,None);s["strike_styles"].pop(cid,None)
            w.life_events.append({"type":"strike_interrupted","minute":w.minute,"actor":cid})
        from daily_life import interrupt
        interrupt(w.daily[cid],w.minute)
    w.life_events.append({"type":"beast_encounter","minute":w.minute,"actor":cid,"damage":damage})
    return damage

def attack_damage(c,style="normal",multiplier=1.0):
    return max(1,round(multiplier*ATTACKS[style]["power"]*(.08*c.effective("STR")+.04*c.effective("DEX")+.18*c.skills.get("blade",0))))

def beast_damage(w,s,cid,damage,kind="beast_strike"):
    if s["beast_hp"]<=0:return 0
    spatial=s.get("spatial",{})
    if spatial.get("lab_training") and kind=="beast_strike":damage=max(1,round(damage*(1-min(.4,spatial.get("beast_armor",0)/100))))
    if spatial.get("lab_training") and kind=="magic_strike":
        import arena_monsters
        damage=max(1,round(damage*arena_monsters.profile(spatial).get("magic_factor",1)))
    damage=min(s["beast_hp"],damage)
    s["beast_hp"]-=damage
    if s["beast_hp"]==0 and not s.setdefault("beast_drops",[]):
        for kind in ("ridgeback_scale","ridgeback_hide"):
            s["beast_drops"].append(w.add(kind,WILD,"dropped"))
        w.sync()
        w.life_events.append({"type":"beast_defeated","minute":w.minute,"actor":cid,"drops":list(s["beast_drops"])})
    w.life_events.append({"type":kind,"minute":w.minute,"actor":cid,"damage":damage})
    return damage

def strike(w,s,cid,style="normal",multiplier=1.0):
    c=w.characters[cid]
    damage=beast_damage(w,s,cid,attack_damage(c,style,multiplier))
    if not damage:return 0
    seed=w.settlement["night_world"]["seed"]+w.minute+sum(map(ord,cid))
    c.skills["blade"]=min(100,c.skills.get("blade",0)+practice_gain(c,"blade",5,outcome_draw=random.Random(seed).random()))
    return damage
