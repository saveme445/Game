"""Laboratory encounter profiles, separate from the canonical first hunt."""
PROFILES={
 "seer":{"name":"尋跡靈眼獸","hp":90,"speed":2,"damage":.95,"armor":5,"range":3,"sense":100,"perception":120},
 "ridgeback":{"name":"棘脊獵獸","hp":75,"speed":4,"damage":1.0,"armor":0,"range":1},
 "elder":{"name":"重甲棘脊獵獸","hp":120,"speed":4,"damage":1.35,"armor":32,"range":2},
 "stalker":{"name":"疾影裂爪獸","hp":65,"speed":2,"damage":.85,"armor":0,"range":3},
 "sentinel":{"name":"岩脊守衛獸","hp":155,"speed":3,"damage":1.45,"armor":45,"range":3,"sense":26},
 "pursuer":{"name":"疾風追獵獸","hp":95,"speed":1,"damage":1.1,"armor":8,"range":3,"sense":40},
 "ironhorn":{"name":"鐵角衝鋒獸","hp":130,"speed":2,"damage":1.2,"armor":20,"range":4,"sense":32},
 "spell_hunter":{"name":"斷詠獵獸","hp":82,"speed":2,"damage":1.0,"armor":0,"range":3}}
def profile(s):return PROFILES.get(s.get("arena_monster"),PROFILES["ridgeback"])
def attack(s,distance):
    key=s.get("arena_monster","ridgeback");n=s["beast_moves"]
    if key=="seer":return (3,False,5,15,"靈眼突擊",1.05)
    if key=="ironhorn":return (4,False,5,15,"鐵角衝刺",1.25) if distance>1 else (2,True,8,22,"旋角掃擊",1.1)
    if key=="sentinel":return (3,True,7,18,"岩脊震擊",1.45)
    if key=="pursuer":return (3,False,4,12,"追獵衝刺",1.1)
    if key=="elder":
        return (2,True,9,24,"重甲橫掃",1.35) if n%2 else (3,False,11,26,"破陣衝擊",1.55)
    if key=="spell_hunter":
        return (3,False,5,18,"追詠突刺",1.05) if distance>1 else (1,True,5,16,"近身斷詠",.9)
    if key=="stalker":
        return (3,False,6,17,"裂爪突襲",.9) if distance>1 else (1,True,5,15,"疾影迴斬",.85)
    wide=n%3==0
    return (2 if wide else 1,wide,10 if wide else 7,26 if wide else 20,"橫掃" if wide else "撲擊",1.0)
