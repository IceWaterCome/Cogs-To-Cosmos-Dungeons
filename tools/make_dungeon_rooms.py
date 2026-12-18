#!/usr/bin/env python3
"""Generates the rooms of the dungeon under the launch site (ctcdungeons:dungeon).

Run from the repository root:  python tools/make_dungeon_rooms.py

Writes every room template to data/ctcdungeons/structure/room/<zone>/<name>.nbt and its definition to
data/ctcdungeons/ctcdungeons/room/<zone>/<name>.json, without touching unrelated templates. The rooms of each zone
are drawn in rooms_<zone>.py with the builder in dungeon_room.py.
"""

import rooms_foundry
import rooms_lab
import rooms_mine
import rooms_sublevel

ZONES = (("mine", rooms_mine), ("foundry", rooms_foundry), ("lab", rooms_lab))


def main():
    for zone, module in ZONES:
        print(zone)
        for room in module.rooms():
            room.save(zone)
    for room in rooms_sublevel.rooms():
        room.save(room.style.zone)


if __name__ == "__main__":
    main()
