# Regions and governance v0.1 — 克勞賽斯區域與政體

## Canon from user, superseding earlier inconsistent lore
- Both states publicly use the identical name, flag, emblem, shared cultural heritage and deity; they regard the other claimant as illegitimate.
- WEST: divine-right monarchy (君權神授). Traditional resource base: agriculture, mining, fisheries and husbandry.
- EAST: theistic constitutional order (天主立憲). The people elect the prime minister, then God crowns that leader. Homeland specializes in ancient ruins and artifacts and has scarce basic resources. EAST occupies a central plain larger than WEST's entire territory, supplementing its basic resource supply. The plain has abundant ancient ruins, cultural relics and dungeons.
- Central mountains are steep, sharp and hard to traverse; waterways are sea-wide, so naval forces and shipping develop in both countries. Surrounding frozen lands conceal the wider world.
- Both states include agricultural, commercial, urban center, residential and mixed residential-commercial areas, with institutions, classes and comparable daily lives. No forced moral alignment, personality or profession by nationality.
- Players may be born into noble, commoner or serf households; region and household circumstances change opportunities, constraints and social pressures. Poverty does not automatically imply criminality, nor nobility malice.
- Existing fields, growing crops, stores and institutions precede player birth. Crop growth starts only after land clearing is complete. For a batch, the entire selected batch completes clearing before its growth clock starts. Weather can damage crops or yield bumper harvests. Crop taxes, rulers, nobles, tax changes and public relief matter.

## Proposed regional structure (not runtime map)
Each state has the same baseline region categories, repeated as geography requires:
1. Capital/urban core: government, court or cabinet, legislature where applicable, church, university, archive.
2. Commerce and port: markets, warehouses, shipping and shipbuilding.
3. Noble residential/estate: households, inheritance, political patronage and land management.
4. Commoner residential: housing, employment, family, public services.
5. Mixed residential-commercial: shops, workshops, taverns, neighborhood commerce.
6. Agricultural and rural settlements: crops, pastoral work, tenant/serf households, stores.
7. Mining/fishing/forestry where appropriate; local resource distributions differ.
8. Military/naval installations and border services.
9. Academic/religious sites as independent or nested districts.
Central mountain-water belt includes occupied plain, navigation hubs, ancient ruins, excavation sites and dungeons. Geographic region identity, administrative control, land title, actual access and each character's perceived legitimacy are separate. The plain's original ownership and history are unknown. No fixed map size or region counts yet.

## Proposed political simulation
Both societies retain church and pope, education, guilds, nobles, commoners and rural dependents. WEST's executive derives legitimacy from royal lineage under divine-right doctrine; succession, royal household and noble patronage are potential systems. EAST's elected prime minister receives divine coronation; elections, coalition building, policy and institutional legitimacy are potential systems. The mechanics of coronation, franchise, term length, legislature and constitutional limits are undecided; actual divine powers are not an initial established discipline. Do not make the pope a proven intermediary without author approval. Roles, authority, public offices and family holdings should be distinct from private wealth and feelings. A political decision must be proposed by an authorized character/institution, validated against its jurisdiction and resources, and logged. Taxes and relief must transfer actual resources, not create them invisibly. Both systems can contain compassionate, corrupt, capable or incompetent characters.

## Proposed resource and discovery loops
WEST exports traditional agricultural, mineral, fishery and livestock products; EAST's homeland specializes in archaeological sites, relics and restoration/interpretation. The central plain supplies EAST with ordinary resources while also containing relics and dungeons. These are relative specializations rather than bans. Trade, transport, economic shocks, resource demand and political decisions emerge from actual stocks and institutions. Excavation may yield materials, documents or uncertain knowledge with provenance; study, conservation, publication, access restrictions and possible heresy investigation connect archaeology to the existing hidden-knowledge design. No automatic supernatural unlock, infinite treasure or forced explanation of ruin origins. Dungeons can include noncombat research, exploration and preservation; hazards and inhabitants remain undecided.

## Initial-world and agricultural design
Generate a seeded initial world snapshot with pre-existing households, crop phases, inventories, granaries, local authority and policies before player birth; optional bounded prehistory simulation may evolve these facts later. Never start all crops at zero or require the player to invent farming. Separate batch clearing completion, sowing/growth, maturity, harvest, weather and yield, tax/rent/reserve and distribution. Weather is shared at regional time intervals rather than rolled separately by each harvesting character; conserve food on tax and relief transfers. Separate raw yield from net household food; make taxes, losses and relief auditable. Actual calendar, seed stock, land area units, weather probabilities, tax rates and prehistory duration remain to be balanced.

## Implementation priority and current limits
This file is a design specification only. The executable remains the six-character local prototype with communal plots and serial action time; it has no regional governance, elections, nobles, weather, pre-existing world economy or true naval travel yet. User's real-model 35fe428 test: 50 unit tests passed; 30-turn run accepted 30; longer run stopped at 127 accepted turns/6036 game minutes with all six dead, 36 farm actions, 47 harvest, 41 rest, 3 move, no eating and no reported adapter/engine rejection. This is a major behavioral and scheduling issue, not evidence of voluntary ideological starvation. Prioritize actionable food consumption, observation clarity, independent actor clocks, pre-existing food economy and seeded regression scenarios before expanding political simulation. No runtime changes in this lore revision.
