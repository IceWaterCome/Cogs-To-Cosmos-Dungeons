#!/usr/bin/env python3
"""Writes the data files of the Meteor Crater dungeon (ctcdungeons:meteor_crater) and its surface structure.

Run from the repository root:  python tools/make_crater_data.py

Writes the tier, the advancement, the chest, treasure and boss loot tables, and the worldgen structure, structure set
and biome tag of the crater on the Moon. The rooms come from tools/rooms_crater.py.
"""
import json
import os

from make_placeholder_assets import ROOT

DATA = os.path.join(ROOT, "data", "ctcdungeons")
NAME = "meteor_crater"


def write(path, value):
    path = os.path.join(DATA, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as out:
        json.dump(value, out, indent=2, ensure_ascii=False)
        out.write("\n")


def weighted(*entries):
    return [{"id": i, "weight": w} for i, w in entries]


def item(name, weight, low=1, high=1, extra=None):
    entry = {"type": "minecraft:item", "name": name, "weight": weight}
    functions = []
    if high > 1:
        functions.append({"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": low,
                                                                       "max": high}})
    functions += extra or []
    if functions:
        entry["functions"] = functions
    return entry


def pool(low, high, entries):
    return {"rolls": {"type": "minecraft:uniform", "min": low, "max": high}, "entries": entries}


ENCHANTED_BOOK = {"type": "minecraft:item", "name": "minecraft:book", "functions": [
    {"function": "minecraft:enchant_with_levels", "levels": {"type": "minecraft:uniform", "min": 20, "max": 30},
     "options": "#minecraft:in_enchanting_table"}]}


def tier():
    t = lambda key: {"translate": key}
    return {
        "tier": 3,
        "rooms": 14,
        "time_seconds": 1500,
        "mobs_per_room": 10,
        "health_multiplier": 1.5,
        "damage_multiplier": 1.25,
        "name": t("dungeon.ctcdungeons.meteor_crater"),
        "dimension": "ctcdungeons:moon",
        "max_players": 3,
        "party_scaling": {"health": 0.5, "damage": 0.15, "boss_health": 0.75, "boss_damage": 0.15},
        "elite": {"health_multiplier": 3.0, "damage_multiplier": 1.5, "scale": 1.25,
                  "loot": "ctcdungeons:entities/dungeon_elite"},
        "zones": [
            {"name": "crater_fracture", "label": t("dungeon.ctcdungeons.zone.crater_fracture"),
             "tunnel": "crater_fracture", "mobs_per_room": 8,
             "mobs": weighted(("ad_astra:corrupted_lunarian", 3), ("ad_astra:star_crawler", 2), ("minecraft:husk", 2)),
             "ores": weighted(("ad_astra:moon_iron_ore", 10), ("ad_astra:moon_desh_ore", 6),
                              ("ad_astra:moon_ice_shard_ore", 3), ("ae2:quartz_block", 4),
                              ("ae2:damaged_budding_quartz", 1))},
            {"name": "crater_geode", "label": t("dungeon.ctcdungeons.zone.crater_geode"),
             "tunnel": "crater_geode", "mobs_per_room": 10,
             "mobs": weighted(("ad_astra:star_crawler", 3), ("ad_astra:corrupted_lunarian", 2),
                              ("minecraft:skeleton", 2)),
             "ores": weighted(("ae2:quartz_block", 10), ("ae2:damaged_budding_quartz", 4),
                              ("ae2:chipped_budding_quartz", 2), ("ae2:flawed_budding_quartz", 1),
                              ("ad_astra:moon_desh_ore", 2))},
            {"name": "crater_core", "label": t("dungeon.ctcdungeons.zone.crater_core"),
             "tunnel": "crater_core", "mobs_per_room": 12,
             "mobs": weighted(("ad_astra:corrupted_lunarian", 3), ("ad_astra:star_crawler", 3),
                              ("minecraft:skeleton", 2)),
             "ores": weighted(("ae2:sky_stone_block", 10), ("ae2:quartz_block", 4), ("ae2:fluix_block", 2),
                              ("ae2:chipped_budding_quartz", 2), ("ae2:flawed_budding_quartz", 1),
                              ("ad_astra:moon_desh_ore", 3))},
        ],
        "mobs": weighted(("ad_astra:corrupted_lunarian", 1)),
        "bosses": [{"entity": "ctcdungeons:certus_colossus", "health": 480, "damage_multiplier": 1.0, "weight": 1,
                    "minions": 4, "name": t("entity.ctcdungeons.certus_colossus")}],
        "ores": weighted(("ae2:quartz_block", 1)),
        "common_loot": f"ctcdungeons:chests/{NAME}",
        "treasure_loot": f"ctcdungeons:chests/{NAME}_treasure",
        "boss_loot": f"ctcdungeons:boss/{NAME}",
        "combat_weight": 6,
        "ore_weight": 2,
        "treasure_weight": 2,
        "advancement": f"ctcdungeons:dungeons/{NAME}",
        "briefing": {
            "description": t(f"dungeon.ctcdungeons.{NAME}.description"),
            "objectives": [t("screen.ctcdungeons.objective.loot"), t("screen.ctcdungeons.objective.suit"),
                           t("screen.ctcdungeons.objective.lockdown"), t("screen.ctcdungeons.objective.crater_pylons")],
            "rewards": [{"id": f"ae2:{press}_press", "count": 1}
                        for press in ("calculation_processor", "engineering_processor", "logic_processor", "silicon")],
        },
    }


def chest():
    """Every room chest: AE2 starting materials, Moon metals, and the Silent Gear tools of the test complex."""
    return {"type": "minecraft:chest", "pools": [pool(3, 5, [
        item("ae2:certus_quartz_crystal", 16, 2, 6),
        item("ae2:charged_certus_quartz_crystal", 6, 1, 2),
        item("ae2:certus_quartz_dust", 10, 2, 5),
        item("ae2:fluix_crystal", 6, 1, 3),
        item("ae2:fluix_dust", 5, 1, 4),
        item("ae2:sky_dust", 6, 2, 5),
        item("ae2:silicon", 8, 1, 4),
        item("ae2:quartz_glass", 4, 2, 6),
        item("ae2:sky_stone_block", 6, 2, 8),
        item("ad_astra:steel_ingot", 8, 1, 4),
        item("ad_astra:desh_nugget", 6, 2, 6),
        item("ad_astra:desh_ingot", 3, 1, 2),
        item("ad_astra:ice_shard", 5, 1, 3),
        item("ad_astra:cheese", 4, 1, 3),
        item("minecraft:redstone", 8, 3, 8),
        item("minecraft:gold_ingot", 5, 1, 3),
        item("minecraft:iron_ingot", 8, 2, 5),
        item("minecraft:glowstone_dust", 4, 2, 6),
        item("minecraft:ender_pearl", 3, 1, 2),
        {"type": "minecraft:loot_table", "value": "ctcdungeons:chests/silent_gear_tools", "weight": 8},
    ])]}


def treasure():
    """Locked treasure chests: more and rarer, with the odd budding quartz to start a certus farm."""
    return {"type": "minecraft:chest", "pools": [
        pool(4, 6, [
            item("ae2:certus_quartz_crystal", 12, 4, 10),
            item("ae2:charged_certus_quartz_crystal", 8, 2, 4),
            item("ae2:fluix_crystal", 8, 2, 5),
            item("ae2:fluix_pearl", 3, 1, 1),
            item("ae2:silicon", 8, 2, 6),
            item("ae2:sky_stone_block", 6, 4, 12),
            item("ad_astra:desh_ingot", 6, 1, 3),
            item("ad_astra:steel_ingot", 6, 2, 5),
            item("minecraft:diamond", 4, 1, 2),
            item("minecraft:emerald", 5, 2, 5),
            item("minecraft:golden_apple", 3, 1, 1),
        ]),
        pool(0, 1, [
            item("ae2:damaged_budding_quartz", 6),
            item("ae2:chipped_budding_quartz", 3),
            item("ae2:flawed_budding_quartz", 1),
        ]),
    ]}


def boss():
    """What the Colossus drops on top of the four presses every member gets."""
    return {"type": "minecraft:chest", "pools": [
        pool(4, 6, [
            item("ae2:certus_quartz_crystal", 10, 8, 16),
            item("ae2:charged_certus_quartz_crystal", 8, 4, 8),
            item("ae2:fluix_crystal", 8, 4, 8),
            item("ae2:sky_stone_block", 6, 8, 16),
            item("minecraft:diamond", 8, 3, 6),
            item("minecraft:emerald", 6, 4, 10),
            item("minecraft:netherite_scrap", 3, 1, 2),
            item("minecraft:enchanted_golden_apple", 1),
        ]),
        {"rolls": 1, "entries": [item("ae2:flawed_budding_quartz", 1)]},
        {"rolls": {"type": "minecraft:uniform", "min": 1, "max": 2}, "entries": [ENCHANTED_BOOK]},
        {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": "ctcdungeons:boss/silent_gear"}]},
    ]}


def worldgen():
    write(f"worldgen/structure/{NAME}.json", {
        "type": "ctcdungeons:crater",
        "biomes": f"#ctcdungeons:has_structure/{NAME}",
        "step": "surface_structures",
        "spawn_overrides": {},
        "terrain_adaptation": "none",
        "dungeon": f"ctcdungeons:{NAME}",
        "radius": 30,
    })
    write(f"worldgen/structure_set/{NAME}.json", {
        "structures": [{"structure": f"ctcdungeons:{NAME}", "weight": 1}],
        "placement": {"type": "minecraft:random_spread", "salt": 731904265, "spacing": 28, "separation": 10},
    })
    write(f"tags/worldgen/biome/has_structure/{NAME}.json", {"values": ["ad_astra:lunar_wastelands"]})


def main():
    write(f"ctcdungeons/tier/{NAME}.json", tier())
    write(f"advancement/dungeons/{NAME}.json", {"criteria": {"cleared": {"trigger": "minecraft:impossible"}}})
    write(f"loot_table/chests/{NAME}.json", chest())
    write(f"loot_table/chests/{NAME}_treasure.json", treasure())
    write(f"loot_table/boss/{NAME}.json", boss())
    worldgen()


if __name__ == "__main__":
    main()
