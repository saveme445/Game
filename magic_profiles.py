"""Node-specific effect budgets. Values are provisional game units.
A missing optional node changes only its own capabilities, not every metric.
"""
COSTS={
 "ember":[2,1,1,1,2,1,1],
 "frost":[3,2,1,2,2,1],
 "enchant":[2,1,1,2,1,1],
 "ward":[1,1,1,1,1,1],
 "disrupt":[2,2,3,2,1],
 "mend":[2,4,2,3,1],
 "vigor":[1,2,3,2,1],
 "stride":[1,2,2,2,1],
 "focus":[2,3,3,2]}
def metrics(spell,seq,used,valid):
    u=set(used)
    def total(values):return sum(v for k,v in values.items() if k in u)
    if not valid:return {"mana":0}
    r={"mana":sum(n for k,n in zip(seq,COSTS[spell]) if k in u)}
    if spell=="ward":
        r.update(reduction=round(total({"force_field":.1,"reshape":.1,"impulse":.1,"dissipate":.15,"trigger":.03,"magic_circle":.02}),3),
                 duration=total({"force_field":10,"reshape":5,"impulse":10,"dissipate":10,"trigger":15,"magic_circle":10}))
    elif spell=="enchant":
        r.update(bonus=round(total({"fire_source":.1,"energy_transfer":.05,"material_bind":.05,"energy_store":.05,"trigger":.05,"magic_circle":.05}),3) if "trigger" in u else 0,
                 duration=total({"fire_source":10,"energy_transfer":10,"material_bind":20,"energy_store":30,"trigger":20,"magic_circle":10}))
    elif spell=="frost":
        r.update(damage=total({"heat_extract":1,"energy_transfer":1,"phase_change":2,"reshape":1}),
                 slow=total({"phase_change":6,"reshape":4,"magic_circle":4}) if "phase_change" in u else 0)
    elif spell=="disrupt":
        r.update(delay=1+int("phase_mod" in u)+int("energy_transfer" in u)+int("magic_circle" in u),
                 range=1+2*int("energy_transfer" in u)+int("sense" in u)+int("magic_circle" in u))
    elif spell=="mend":r["heal"]=total({"tissue_repair":1,"bio_sense":2,"metabolic":2,"bio_energy":3,"magic_circle":2})
    elif spell=="vigor":r["restore"]=total({"bio_energy":2,"bio_sense":2,"metabolic":6,"feedback":4,"magic_circle":2})
    elif spell=="stride":r["duration"]=(30+20*int("feedback" in u)+10*int("magic_circle" in u)) if "impulse" in u else 0
    elif spell=="focus":
        r.update(bonus=total({"attention":3,"bio_sense":3,"feedback":6,"magic_circle":3}),
                 duration=total({"attention":20,"bio_sense":10,"feedback":30,"magic_circle":20}))
    return r
