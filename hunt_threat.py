"""Species-specific fictional hunting threat selector; no world mutations.
Used by the isolated hunting trial; not called by the persistent world scheduler yet. No hidden luck, learned skills,
identity, occupation, player/controller flag or future combat result is used.
"""
SPECIES = "ridgeback_hunter"
NAME_ZH = "棘脊獵獸"
NAME_EN = "Ridgeback Hunter"
# Provisional weights, direct effective capacities only.
WEIGHTS = {"STR": .45, "SPD": .25, "MANA_OUT": .20, "CON": .10}

def direct_threat(character):
    return sum(character.effective(k)*weight for k,weight in WEIGHTS.items())

def select_target(species, candidates, location):
    """Return one eligible character ID, or None; other species have no policy here."""
    if species != SPECIES:
        return None
    eligible = [c for c in candidates if c.hp > 0 and c.location == location]
    if not eligible:
        return None
    # Stable ID only breaks exact score ties; no protagonist priority.
    return min(eligible, key=lambda c: (-direct_threat(c), c.id)).id
