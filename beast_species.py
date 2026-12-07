"""Species-specific fictional ecology and sensory policy.
Only the rift-scent beast prioritizes detectable danger. No skill-table access."""
RIDGEBACK_HUNTER="ridgeback_hunter"
RIFT_SCENT=RIDGEBACK_HUNTER
NAME_ZH="棘脊獵獸"
NAME_EN="Ridgeback Hunter"
SPECIES={RIDGEBACK_HUNTER:{"name":NAME_ZH,"habitat":"night wilderness","policy":"sensed_threat",
                     "hp":75,"windup_minutes":5,"recovery_minutes":30}}
def sensed_threat(c,observed_attack=0):
    # Direct bodily activity and emitted mana are fictional sensory proxies.
    # Experience/skill contributes only through a recently demonstrated attack.
    body=.35*c.effective("STR")+.20*c.effective("CON")+.15*c.effective("SPD")+.10*c.effective("AGI")
    aura=.15*c.effective("MANA_OUT")*min(1,c.mana/max(1,c.attributes["MANA_CAP"]))
    evidence=.05*min(100,max(0,observed_attack)*4)
    return (body+aura+evidence)*(.5+.5*c.hp/100)*(.6+.4*c.stamina/c.max_stamina)
def choose_target(w,species,candidates):
    if SPECIES[species]["policy"]!="sensed_threat": raise ValueError("No sensory policy for species")
    # Only already demonstrated attack effects enter assessment. Unseen skills do not.
    evidence={}
    for e in reversed(w.life_events):
        if type(e.get("minute")) is not int or e["minute"]<w.minute-60:continue
        if e.get("type")=="beast_strike" and e.get("actor") not in evidence:
            evidence[e["actor"]]=e["damage"]
    return max(candidates,key=lambda cid:(sensed_threat(w.characters[cid],evidence.get(cid,0)),cid),default=None)
