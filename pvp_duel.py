"""Isolated equal-fixture PvP: observe both actors before submitting either intent."""
from copy import deepcopy
from collections import Counter
import spatial_combat as sc,parallel_magic as magic,lab_builds,lab_observer,lab_tactical,role_tactics
import equipment_model as gear
from game import WILD
BUILDS={"scout":"dagger","vanguard":"greatsword","skirmisher":"dagger","arcanist":"staff","spellblade":"short_sword","archer":"bow","sniper":"bow","lancer":"spear"}
def configure(lab,build_a="spellblade",build_b="archer",policy_a="baseline",policy_b="utility",opening="near",swap=False):
    w=lab.w;s=sc.state(w);s["duel"]=True;s["lab_custom_stats"]=True;s["lab_talent"]="none"
    # Same initial attributes/conditioning/skills/resources except declared preset.
    template=w.characters["a"]
    attrs={k:50 for k in template.attributes}
    for cid,preset in (("a",build_a),("b",build_b)):
        c=w.characters[cid];c.attributes=dict(attrs);c.conditioning={k:1. for k in attrs};c.skills={"blade":30,"archery":30}
        c.location=WILD;c.hp=100;c.stress=0;c.hunger=0
        if preset=="scout":c.skills.update(tracking=75,stealth=60)
        if preset=="sniper":c.skills["elevation_sense"]=60
        lab_builds.apply(c,lab_builds.PRESETS[preset])
        # Remove asymmetric original story gear and cargo; replace with declared loadout only.
        for oid,o in list(w.objects.items()):
            if o["owner"]==cid and o["state"]=="carried":
                del w.objects[oid];s.get("packed",{}).pop(oid,None)
        s.get("equipment",{}).pop(cid,None);gear.slots(s,cid).clear()
        lab_builds.kit(w,s,cid,BUILDS[preset])
        magic.init(s)["known"][cid]=[] if preset in ("archer","sniper") else list(magic.SPELLS)
    s["scout_actors"]=[cid for cid,preset in (("a",build_a),("b",build_b)) if preset=="scout"]
    s["sniper_actors"]=[cid for cid,preset in (("a",build_a),("b",build_b)) if preset=="sniper"]
    long=opening in ("long","long_offset","huge")
    if long:
        s["duel_field"]=True;s["trap_charges"]={"a":2,"b":2};s["traps"]=[]
        import arena_grid
        s["arena_size"]=list(arena_grid.HUGE if opening=="huge" else arena_grid.LARGE);s["range_v2"]=True;s["arena_terrain"]=arena_grid.obstacles(tuple(s["arena_size"]))
        import battle_terrain
        battle_terrain.setup(s)
        import ranged_support
        for cid in ("a","b"):ranged_support.init(s,cid)
    pos={"near":([11,9],[16,9]),"far":([5,9],[22,9]),"offset":([8,6],[21,11]),"long":([185,125],[305,125]),"long_offset":([185,112],[305,135]),"huge":([1185,1000],[1305,1000])}[opening]
    if swap:pos=pos[::-1]
    s["positions"]={"a":list(pos[0]),"b":list(pos[1])};s["hostile"]={"a":"b","b":"a"}
    s["facing"]={"a":list(sc.direction_to(*pos)),"b":list(sc.direction_to(*pos[::-1]))}
    s["pending"].clear();s["buffer"].clear();s["ready"].clear();s["move_ready"].clear();s["guard"].clear();s["stagger"].clear();s["dodge"].clear()
    lab.duel={"builds":{"a":build_a,"b":build_b},"policies":{"a":policy_a,"b":policy_b},"notes":{},"actions":{"a":Counter(),"b":Counter()},"rejected":{"a":Counter(),"b":Counter()},"last":[]}
    from combat_bt import Board
    lab.bt_boards={cid:Board() for cid in ("a","b")}
    lab.kit=BUILDS[build_a];lab.combat_role=build_a;lab.observer="duel"
    w.sync()
    return lab
def view(lab,cid):
    fields=("actor","kit","combat_role","_tactical_catalog_key","_tactical_catalog")
    old={k:getattr(lab,k) for k in fields}
    try:
        lab.actor=cid;lab.combat_role=lab.duel["builds"][cid];lab.kit=BUILDS.get(lab.combat_role,"unarmed")
        # Reuse authoritative observer snapshot but not the other actor's cached spell list.
        lab._tactical_catalog_key=None
        v=lab.snapshot()
        teams=sc.state(lab.w).get("teams",{})
        if teams:
            for row in v["people"]:row["hostile"]=teams.get(row["id"])!=teams.get(cid)
        # Never give a policy the other policy's private planning state.
        for k in ("duel","observer_plan","tactical_audit","tactical_context"):v.pop(k,None)
        if sc.state(lab.w).get("duel_field"):
            import duel_field
            import battle_terrain
            v=duel_field.percept(lab.w,sc.state(lab.w),cid,deepcopy(v))
            return battle_terrain.perceive(lab.w,sc.state(lab.w),cid,v)
        return deepcopy(v)
    finally:
        for k,x in old.items():setattr(lab,k,x)
def dispatch(lab,cid,a):
    w=lab.w;s=sc.state(w);verb=a["action"]
    if verb=="move_intent":
        d=tuple(a["direction"]);return d==(0,0) or sc.move(w,cid,*d,sprint=a.get("sprint",False))
    if verb=="aim":return sc.aim(w,cid,a["direction"])
    if verb=="magic":return magic.submit(w,s,cid,a["spell"])
    if verb=="magic_fusion":return magic.fusion_submit(w,s,cid,a["spell"])
    if verb=="magic_mode":return __import__("cast_modes").submit(w,s,cid,a["spell"],a["mode"],a["size"])
    if verb=="special":return __import__("special_commitment").begin(w,s,cid,a["mode"])
    if verb=="special_press":return __import__("special_commitment").press(w,s,cid,a["key"])
    if verb=="scout_blink":return __import__("scout_combat").blink(w,s,cid,a.get("target"))
    if verb=="shadow_step":return sc.shadow_step(w,s,cid)
    if verb=="binding_sigil":return __import__("ranged_support").place(w,s,cid)
    if verb=="place_snare":return __import__("duel_field").place(w,s,cid)
    if verb=="conceal":return __import__("duel_field").conceal(w,s,cid)
    return sc.submit(w,cid,verb,a.get("direction",s["facing"].get(cid)))

def step(lab):
    w=lab.w;s=sc.state(w);duel=lab.duel
    if any(w.characters[cid].hp<=0 for cid in ("a","b")):return
    plans={}
    for cid in ("a","b"):
        v=view(lab,cid);v["hp"]=100*v["hp"]/v.get("max_hp",100);style="blade" if duel["builds"][cid] in ("vanguard","archer","sniper","lancer") else "mixed"
        lanes,note=lab_observer.plan(v,style)
        if duel["policies"][cid]=="bt":
            import combat_bt
            lanes,note=combat_bt.plan(v,style,lab.bt_boards[cid])
        if duel["policies"][cid]=="classic":
            import classic_tactics
            lanes,note=classic_tactics.plan(v,style)
        if duel["policies"][cid]=="utility" or duel["policies"][cid].startswith("tuned:"):
            from tactical_profiles import name
            v["tuning"]=name(duel["policies"][cid])
            lanes,note,_=lab_tactical.select(v,style,lanes,note);lanes,note=role_tactics.apply(v,lanes,note,style)
        if s.get("duel_field"):
            import duel_field
            if (duel["policies"][cid] in ("utility","classic","bt") or duel["policies"][cid].startswith("tuned:")):lanes,note=duel_field.augment(v,lanes,note)
            elif not any(x["hostile"] for x in v["people"]):lanes,note=duel_field.search(v)
        if duel["builds"][cid]=="lancer":
            for a in lanes["operation"]:
                if a["action"]=="move_intent" and a["direction"]!=[0,0]:a["sprint"]=True
        if (duel["policies"][cid] in ("utility","classic","bt") or duel["policies"][cid].startswith("tuned:")):
            import ranged_support
            lanes,note=ranged_support.augment(v,lanes,note)
        if duel["policies"][cid] in ("tuned:advanced","tuned:disciplined") or v.get("special"):
            import advanced_tactics
            lanes,note=advanced_tactics.plan(v,lanes,note,style)
        if v.get("scout"):lanes,note=__import__("scout_combat").plan(v,lanes,note)
        plans[cid]=lanes;duel["notes"][cid]=note
    order=("a","b") if s["tick"]%2==0 else ("b","a")
    duel["last"]=[]
    for cid in order:
        for lane in ("operation","magic","combat"):
            for a in plans[cid][lane]:
                verb=a["action"]
                if verb=="move_intent":
                    step=tuple(a["direction"]);ok=step==(0,0) or sc.move(w,cid,*step,sprint=a.get("sprint",False))
                elif verb=="aim":ok=sc.aim(w,cid,a["direction"])
                elif verb=="magic":ok=magic.submit(w,s,cid,a["spell"])
                elif verb=="special":
                    import special_commitment
                    ok=special_commitment.begin(w,s,cid,a["mode"])
                elif verb=="special_press":
                    import special_commitment
                    ok=special_commitment.press(w,s,cid,a["key"])
                elif verb=="magic_mode":
                    import cast_modes
                    ok=cast_modes.submit(w,s,cid,a["spell"],a["mode"],a["size"])
                elif verb=="magic_fusion":ok=magic.fusion_submit(w,s,cid,a["spell"])
                elif verb=="scout_blink":ok=__import__("scout_combat").blink(w,s,cid,a.get("target"))
                elif verb=="shadow_step":ok=sc.shadow_step(w,s,cid)
                elif verb=="binding_sigil":
                    import ranged_support
                    ok=ranged_support.place(w,s,cid)
                elif verb=="conceal":
                    import duel_field
                    ok=duel_field.conceal(w,s,cid)
                elif verb=="place_snare":
                    import duel_field
                    ok=duel_field.place(w,s,cid)
                else:ok=sc.submit(w,cid,verb,a.get("direction",s["facing"].get(cid)))
                key=verb+(":"+a["spell"] if "spell" in a else "")
                (duel["actions"] if ok else duel["rejected"])[cid][key]+=1
                duel["last"].append({"actor":cid,"command":a,"accepted":ok})
    sc.tick(w,None)
    import special_commitment
    special_commitment.tick(w,s)
    if s.get("duel_field"):
        import duel_field
        duel_field.tick(w,s)
    lab.observer_actions=sum(sum(v for k,v in x.items() if k not in ("aim","move_intent")) for x in duel["actions"].values())
    lab.observer_note="A："+duel["notes"]["a"]+"｜B："+duel["notes"]["b"]
