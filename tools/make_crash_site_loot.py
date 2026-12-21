#!/usr/bin/env python3
"""Writes the loot tables of the Moon crash site dungeon (ctcdungeons:crash_site).

Run from the repository root:  python tools/make_crash_site_loot.py

- chests/crash_site.json: every chest of the wreck (common and treasure): ship salvage of the brass age of Create and
  Ad Astra metals, plus the Silent Gear tools of chests/silent_gear_tools (that table needs Silent Gear).
- boss/crash_site.json: the Wreck Warden's share per player: gems, desh and steel, enchanted books, one Silent Gear
  piece (boss/silent_gear). The ship blueprint is not here: it is the tier's briefing reward.
"""
import json
import os

from make_placeholder_assets import ROOT

LOOT = os.path.join(ROOT, "data", "ctcdungeons", "loot_table")


def item(name, weight, low=1, high=1):
    entry = {"type": "minecraft:item", "name": name, "weight": weight}
    if high > 1:
        entry["functions"] = [{"function": "minecraft:set_count",
                               "count": {"type": "minecraft:uniform", "min": low, "max": high}}]
    return entry


def table(name, weight):
    return {"type": "minecraft:loot_table", "value": name, "weight": weight}


def books(low, high):
    return {"rolls": {"type": "minecraft:uniform", "min": low, "max": high}, "entries": [{
        "type": "minecraft:item", "name": "minecraft:book", "functions": [{
            "function": "minecraft:enchant_with_levels",
            "levels": {"type": "minecraft:uniform", "min": 20, "max": 30},
            "options": "#minecraft:in_enchanting_table"}]}]}


CHEST = [
    item("create:brass_ingot", 10, 2, 6),
    item("create:brass_sheet", 8, 2, 5),
    item("create:brass_nugget", 6, 4, 10),
    item("create:electron_tube", 6, 1, 3),
    item("create:precision_mechanism", 2),
    item("create:rose_quartz", 5, 2, 4),
    item("create:polished_rose_quartz", 4, 1, 3),
    item("create:andesite_alloy", 8, 4, 10),
    item("create:iron_sheet", 7, 2, 6),
    item("create:sturdy_sheet", 3, 1, 2),
    item("create:propeller", 3),
    item("create:whisk", 2),
    item("create:experience_nugget", 6, 4, 10),
    item("ad_astra:steel_nugget", 8, 3, 8),
    item("ad_astra:steel_ingot", 4, 1, 3),
    item("ad_astra:desh_nugget", 6, 2, 6),
    item("ad_astra:desh_ingot", 3, 1, 2),
    item("ad_astra:iron_plate", 6, 2, 5),
    item("ad_astra:iron_rod", 4, 2, 4),
    item("ad_astra:cheese", 6, 2, 5),
    item("minecraft:cooked_beef", 6, 2, 5),
    item("minecraft:golden_carrot", 4, 2, 4),
    item("minecraft:gold_ingot", 5, 1, 4),
    item("minecraft:redstone", 6, 4, 10),
    item("minecraft:diamond", 2, 1, 2),
    table("ctcdungeons:chests/silent_gear_tools", 10),
]

BOSS = {
    "type": "minecraft:chest",
    "pools": [
        {"rolls": {"type": "minecraft:uniform", "min": 4, "max": 6}, "entries": [
            item("minecraft:diamond", 10, 4, 8),
            item("ad_astra:desh_ingot", 10, 4, 8),
            item("ad_astra:steel_ingot", 8, 4, 8),
            item("create:precision_mechanism", 6, 1, 3),
            item("minecraft:emerald", 6, 6, 12),
            item("minecraft:netherite_scrap", 4, 1, 2),
            item("minecraft:enchanted_golden_apple", 2),
        ]},
        books(1, 2),
        {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": "ctcdungeons:boss/silent_gear"}]},
    ],
}


def write(path, data):
    path = os.path.join(LOOT, path)
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, indent=2)
        out.write("\n")
    print("wrote", os.path.relpath(path, ROOT))


def main():
    write("chests/crash_site.json", {"type": "minecraft:chest", "pools": [
        {"rolls": {"type": "minecraft:uniform", "min": 4, "max": 6}, "entries": CHEST}]})
    write("boss/crash_site.json", BOSS)


if __name__ == "__main__":
    main()
