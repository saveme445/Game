# Development changelog / 開發日誌

Version labels refer to source milestones, not necessarily downloadable releases. This branch does not change the 0.9 release or main. Dates are Taipei calendar dates.

## Alpha 0.10-dev.3 — 2026-12-07 — playable hunting trial

- Canonical species name: 棘脊獵獸 / Ridgeback Hunter. Previous reference image has unverified rights and is not bundled.
- Added isolated complete encounter using actual Character records and the prior species selector, with attack, heavy attack, guard, stamina recovery, retreat, scripted companion actions, gear, armor, hit/miss, death, abandoned gear and victory loot. Player can vary starting capabilities and seed. No scripted casualties.
- Tkinter client: run python hunt_trial.py, or choose the new test menu in main.py. No Ollama or regular save required. No persistent world mutation.
- Added seven test methods; current commit CI not yet confirmed. Native Windows and visual testing outstanding. Trial does not claim full combat/world integration.
- Previous dev.2 CI run #225 completed successfully: https://github.com/saveme445/Game/actions/runs/47764350804
- Next milestone: persistent encounter state, actual shared actions, physical equipment/inventory/loot, wounds, spatial combat and LLM companions. Inventory capacity remains pending.

## Alpha 0.10-dev.2 — 2026-12-07 — physical marks and hunting threat groundwork

Base: dev/alpha10-village-opportunities at 3982b1deb78541e807b3a5dcc9bfc2a7b4697690.

### Implemented in source (CI and native playtest pending)
- Individual carried wood/stone can receive up to four printable inscriptions; each up to 40 characters. One stamina and five game minutes in action-clock mode; current realtime client still uses its existing clock model. These are provisional tuning values.
- Marks are an optional list of physical text/symbols stored on the object. No creator or legal owner recorded in mark data. Existing object owner field is a legacy **current carrier** pointer, not personal property rights; farmland tenure is independent.
- Text inspection and the individual-item backpack panel render the inscription itself. Give, drop, pickup and v2 save/load retain the same object ID and marks. Existing saves without marks are accepted.
- Grounded AI may choose marking and exact marked-item transfer actions, with local observation only. The lost parcel shows its visible mark; notice claims are separate. The legacy parcel remains a special event and recreates its world object when dropped, rather than fully using generic item identity.
- Species-specific hunting threat selector (ridgeback_hunter; provisional name): effective STR 45%, SPD 25%, MANA_OUT 20%, CON 10%. Learned skills and hidden luck excluded. Dead or absent candidates excluded. No player priority. Pure function only; no live spawn, monster action or damage integration yet.

### Tests added
test_item_marks.py: persistent identity and inscription, inspection access, invalid text and save, AI choices, species-specific ranking and hidden/skill invariance. Run python -m unittest -v. No new test result is claimed here until CI or local execution confirms it.

### Next integration gates
1. Physical inventory capacity (mass, volume and container limits), including all production and commerce paths; distinguish stored objects from carried items. No automatic ownership checks for personal goods. Current inventory counts and account-based seeds/coins remain.
2. Generic taking/stealing/seizing and evidence-based recognition; actual physical storage/transport with location, route, shipment and loss. No teleportation or guaranteed delivery.
3. Hunting encounter state, species policy integration, equipment and combat time, injury/retreat/death and loot. Existing settlement attack/guard remains abstract. Skills influence actual combat separately, not this beast's direct sensing.
4. Visual inscription anchors on the same item instance when art is available; no new images now. First spell learning and live model/native Windows tests remain open.

## Alpha 0.10-dev.1 — village opportunities (base)
Optional notice board and funded parcel, recovery/return/open/drop and chapter continuation. See OPPORTUNITIES.md.

## Alpha 0.9 — packaged alpha
Windows packaging and launcher, player client and private opt-in reports. See WINDOWS_ALPHA.md.

## Alpha 0.8 / 0.7 / 0.6 / 0.5
Branching scenario tests; estate labor and rent; settlement economy and abstract conflict; player chat/history and optional quest. See STATUS.md for scope and limitations.
