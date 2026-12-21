"""Writes the loot tables of the Selene Nuclear Plant (ctcdungeons:nuclear_plant).

Run from the mod root:  python tools/make_nuclear_plant_loot.py

Chests hold Moon materials, heat-chain parts (blaze rods, quartz, soul sand) and supplies; the boss drop adds the
valuables. The blaze spawner itself is not loot: the tier gives it through briefing.rewards.
"""
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "src", "main", "resources", "data", "ctcdungeons", "loot_table")


def item(name, weight, low=1, high=None):
    entry = {"type": "minecraft:item", "name": name, "weight": weight}
    if high:
        entry["functions"] = [{"function": "minecraft:set_count",
                               "count": {"type": "minecraft:uniform", "min": low, "max": high}}]
    return entry


def pool(rolls, entries):
    roll = rolls if isinstance(rolls, int) else {"type": "minecraft:uniform", "min": rolls[0], "max": rolls[1]}
    return {"rolls": roll, "entries": entries}


def book(low, high):
    return {"type": "minecraft:item", "name": "minecraft:book", "functions": [
        {"function": "minecraft:enchant_with_levels", "levels": {"type": "minecraft:uniform", "min": low, "max": high},
         "options": "#minecraft:in_enchanting_table"}]}


def write(path, pools, kind="minecraft:chest"):
    path = os.path.join(ROOT, path + ".json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        json.dump({"type": kind, "pools": pools}, out, indent=2)
        out.write("\n")
    print("wrote", os.path.relpath(path, ROOT))


SUPPLIES = [
    item("ad_astra:cheese", 8, 2, 5),
    item("minecraft:cooked_beef", 6, 2, 4),
    item("create:experience_nugget", 6, 3, 8),
    item("ad_astra:desh_nugget", 8, 3, 9),
    item("ad_astra:steel_nugget", 6, 3, 9),
    item("minecraft:iron_ingot", 8, 2, 6),
    item("minecraft:gold_ingot", 6, 2, 5),
    item("minecraft:redstone", 8, 4, 12),
    item("minecraft:glowstone_dust", 5, 3, 8),
    item("minecraft:quartz", 6, 3, 8),
    item("minecraft:soul_sand", 4, 2, 6),
    item("create:electron_tube", 3, 1, 3),
    item("minecraft:blaze_powder", 3, 1, 3),
]

write("chests/nuclear_plant", [
    pool((3, 5), SUPPLIES),
    pool(1, [{"type": "minecraft:empty", "weight": 4}, item("ad_astra:desh_ingot", 3, 1, 3),
             item("minecraft:blaze_rod", 2, 1, 2), item("minecraft:diamond", 1)]),
])

write("chests/nuclear_plant_treasure", [
    pool((4, 6), SUPPLIES),
    pool((2, 3), [item("ad_astra:desh_ingot", 8, 2, 5), item("ad_astra:desh_plate", 4, 1, 3),
                  item("minecraft:blaze_rod", 6, 2, 4), item("minecraft:diamond", 4, 1, 3),
                  item("ad_astra:ostrum_nugget", 4, 2, 6), item("minecraft:emerald", 5, 2, 6)]),
    pool(1, [book(15, 30)]),
])

write("boss/nuclear_plant", [
    pool((4, 6), [item("minecraft:diamond", 10, 3, 6), item("ad_astra:ostrum_ingot", 6, 2, 4),
                  item("ad_astra:desh_ingot", 8, 4, 8), item("minecraft:blaze_rod", 8, 4, 8),
                  item("minecraft:netherite_scrap", 3, 1, 2), item("minecraft:enchanted_golden_apple", 2)]),
    pool((1, 2), [book(20, 30)]),
    pool(1, [{"type": "minecraft:loot_table", "value": "ctcdungeons:boss/silent_gear"}]),
])
