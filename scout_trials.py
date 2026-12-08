import json
from showcase_trials import fight
for mode,role,other in (("pvp","scout","sniper"),("pvp","sniper","scout"),("pvp","skirmisher","sniper"),("pve","sniper","seer"),("pve","scout","seer")):
    for policy in ("utility","tuned:advanced"):
        r,_=fight(mode,role,other,policy,42,"long",limit=1200)
        print("SCOUT_TRIAL "+json.dumps({"mode":mode,**r}),flush=True)
