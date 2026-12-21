# Create: Cogs to Cosmos Dungeons

Dungeon instances for the Create: Cogs to Cosmos modpack (NeoForge 21.1.x, Minecraft 1.21.1). Mod id: `ctcdungeons`.

The mod has one dungeon: the test complex under the **Lost Launch Site**, a maze of rooms built fresh for each party
and entered through the black portal under the launch site's rocket. Inside, players:

- fight mobs,
- fight a boss,
- mine ores,
- open chests.

## Playing

There are no keys: a run starts at a **dungeon gate** or the **dungeon portal** over it (see below). The pack's own
dungeon, the **Meridian Test Complex** (`ctcdungeons:dungeon`), opens at the portal under the rocket of the Lost Launch
Site.

1. Use the portal. The entry screen shows the dungeon, its objectives and rewards; players standing near are invited.
   At most 3 players enter the test complex together.
2. A bar at the top shows the time left (20 minutes). A run is 12 rooms.
3. The run goes down through three **zones**: the Cooling Works near the start, the Assembly Bays, and the Ignition Pits
   around the boss. Each zone has its own rooms, ores, loot and tunnels. All the mobs are zombies, more of them per
   room on the way down.
4. A room spawns its mobs when the first player comes to it, in two waves: the second comes when the first is nearly
   dead, and brings the room's **elite** (bigger, tougher, with loot of its own).
5. A **combat room seals** its doors once a player is inside, and opens when all its mobs are dead. If nobody is left
   inside, or after 5 minutes, it opens anyway; mobs left over glow after a minute.
6. **Treasure chests** stay locked until the mobs of their room are dead.
7. Find the boss room and kill the boss, the **Ignition Brute**: it punches with either fist, sweeps everyone within 4 blocks away, charges in a straight line after a line
   of flames shows where (and is stunned when it hits a wall), and slams the ground to slow everyone within 6 blocks.
   At half health it calls for help once. It drops one share of loot for every
   player in the run, an exit appears, and everyone is sent home 30 seconds later.
8. When the boss dies, every player in the run also gets the reward shown on the entry screen: one **Navigation
   Core** (`cogstocosmos:navigation_core`), an item of the Create: Cogs to Cosmos modpack that its rocket needs.
   Without that pack the item does not exist, and the dungeon shows and gives no such reward.

**More players, stronger mobs.** The number of mobs never changes. For every player past the first, mobs get +50%
health and +15% damage, the boss +75% health and +15% damage. The party is counted when a room wakes up, so later
rooms get easier if someone leaves.

Ways out:

| What happens | Result |
| --- | --- |
| Use a **Dungeon Exit** block (start room; boss room after the kill) or `/ctcdungeons leave` | You go back to where you entered |
| You die | You are sent back alive, with your inventory; you are out of the run |
| Time runs out | Everyone is sent back |
| The last player leaves | The run ends |
| The start is cancelled before anyone got in | The gate's price goes back to the player who paid it |
| You log out | You stay in the run; if it has ended when you return, you are sent back |

Runs cannot start on Peaceful difficulty: the mobs and the boss would vanish.

Every room and every tunnel is wrapped in dungeon stone, which cannot be broken, not even by a Wither; so are closed doors and locked treasure chests. Ores, open chests, the decoration inside a room and the visible lining of a tunnel can be broken; behind them is the dungeon stone. Explosions and mobs break no blocks at all in dungeon dimensions.

### Dungeon gates

A **Dungeon Gate** opens one particular dungeon. The pack places it: by hand, in a structure template (its settings
are saved with the template), at a quest location. A **Dungeon Portal** is the black 3 x 3 surface laid over a
hidden gate; using any part of it uses the gate below (up to two blocks down and across).

Using a gate or portal opens the **entry screen**: the dungeon's name and description, its objectives (rooms or
zones, the boss, the time limit, plus any from the dungeon's `briefing`), the rewards to expect, the entry cost and
who would come along. When the player starts, every player within `partyRadius + 2` blocks of the gate (as many as
fit into a party) gets the same screen as an invitation and has 20 seconds to come along or stay behind. The run
starts once everyone answered or the time ran out, with the players who said yes and are still within 16 blocks.
The gate asks for whatever it is set to:

| Setting | Values | Default |
| --- | --- | --- |
| dungeon | a dungeon id, e.g. `ctcdungeons:dungeon` | none (the gate does nothing) |
| cost | an item and a count, taken from the inventory of the player who starts; given back if the start is cancelled | free |
| uses | `unlimited`, `per_player` (once for each player), `once` (once in the world) | `unlimited` |
| cooldown | seconds between two starts | 0 |

Set them with `/ctcdungeons gate <pos> dungeon|cost|uses|cooldown ...`, or as block entity data
(`/data merge block <pos> {dungeon: "ctcdungeons:dungeon", cost: {id: "minecraft:diamond", count: 2}, uses: "per_player", cooldown: 60}`).
A gate that still names `ctcdungeons:arena_orbit` from before 0.3.0 (the launch sites of older worlds) leads to
`ctcdungeons:dungeon` instead.
`/ctcdungeons gate <pos>` shows them; `/ctcdungeons gate <pos> reset` forgets who used the gate. A start that is
cancelled before anyone got in does not count as a use. Gates cannot be broken.

When the boss of a dungeon dies, every member in the run gets the dungeon's `advancement` (by default
`ctcdungeons:dungeons/<dungeon>`, hidden, with no toast). A quest checks for it with an advancement task, for
example "clear the Lunar Asteroid Field".

### Lost Launch Site

The Lost Launch Site (`ctcdungeons:lost_launch_site`) uses the Meridian template, 105 x 72 x 91 (X, Y, Z).
Approach from the south along the marked runway and climb the steps to the pad. The black portal to the Meridian
test complex (`ctcdungeons:dungeon`, free, 30 seconds between two starts) lies on the floor of the flame pit, right under the rocket; a ladder on the pit's south-east wall leads down.
The 3 x 3 portal uses one animated vortex. Build a level square of dungeon portal blocks (1 x 1 through
9 x 9) over a dungeon gate one or two blocks below its center. For even sides use the southeast center block.
Leave a flat surround for the quarter-block mist border. Run `python tools/make_portal_assets.py` to regenerate
the animated sprites and tile models.

Twin service towers flank a four-booster rocket. A radar dish crowns the damaged rail hangar.
Follow the freight siding past the steam pipes to the control tower with the red gear pennant.
Climb the service ladders for salvage. The gate and loot use the same settings as the original launch site.
Create Deco supplies the sheet metal, windows, supports and ladders.

It spawns in open grassland: plains, sunflower plains, meadows and savannas
(`#ctcdungeons:has_structure/lost_launch_site`), one per 24 x 24 chunk cell at most (`spacing` 24, `separation`
8), and only where the ground fits. It is a `ctcdungeons:site` structure (see `worldgen/structure/lost_launch_site.json`): the ground height is
sampled over the whole footprint and the site goes a little below the middle of it; places that are too steep
(`max_spread`), touch water within 6 blocks, or where the footprint reaches outside those biomes
get no site; the ground is filled in under the template where it falls away, and the
terrain within 10 blocks is banked up or cut back into a slope to meet the site's edge. The blocks used for that are
the site's `cover` (top of banked ground, default grass), `fill` (under it, default dirt) and `deep` (default stone);
sand, red sand and gravel already on top are kept.
A site can instead be blended into the terrain (`blend`, the width of the blend band; 0, the default, keeps the
banked site above). Then only columns with buildings in them (the footprint) are placed as they are, on their own ground
layer; the template's loose ground decoration elsewhere (sand, rock, a dug trench) is moved up or down to sit on the
real terrain, terrain poking up inside the footprint is cleared, and the terrain is eased from the site's ground height
back to its own over a band whose width wanders by up to 5 blocks, with the materials already on its surface. Rocks
from `scatter` are strewn over the band, thinning out away from the site. Blended sites use `terrain_adaptation` none.
`/locate structure ctcdungeons:lost_launch_site` finds one; a quest can point
there. The template is generated: `python tools/make_meridian.py` writes
`data/ctcdungeons/structure/launch_site/meridian.nbt`. In a flat test area run
`/place template ctcdungeons:launch_site/meridian ~-52 ~-5 ~-84` while standing on the ground facing north.
Meridian replaced the first launch site; `tools/make_launch_site.py` only holds the builders it shares.

Nothing in it is worth mining for machines: the structure is Create Deco sheet metal, supports, windows and ladders
(they load as air without Create Deco), and every machine part is a rusty decoration block (below). The rails are vanilla.

### Meteor Crater (Moon)

The Meteor Crater (`ctcdungeons:meteor_crater`) is the chapter 3 side dungeon for Applied Energistics 2. AE2 meteorites
do not generate in the pack, so its boss is where the four inscriber presses come from.

- **Surface.** A `ctcdungeons:crater` structure (no template; `world/CraterStructure.java`): a bowl of moon sand about
  30 blocks across its radius with basalt ejecta fans and a raised rim, and a half-buried sky stone meteorite in the
  middle, flanked by tilted slabs of crust. A lit path cut through the rim leads to an airlock and a tunnel into a
  chamber inside the meteorite, where a 3 x 3 portal over a hidden gate opens the dungeon (free, unlimited, 30 seconds
  between two starts). It spawns in `ad_astra:lunar_wastelands`
  (`#ctcdungeons:has_structure/meteor_crater`), one of the three Moon surface sites in the shared `moon_sites` structure set: one site per 36 x 36 chunk cell at most, picked evenly among the three, so they never spawn on top of each other and lie at least 16 chunks apart, where the ground is level enough. `/locate structure ctcdungeons:meteor_crater` finds one.
- **Dungeon.** 14 rooms, 25 minutes, up to 3 players, mobs at x1.5 health and x1.25 damage. It runs in the
  `ctcdungeons:moon` dimension it shares with the other Moon dungeons: low gravity, no air, so players need space suits.
  Three zones: Impact Fracture (moon rock, a wrecked survey camp), Certus Geodes (basalt and calcite around certus
  quartz) and Sky Stone Core (sky stone veined with fluix). Corrupted lunarians and star crawlers from Ad Astra, with
  husks and skeletons. The rooms are made by `python tools/rooms_crater.py`; the tier, loot and worldgen files by
  `python tools/make_crater_data.py`.
- **Certus quartz.** The ore rooms are the pack's certus source: certus quartz blocks and damaged, chipped and flawed
  budding quartz (more and better towards the core), sky stone and fluix blocks in the core. Chests carry certus,
  charged certus, fluix, silicon and sky dust; locked treasure chests sometimes hold budding quartz.
- **Boss: Certus Colossus** (`ctcdungeons:certus_colossus`, 480 health). A fist smash in front of it; a refraction
  beam that traces its line for 1.5 seconds and then sweeps 50 degrees (jump over it); crystal eruptions under every
  player, ringed with sparks 1.3 seconds before they burst. At half health, once, it raises four 3-block certus
  pylons 9 blocks around it and takes no harm, healing slowly, until every block of every pylon is broken; then it
  staggers for 4 seconds and takes 50% more damage. After the shield it attacks more often. The skin is baked by
  `python tools/make_colossus_texture.py`.
- **Rewards.** Every member gets the four presses (`briefing.rewards`) and the advancement
  `ctcdungeons:dungeons/meteor_crater`. The boss also drops certus, charged certus, fluix, sky stone, diamonds, a
  flawed budding quartz, enchanted books and a Silent Gear piece.
- The Mysterious Cube is never placed: breaking one drops all four presses.

### Selene Nuclear Plant (Moon)

The Selene Nuclear Plant (`ctcdungeons:nuclear_plant`) is the chapter 3 main-line dungeon for the heat chain. The pack
has no Nether, so its reward is the only blaze source: a blaze spawner for blaze burners, heated mixing and brass.

- **Surface.** A `ctcdungeons:nuclear_plant` site (template `nuclear_plant/selene`, made by
  `python tools/make_nuclear_plant.py`): a cracked containment dome between two cooling towers (one collapsed), a
  turbine hall, an office block, a broken fence and a road to the dome door. A 3 x 3 portal on the dome floor, over a
  hidden gate, opens the dungeon (free, unlimited, 30 seconds between two starts). It spawns in
  `ad_astra:lunar_wastelands` (`#ctcdungeons:has_structure/nuclear_plant`), one of the three Moon surface sites in the shared `moon_sites` structure set: one site per 36 x 36 chunk cell at most, picked evenly among the three, so they never spawn on top of each other and lie at least 16 chunks apart. It is blended into the terrain (`blend` 9), with moon cobblestone, stone and basalt scattered
  around it.
  `/locate structure ctcdungeons:nuclear_plant` finds one. The site holds no spawners.
- **Dungeon.** 14 rooms, 25 minutes, up to 4 players, mobs at x1.5 health and x1.25 damage, in the shared
  `ctcdungeons:moon` dimension (low gravity, no air, -173 °C: space suits needed). Three zones: Turbine Hall (zombies,
  husks, skeletons), Fuel Handling (adds magma cubes and the first blazes) and Reactor Core (mostly blazes). The rooms
  are made by `python tools/rooms_reactor.py`, the loot tables by `python tools/make_nuclear_plant_loot.py`.
- **Boss: Meltdown Core** (`ctcdungeons:meltdown_core`, 420 health, scale 2.5). A giant blaze that hovers over its
  target and fires fireball volleys; every 10 seconds or so it charges a heat wave (a ring of flame closes in for 1.5
  seconds) that burns and throws back everyone within 7 blocks. Below two thirds and below one third of its health it
  goes into meltdown: shielded for 7 seconds, it spins a spiral of fireballs, then sinks to the floor to vent for 5.5
  seconds and takes 75% more damage. Each meltdown makes it attack faster. At half health it calls 4 mobs of its zone.
  Skin: `python tools/make_meltdown_texture.py`.
- **Rewards.** Every member gets a blaze spawner on every clear (`briefing.rewards`, a `minecraft:spawner` with
  blaze `block_entity_data`) and the advancement `ctcdungeons:dungeons/nuclear_plant`. The boss also drops diamonds,
  desh, ostrum, blaze rods, enchanted books and a Silent Gear piece.
- **No spawner duplication.** With Apothic Spawners, Silk Touch I picks up a spawner. In every dungeon dimension
  spawners cannot be broken or placed by players outside creative, so nothing found or set down in a run leaves it.
  The reward spawner can still be moved with Silk Touch in the normal world.

### Moon Crash Site (Moon)

The Moon Crash Site (`ctcdungeons:crash_site`, the Wreck of the Halcyon Drift) is the chapter 3 main-line dungeon for
the ship: its reward is the ship blueprint that the ctcships shipyard needs (and keeps) to build a ship.

- **Surface.** A `ctcdungeons:moon_crash_site` site (template `crash_site/halcyon`, 128 x 40 x 64, made by
  `python tools/make_crash_site.py`): a freighter that ploughed a trench across the regolith, threw a wing into it and
  broke in two against a crater rim, engines at the west end, nose buried at the east. A 3 x 3 portal on the ground in
  the break between the two halves, over a hidden gate, opens the dungeon (free, unlimited, 30 seconds between two
  starts). Salvage barrels lie in the open hull ends and among spilled containers. It spawns in
  `ad_astra:lunar_wastelands` (`#ctcdungeons:has_structure/moon_crash_site`), one of the three Moon surface sites in the shared `moon_sites` structure set: one site per 36 x 36 chunk cell at most, picked evenly among the three, so they never spawn on top of each other and lie at least 16 chunks apart. It is blended into the terrain (`blend` 9): the
  hull sits on its own ground while the skid trench, berms and ejecta follow the terrain. `/locate structure ctcdungeons:moon_crash_site`
  finds one.
- **Dungeon.** 14 rooms, 25 minutes, up to 4 players, mobs at x1.5 health and x1.5 damage, in the shared
  `ctcdungeons:moon` dimension (low gravity, no air, -173 °C: space suits needed; a space suit holds 10 minutes of
  oxygen, a netherite one 20, and nothing in the run refills it). Three zones: Cargo Holds (zombies, husks, skeletons,
  star crawlers), Crew Decks (adds corrupted lunarians) and Drive Section (mostly skeletons, corrupted lunarians and
  star crawlers, a few blazes). Every room is a deck of the ship with a breach where Moon rock pushed through the hull,
  buckled floor plates and fallen beams. The rooms are made by `python tools/rooms_wreck.py`, the loot tables by
  `python tools/make_crash_site_loot.py`; chests carry brass-age Create parts, Ad Astra steel and desh, food and
  Silent Gear tools.
- **Boss: Wreck Warden** (`ctcdungeons:wreck_warden`, 420 health, armour 10). The freighter's security mech, waiting
  on the bridge. A claw swipe in front of it; an arm cannon whose red aiming line follows its target, turns yellow when
  it locks and fires half a second later along the locked line (walls and the bridge's pillars stop it); a leap in an
  arc to where its target stood, the landing spot ringed while it flies, with a shockwave around it on landing. Below
  half health it overheats: it attacks more often, and after every cannon shot it has to vent for 3 seconds, standing
  still and taking 75% more damage. At half health it calls 4 mobs of its zone. Its knockback is small on purpose: in
  Moon gravity a thrown player flies a long way. Skin: `python tools/make_warden_texture.py`.
- **Rewards.** Every member gets a Kestrel blueprint (`ctcships:ship_blueprint`, `briefing.rewards`) on every clear
  and the advancement `ctcdungeons:dungeons/crash_site`. Without ctcships the item does not exist and no blueprint is
  shown or given. The boss also drops diamonds, desh, steel, precision mechanisms, enchanted books and a Silent Gear
  piece.

### Dungeon teleporter

`ctcdungeons:dungeon_teleporter` is a one-use ticket into a dungeon, meant to be sold or handed out (it has no recipe).
Using it starts a new run of its dungeon for the player alone, right where they stand, with the usual start cooldown;
leaving the run brings them back to that spot. It is used up when the run starts and given back if the start is
cancelled. It does nothing inside a run. The dungeon is the `ctcdungeons:teleport_target` component; a plain item opens
`ctcdungeons:dungeon`, the Meridian Test Complex. For another dungeon:
`/give @s ctcdungeons:dungeon_teleporter[ctcdungeons:teleport_target={dungeon:"<id>"}]`.
`python tools/make_teleporter_texture.py` draws its texture.

### Rusty decoration blocks

Look-alikes of machine parts for the ruins around dungeon entrances: shaft, cogwheel, large cogwheel, gearbox, pump,
pipe, tank, press, basin, steam engine, bearing, sail frame, torn sail and hand crank
(`ctcdungeons:rusty_*`, `ctcdungeons:torn_sail`). They do nothing and they drop
nothing when broken. They are in the creative tab for building more ruins. Models and textures are drawn by
`python tools/make_rusty_assets.py` (Python 3, standard library only). The script draws 16 px weathered machinery and plating with [weathered.py](tools/weathered.py) and 32 px dungeon and sail textures with [foundry.py](tools/foundry.py). Weathered steel decks connect to adjacent decks on all six sides. Entrance structures should use only these and other decorative
blocks, so a ruin is never a free source of machines or metal.

### Arena support

The run code can also build open-space **arenas** (floating asteroids with zones, waves and a boss zone; `arena` in a
dungeon file, see below), but no arena dungeon ships any more: the orbit, Moon and Mars arenas and their dimensions
were removed. An arena needs a dungeon dimension of its own.

## Commands

| Command | Who | What |
| --- | --- | --- |
| `/ctcdungeons leave` | everyone | Leave the current run |
| `/ctcdungeons start <dungeon> [players]` | operators | Start a run without a gate; `<dungeon>` is an id like `ctcdungeons:dungeon` (this mod's namespace may be left out: `dungeon`) |
| `/ctcdungeons list` | operators | Runs in progress; for arenas each zone and its state, for room runs each room (type, template, place, zone, doors, state) |
| `/ctcdungeons abort <slot>` | operators | End a run and send its players home |
| `/ctcdungeons gate <pos> [dungeon\|cost\|uses\|cooldown\|reset ...]` | operators | Show or change a dungeon gate's settings |
| `/ctcdungeons selftest <dungeon>` | operators | Generate a run without players and check it end to end (see [Testing](#testing)) |

## Configuration

`config/ctcdungeons-common.toml`:

| Key | Default | Meaning |
| --- | --- | --- |
| `maxRuns` | 16 | Runs at the same time |
| `maxPartySize` | 4 | Players in one run; a dungeon's `max_players` can lower it |
| `partyRadius` | 6 | Players this close (plus 2 blocks) to a gate are invited |
| `maxMobsPerRun` | 40 | Rooms stop spawning mobs while a run has this many alive |
| `exitDelaySeconds` | 30 | Time to loot after the boss dies |
| `startCooldownSeconds` | 30 | Time a player must wait between starting two runs |

Balance and content are datapack files, so a pack can change them with a datapack or KubeJS:

| Path | Content |
| --- | --- |
| `data/<ns>/ctcdungeons/tier/*.json` | One file per dungeon; the file id names it (`ctcdungeons:dungeon`). `tier` is its difficulty number (rooms with a higher `min_tier` stay out), plus `name` (text or `{"translate": ...}`), `advancement`, and: room count, time limit, mob pool and multipliers, boss pool (optional `scale`), ore pool, loot tables, room mix, `dimension` (default `ctcdungeons:dungeon`), `arena` for an arena tier (see below), and `briefing` for the entry screen: `description` (text), `objectives` (extra lines) and `rewards` (`[{"id": ..., "count": ..., "components": {...}}]`, components optional, as in `/give`: shown on the entry screen and given to every player in the run when the boss dies, on top of what the loot tables drop). Room dungeons also take `max_players`, `party_scaling`, `zones` and `elite` (see below); a boss may have a `name` and `minions` |
| `data/<ns>/ctcdungeons/room/**/*.json` | The room pool: `type` (`start`, `combat`, `ore`, `treasure`, `boss`), `template`, `weight`, `min_tier`, `zones` (names of the zones the room may appear in; none for any) |
| `data/<ns>/structure/room/**/*.nbt` | Room templates |
| `data/<ns>/loot_table/chests/*.json`, `loot_table/boss/*.json`, `loot_table/entities/dungeon_elite.json` | Loot. `chests/silent_gear_tools.json` (written by `tools/make_silent_gear_loot.py`) gives one ready-made Silent Gear tool: sword, pickaxe, shovel, hammer, mattock or axe, wooden rod, head from wood up to diamond. It loads only with Silent Gear installed; `chests/test_complex.json` lists it as one more entry of its pool (weight 10, a tool in about one chest in four). `boss/silent_gear.json` gives one piece of Silent Gear gear (a third each tools, armour, weapons, better materials on average; half of it enchanted), and `boss/test_complex.json` drops one such piece in every share. The tables add no affixes: with Apotheosis installed, its own `affix_conversion` loot modifier gives any affixable loot item a 35% chance of them, Silent Gear included |

An `arena` object turns a tier into an arena; every field is optional: `asteroid_density`, `min_radius`,
`max_radius` (small asteroids, one per 32-block cell at most), `big_chance`, `big_min_radius`, `big_max_radius` (big
ones, per 128-block cell), `ore_chance`, `shell` and `core` (asteroid blocks), `zones`, `zone_radius`, `zone_mobs`,
`waves`, `boss_unlock`, `boss_radius`. Zones and waves take their mobs from the tier's `mobs`, zone chests use its
`treasure_loot`, asteroid ore its `ores`.

Fields of a room dungeon, all optional:

| Field | Content |
| --- | --- |
| `max_players` | Most players in one run |
| `party_scaling` | Added to the multipliers for every player past the first: `health`, `damage` (mobs and elites), `boss_health`, `boss_damage` |
| `zones` | Depth zones, from the start outwards. The rooms nearest the start get the first, the farthest and the boss room the last. Each: `name`, `mobs_per_room`, `mobs`, `ores`, `common_loot`, `treasure_loot` (each falls back to the dungeon's own), `tunnel` (`stone`, `cooling`, `assembly`, `ignition`: the look of tunnels and closed doors), `label` (shown when the party enters the zone) |
| `elite` | The elite every combat room adds to its last wave, in place of one mob: `health_multiplier` (3), `damage_multiplier` (1.5), `scale` (1.2), `loot` (a loot table) |

The files under [src/main/resources/data/ctcdungeons](src/main/resources/data/ctcdungeons) are the defaults. Ore and mob ids of mods that are not installed are skipped.

## How it works

- **Dungeon dimension.** Runs take place in the void dimension of this mod, `ctcdungeons:dungeon`. Each run owns a *slot*: a 512 x 512 block square, exactly one region file. Slots lie on a grid, 1024 blocks apart, so the regions between them stay empty and parties never see or load each other. A player who gets outside their slot is put back at the start.
- **Kept out of reach.** At server start the mod adds every dungeon dimension to Ad Astra's `disabledPlanets` (rockets and the ctcships ship cannot pick it), and any travel into a dungeon dimension that a run did not start is cancelled (operators excepted). Run mobs are exempt from Ad Astra's air and temperature damage, and its Lunarian trader is kept out.
- **Arenas.** An arena run plans its zones, boss zone and spawn platform when it starts. Asteroids are not planned: each chunk computes them from the run seed, so neighbouring chunks always agree, in any order and on any thread. Every second the run sends next waves, marks cleared zones, puts mobs that strayed or fell back in their zone, and points idle mobs at the nearest player.
- **Layout.** A slot is a 9 x 9 grid of 48-block cells. A run is a random tree of rooms grown from the centre cell; the boss room is the dead end farthest from the start. A room's zone follows from how many rooms lie between it and the start. The layout is fixed when the run starts and saved with it.
- **Rooms.** Every second a run looks at the rooms the party has woken: it sends second waves, closes the doorways of combat rooms with bars while a player is inside, and opens rooms whose mobs are dead. A room's mobs carry its cell on them, so this survives a restart.
- **Lazy generation.** Nothing is built up front. The chunk generator looks up the run of a chunk's slot and places only the part of the room template and tunnels inside that chunk. Rooms nobody walks to never generate.
- **Main thread.** Run logic ticks on the server thread like any other dimension. Mob counts are capped per room and per run, and mobs only spawn when a player enters a room.
- **Cleanup.** A finished run's slot is not reused until the next server start. At startup, before the dimension loads, the region files of all slots without a saved run are deleted. A server session can start 4096 runs; fewer if a world border is set, because the dungeon dimension shares the overworld's border and only slots inside it are used.

The source layout follows this: `world/` (slot geometry, layouts, chunk generator, arena builder and generator), `run/` (run state, manager, events, commands), `data/` (tier, arena and room definitions), `compat/` (Ad Astra hooks).

The launch site starts the test complex with the same time limit, loot tables and progression.

## Building rooms

The test complex uses 20 templates drawn in `tools/rooms_sublevel.py`. To rebuild them with Python and no external dependencies:

```bash
python tools/make_dungeon_rooms.py
```

[tools/dungeon_room.py](tools/dungeon_room.py) is the builder (blocks, markers, checks). The script checks every
room (doorways free, mobs can stand on their markers, the markers a room type needs) and writes the templates and the
room definitions. Rooms use decoration only: vanilla blocks, Create Deco and the rusty blocks, never a Create machine.

A room can also be built by hand:

1. In a creative world, build the room as a closed box:
   - at most 46 x 46 blocks, with even width and depth of at least 8, and at least 6 blocks high;
   - the bottom layer of the template is the floor, the top layer the ceiling, the walls are on the outline;
   - any blocks will do: the run wraps the room in dungeon stone, one block outside the template. (A room wider than
     46 blocks has no space for that skin, so its own outline must be dungeon stone.)
2. Leave the middle 4 blocks of every wall, and the space in front of them, free of decoration, 4 blocks up from the
   floor. The generator cuts a doorway there on each side that has a tunnel. Rooms are not rotated.
3. Place markers: a **structure block in Data mode** whose metadata is one of the following. Markers never appear in the dungeon.

   | Metadata | Becomes |
   | --- | --- |
   | `spawn` | Where players arrive (start rooms) |
   | `exit` | A Dungeon Exit: at once in a start room, after the boss dies in a boss room |
   | `mob` | A possible mob position; a room wants about as many as its zone's `mobs_per_room` |
   | `boss` | The boss position (boss rooms) |
   | `chest`, `chest <north\|east\|south\|west>` | A chest with the zone's common loot, facing that way |
   | `treasure`, `treasure <direction>` | A chest with the zone's treasure loot, locked until the room's mobs are dead |
   | `ore` | A random ore of the zone |

4. Save it with a structure block in Save mode, copy the `.nbt` from `<world>/generated/<ns>/structures/` to `data/<ns>/structure/room/`, and add a `ctcdungeons/room/<name>.json` for it.
5. Preview with `/place template <ns>:room/<name>`, and check the whole pool with `/ctcdungeons selftest <dungeon>`.

## Building

Java 21 is required (the Gradle toolchain downloads it if needed).

```bash
./gradlew build            # jar in build/libs/
./gradlew runClient        # dev client
./gradlew runServer        # dev server
./gradlew installToPack    # copy the jar into ../../modpack/mods/ (then run `packwiz refresh` there)
```

## Testing

`/ctcdungeons selftest <dungeon>` starts a run without players, generates every room, and checks: every room and tunnel generated, the start room has an exit, chests carry loot tables, ore rooms contain ores, the doors of a combat room close, are protected and open again, mobs spawn, the boss spawns, and killing it completes the run, drops loot and opens the exit. The result is printed to the command source and the log. For an arena tier it checks the spawn platform and its exit, every zone asteroid with its chest and ores, the waves, and the boss kill.

For a dev server driven from a script, put this into `run/server.properties` and use [tools/rcon.py](tools/rcon.py):

```properties
enable-rcon=true
rcon.port=25591
rcon.password=devtest
```

```bash
python tools/rcon.py "ctcdungeons selftest dungeon"
```

## License

All rights reserved. The dungeon system is our own design and code; it was inspired by how Vault Hunters structures its vaults, and contains no code or assets from it.
