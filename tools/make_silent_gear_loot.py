"""Writes the Silent Gear loot tables: ready-made Silent Gear gear for dungeon chests and bosses.

Silent Gear's own `silentgear:set_parts` loot function builds each item from its parts, the same data a crafted item
carries. Head materials go from wood up to diamond, nothing above. Tools and weapons have a wooden rod.

- loot_table/chests/silent_gear_tools.json: one tool (sword, pickaxe, shovel, hammer, mattock or axe); lower
  materials are more common.
- loot_table/boss/silent_gear.json: one piece of gear: a tool, a piece of armour or a weapon (sword, katana,
  machete, dagger or spear), a third each, with better materials on average than the chests. Half of the weapons and half of the
  armour are enchanted (`enchant_with_levels`).

No affixes are added here: with Apotheosis installed, its own `affix_conversion` loot modifier already gives any
affixable loot item a chance of affixes.

Each table only loads when Silent Gear is installed (`neoforge:conditions`); without it a reference to it finds no
table and adds nothing. Run: python tools/make_silent_gear_loot.py
"""
import json
import os

from make_placeholder_assets import ROOT

LOOT = os.path.join(ROOT, "data", "ctcdungeons", "loot_table")

# head material -> the item it is made from
MATERIAL_ITEMS = {
    "silentgear:wood/oak": "minecraft:oak_planks",
    "silentgear:stone": "minecraft:cobblestone",
    "silentgear:flint": "minecraft:flint",
    "silentgear:copper": "minecraft:copper_ingot",
    "silentgear:iron": "minecraft:iron_ingot",
    "silentgear:gold": "minecraft:gold_ingot",
    "silentgear:diamond": "minecraft:diamond",
}
# material weights: chests favour the low end, bosses the middle and top
CHEST_WEIGHTS = {"wood/oak": 10, "stone": 10, "flint": 8, "copper": 8, "iron": 6, "gold": 3, "diamond": 1}
BOSS_WEIGHTS = {"wood/oak": 2, "stone": 3, "flint": 4, "copper": 6, "iron": 8, "gold": 4, "diamond": 3}

# item -> its main part (tools and weapons also get a rod)
TOOLS = {"pickaxe": "pickaxe_head", "shovel": "shovel_head", "hammer": "hammer_head", "mattock": "mattock_head",
         "axe": "axe_head"}
WEAPONS = {"sword": "sword_blade", "katana": "katana_blade", "machete": "machete_blade", "dagger": "dagger_blade",
           "spear": "spear_tip"}
ARMOR = {"helmet": "helmet_plates", "chestplate": "chestplate_plates", "leggings": "legging_plates",
         "boots": "boot_plates"}
# A rod made from sticks, as when it is crafted (wood's rod substitute is the stick).
ROD = {"material": "silentgear:wood", "item": {"id": "minecraft:stick", "count": 1}}

ENCHANT_CHANCE = 0.5  # weapons and armour from bosses


def part(part_id, material):
    return {
        "part": f"silentgear:{part_id}",
        "item": {"id": f"silentgear:{part_id}", "count": 1, "components": {"silentgear:material_list": [material]}},
    }


def gear_entries(items, weights, with_rod, extra_functions=(), item_weight=1):
    """One entry per item and material; weight = material weight x item_weight."""
    for item, main_part in items.items():
        for name, weight in weights.items():
            material = f"silentgear:{name}"
            parts = [part(main_part, {"material": material, "item": {"id": MATERIAL_ITEMS[material], "count": 1}})]
            if with_rod:
                parts.append(part("rod", ROD))
            yield {
                "type": "minecraft:item",
                "name": f"silentgear:{item}",
                "weight": weight * item_weight,
                "functions": [{"function": "silentgear:set_parts", "parts": parts}, *extra_functions],
            }


def chance(p):
    return [{"condition": "minecraft:random_chance", "chance": p}]


def mods_loaded(*mods):
    return [{"type": "neoforge:mod_loaded", "modid": m} for m in mods]


def write(rel, table):
    path = os.path.join(LOOT, rel)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(table, f, indent=2)
        f.write("\n")
    entries = sum(len(p["entries"]) for p in table["pools"])
    print(f"wrote {rel}: {entries} entries")


def main():
    write("chests/silent_gear_tools.json", {
        "neoforge:conditions": mods_loaded("silentgear"),
        "type": "minecraft:chest",
        "pools": [{"rolls": 1, "entries": list(gear_entries({"sword": "sword_blade", **TOOLS}, CHEST_WEIGHTS, True))}],
    })

    # Same pool as the boss's enchanted books: enchanting-table enchantments only, no treasure or curses.
    enchant = ({"function": "minecraft:enchant_with_levels", "levels": {"type": "minecraft:uniform", "min": 15, "max": 30},
                "options": "#minecraft:in_enchanting_table", "conditions": chance(ENCHANT_CHANCE)},)
    # A third each for tools, armour and weapons: each group's entries add up to the same total weight
    # (5 tools x 4 = 4 armour pieces x 5 = 5 weapons x 4).
    write("boss/silent_gear.json", {
        "neoforge:conditions": mods_loaded("silentgear"),
        "type": "minecraft:entity",
        "pools": [{"rolls": 1, "entries": [
            *gear_entries(TOOLS, BOSS_WEIGHTS, True, item_weight=len(ARMOR)),
            *gear_entries(ARMOR, BOSS_WEIGHTS, False, enchant, item_weight=len(TOOLS)),
            *gear_entries(WEAPONS, BOSS_WEIGHTS, True, enchant, item_weight=len(TOOLS) * len(ARMOR) // len(WEAPONS)),
        ]}],
    })


if __name__ == "__main__":
    main()
