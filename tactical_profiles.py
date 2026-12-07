"""Bounded candidate weights for fictional combat. No hidden state or bonus resources."""
PROFILES={
 "utility":{"damage":1,"control":1,"support":1,"mana":1.15,"time":1,"minimum":12,"physical":"default"},
 "pressure":{"damage":1.25,"control":1,"support":.75,"mana":.85,"time":1.2,"minimum":8,"physical":"fast"},
 "economy":{"damage":1,"control":1,"support":.9,"mana":1.65,"time":1,"minimum":16,"physical":"default"},
 "control":{"damage":1,"control":1.35,"support":1.15,"mana":1.05,"time":1,"minimum":10,"physical":"control"},
}
def name(policy):return policy.split(":",1)[1] if policy.startswith("tuned:") else "utility"
def weights(v):return PROFILES.get(v.get("tuning"),PROFILES["utility"])
def category(k):
    if k in ("frost","frost_lance","ice_floor","mist","disrupt"):return "control"
    if k in ("mend","vigor","ward","counter_shell","enchant","stride","focus"):return "support"
    return "damage"
