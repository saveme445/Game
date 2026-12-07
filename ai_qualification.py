"""Provisional qualification gates; no human-skill claims or automatic promotion."""
TIERS={
 "novice":{"label":"新手","min_games":20,"min_decisive_win":.25,"max_timeout":.65},
 "trained":{"label":"熟練","min_games":40,"min_decisive_win":.45,"max_timeout":.45},
 "advanced":{"label":"進階","min_games":60,"min_decisive_win":.60,"max_timeout":.30},
 "expert":{"label":"專家","min_games":100,"min_decisive_win":.75,"max_timeout":.20},
}
def assess(rows,policy,role):
    # Only an explicit independent qualification suite can award a rank.
    seen=[]
    for r in rows:
        if r.get("split")!="qualification":continue
        for cid in ("a","b"):
            if r[cid]==role and r["policy_"+cid]==policy and r["policy_a"]!=r["policy_b"]:
                seen.append((r["seed"],r["winner"],cid))
    n=len(seen);wins=sum(w==c for _,w,c in seen);loss=sum(w in ("a","b") and w!=c for _,w,c in seen);timeouts=sum(w=="timeout" for _,w,c in seen)
    rate=wins/max(1,wins+loss);timeout=timeouts/max(1,n);seeds=len({s for s,_,_ in seen})
    qualified=[k for k,v in TIERS.items() if seeds>=3 and n>=v["min_games"] and rate>=v["min_decisive_win"] and timeout<=v["max_timeout"]]
    return {"rank":qualified[-1] if qualified else "unrated","games":n,"seeds":seeds,"decisive_win_rate":rate,"timeout_rate":timeout}
