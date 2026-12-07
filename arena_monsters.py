"""Laboratory encounter profiles, separate from the canonical first hunt."""
PROFILES={
 "ridgeback":{"name":"棘脊獵獸","hp":75,"speed":4,"damage":1.0,"armor":0,"range":1},
 "elder":{"name":"重甲棘脊獵獸","hp":120,"speed":4,"damage":1.35,"armor":32,"range":2},
 "stalker":{"name":"疾影裂爪獸","hp":65,"speed":2,"damage":.85,"armor":0,"range":3},
 "spell_hunter":{"name":"斷詠獵獸","hp":82,"speed":2,"damage":1.0,"armor":0,"range":3}}
def profile(s):return PROFILES.get(s.get("arena_monster"),PROFILES["ridgeback"])
def attack(s,distance):
    key=s.get("arena_monster","ridgeback");n=s["beast_moves"]
    if key=="elder":
        return (2,True,9,24,"重甲橫掃",1.35) if n%2 else (3,False,11,26,"破陣衝擊",1.55)
    if key=="spell_hunter":
        return (3,False,5,18,"追詠突刺",1.05) if distance>1 else (1,True,5,16,"近身斷詠",.9)
    if key=="stalker":
        return (3,False,6,17,"裂爪突襲",.9) if distance>1 else (1,True,5,15,"疾影迴斬",.85)
    wide=n%3==0
    return (2 if wide else 1,wide,10 if wide else 7,26 if wide else 20,"橫掃" if wide else "撲擊",1.0)
