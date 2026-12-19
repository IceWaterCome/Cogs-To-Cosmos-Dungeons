#!/usr/bin/env python3
"""Generates the rooms of the dungeon under the launch site (ctcdungeons:dungeon).

Run from the repository root:  python tools/make_dungeon_rooms.py

Writes every room template to data/ctcdungeons/structure/room/<zone>/<name>.nbt and its definition to
data/ctcdungeons/ctcdungeons/room/<zone>/<name>.json, without touching unrelated templates. The rooms of the three
zones (cooling, assembly, ignition) are drawn in rooms_sublevel.py with the builder in dungeon_room.py.
"""

import rooms_sublevel


def main():
    for room in rooms_sublevel.rooms():
        room.save(room.style.zone)


if __name__ == "__main__":
    main()
