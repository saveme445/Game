# 棘脊獵獸 / Ridgeback Hunter — hunting trial

Canonical species name confirmed 2026-12-07. Species ID ridgeback_hunter. Four-legged dark-scaled forest predator with pointed dorsal spines; visual reference direction accepted, but previous search image is not licensed or included. No third-party art assets are bundled.

## Play now from source
Python 3.10+ with Tkinter. Run `python hunt_trial.py` or open 棘脊獵獸｜戰鬥測試 in `python main.py`. No Ollama required. Restart with different player capability or random seed. The capability slider is a developer fixture, not the final character creation system. No regular save is loaded or changed.

## Rules
One player choice, then scripted companion choices, then one beast action unless encounter already ended. Four hunters use real Character records. Threat sensing uses existing effective STR/SPD/MANA_OUT/CON weights; skill, luck and controller excluded. Attack, heavy attack, guard, stamina recovery, and probabilistic retreat are available. Gear, armor, skill, stamina, hit/miss, HP, death, abandoned gear and loot affect the isolated encounter. Guard lasts one round. Same rules for all participants in the trial. The player can win, retreat, or die; no forced story casualties. Companions may retreat. After player exit, other participants' fate is unresolved, not fabricated. Loot is generated once, not added to persistent inventory. All parameters provisional.

## Limits and next acceptance
This is a complete isolated start-to-end encounter, not full world combat. No movement/range or hit locations, wound model, persistent equipment/loot/storage, spellcasting, asynchronous world clock, real LLM companions, monster ecology, or Windows package yet. Next: shared world action routing and state persistence, AI decision adapters, injury and gear transfers, physical inventory, hunt quest integration. No public author-only plot details.
