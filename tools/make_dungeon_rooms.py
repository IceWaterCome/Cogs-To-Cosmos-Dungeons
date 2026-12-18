#!/usr/bin/env python3
"""Generates the rooms of the dungeon under the launch site (ctcdungeons:dungeon).

Run from the repository root:  python tools/make_dungeon_rooms.py

Writes every room template to data/ctcdungeons/structure/room/<zone>/<name>.nbt and its definition to
data/ctcdungeons/ctcdungeons/room/<zone>/<name>.json, after removing the ones written before. The rooms of each zone
are drawn in rooms_<zone>.py with the builder in dungeon_room.py.
"""
import os
import shutil

import rooms_foundry
import rooms_lab
import rooms_mine
from dungeon_room import DEFINITIONS, STRUCTURES

ZONES = (("mine", rooms_mine), ("foundry", rooms_foundry), ("lab", rooms_lab))


def main():
    for folder in (STRUCTURES, DEFINITIONS):
        if os.path.isdir(folder):
            shutil.rmtree(folder)
    for zone, module in ZONES:
        print(zone)
        for room in module.rooms():
            room.save(zone)


if __name__ == "__main__":
    main()
