"""Laboratory encounter profiles, separate from the canonical first hunt."""
PROFILES={
 "ridgeback":{"name":"棘脊獵獸","hp":75,"speed":4,"damage":1.0,"armor":0,"range":1},
 "elder":{"name":"重甲棘脊獵獸","hp":120,"speed":4,"damage":1.35,"armor":32,"range":2},
 "stalker":{"name":"疾影裂爪獸","hp":65,"speed":2,"damage":.85,"armor":0,"range":3},
 "spellhunter":{"name":"斷流追獵獸","hp":105,"speed":2,"damage":1.15,"armor":0,"range":4,"magic_factor":.7,"freeze_factor":.28,"pursue_recovery":True}}
def profile(s):return PROFILES.get(s.get("arena_monster"),PROFILES["ridgeback"])
def attack(s,distance):
    key=s.get("arena_monster","ridgeback");n=s["beast_moves"]
    if key=="elder":
        return (2,True,9,24,"重甲橫掃",1.35) if n%2 else (3,False,11,26,"破陣衝擊",1.55)
    if key=="spellhunter":
        return (4,False,5,14,"斷流直撲",1.15) if distance>1 else (2,True,6,15,"迴身裂擊",1.25)
    if key=="stalker":
        return (3,False,6,17,"裂爪突襲",.9) if distance>1 else (1,True,5,15,"疾影迴斬",.85)
    wide=n%3==0
    return (2 if wide else 1,wide,10 if wide else 7,26 if wide else 20,"橫掃" if wide else "撲擊",1.0)
