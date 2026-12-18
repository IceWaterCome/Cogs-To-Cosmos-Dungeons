package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.data.RoomDef;
import com.cogstocosmos.dungeons.data.RoomType;
import com.cogstocosmos.dungeons.data.TierDef;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.Vec3i;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;

/**
 * Builds the map of a run: a random tree of rooms on the cell grid, grown from the start room in the centre.
 * The boss room is the dead end farthest from the start; the other rooms are combat, ore or treasure rooms.
 *
 * <p>A dungeon with zones splits the run by depth: the rooms nearest the start belong to the first zone, the farthest
 * (and always the boss room) to the last, and every room is drawn from the rooms of its zone.
 */
public final class LayoutBuilder {
    private static final int[] DX = {0, 1, 0, -1};
    private static final int[] DZ = {-1, 0, 1, 0};
    private static final int[] BIT = {RunLayout.NORTH, RunLayout.EAST, RunLayout.SOUTH, RunLayout.WEST};
    private static final int[] OPPOSITE = {RunLayout.SOUTH, RunLayout.WEST, RunLayout.NORTH, RunLayout.EAST};

    private LayoutBuilder() {
    }

    private static final class Node {
        final int x;
        final int z;
        final int depth;
        int links;

        Node(int x, int z, int depth) {
            this.x = x;
            this.z = z;
            this.depth = depth;
        }
    }

    /** Returns the layout, or null when the room pool has no usable room for some needed type. */
    public static RunLayout build(int slot, ResourceLocation id, TierDef tier, long seed, ResourceKey<Level> dimension,
                                  StructureTemplateManager templates) {
        RandomSource random = RandomSource.create(seed);
        int grid = Slots.GRID;
        Node[] taken = new Node[grid * grid];
        List<Node> nodes = new ArrayList<>();
        Node start = new Node(grid / 2, grid / 2, 0);
        taken[start.z * grid + start.x] = start;
        nodes.add(start);

        int wanted = Math.min(tier.rooms(), grid * grid);
        int attempts = 0;
        while (nodes.size() < wanted && attempts++ < 10000) {
            // Mostly extend the newest room, which gives long paths with a few side branches
            Node base = random.nextFloat() < 0.6F ? nodes.get(nodes.size() - 1) : nodes.get(random.nextInt(nodes.size()));
            int direction = random.nextInt(4);
            int x = base.x + DX[direction];
            int z = base.z + DZ[direction];
            if (x < 0 || z < 0 || x >= grid || z >= grid || taken[z * grid + x] != null) {
                continue;
            }
            Node node = new Node(x, z, base.depth + 1);
            base.links |= BIT[direction];
            node.links |= OPPOSITE[direction];
            taken[z * grid + x] = node;
            nodes.add(node);
        }

        Node boss = null;
        for (Node node : nodes) {
            if (node != start && Integer.bitCount(node.links) == 1 && (boss == null || node.depth > boss.depth)) {
                boss = node;
            }
        }

        int zones = tier.zoneCount();
        int bossDepth = boss != null ? boss.depth : 0;
        List<RoomType> mix = mix(tier, nodes.size() - (boss == null ? 1 : 2), random);
        java.util.Set<ResourceLocation> used = new java.util.HashSet<>();
        List<RunLayout.Cell> cells = new ArrayList<>();
        for (Node node : nodes) {
            RoomType type = node == start ? RoomType.START : node == boss ? RoomType.BOSS
                    : mix.isEmpty() ? RoomType.COMBAT : mix.remove(mix.size() - 1);
            int zone = node == boss ? zones - 1 : Math.min(zones - 1, node.depth * zones / (bossDepth + 1));
            String zoneName = tier.zone(zone) == null ? null : tier.zone(zone).name();
            RoomDef room = pickRoom(type, tier.tier(), zoneName, used, random);
            if (room == null && type != RoomType.START && type != RoomType.BOSS) {
                type = RoomType.COMBAT;
                room = pickRoom(type, tier.tier(), zoneName, used, random);
            }
            if (room != null) {
                used.add(room.template());
            }
            Optional<RoomTemplates.Info> info = room == null ? Optional.empty() : RoomTemplates.get(templates, room.template());
            if (info.isEmpty()) {
                if (room != null) {
                    CtcDungeons.LOGGER.error("Dungeon room template {} is missing", room.template());
                }
                return null;
            }
            Vec3i size = info.get().size();
            if (size.getX() > Slots.CELL || size.getZ() > Slots.CELL) {
                CtcDungeons.LOGGER.error("Dungeon room template {} is larger than a cell", room.template());
                return null;
            }
            cells.add(new RunLayout.Cell(node.x, node.z, type, room.template(), size, node.links, node.depth, zone));
        }
        return new RunLayout(slot, id, tier.tier(), seed, dimension, cells, null);
    }

    /**
     * The types of the rooms between start and boss, in random order: combat, ore and treasure rooms in the
     * proportion of the dungeon's weights, so that every run has its share of each.
     */
    private static List<RoomType> mix(TierDef tier, int count, RandomSource random) {
        RoomType[] types = {RoomType.COMBAT, RoomType.ORE, RoomType.TREASURE};
        int[] weights = {tier.combatWeight(), tier.oreWeight(), tier.treasureWeight()};
        int total = weights[0] + weights[1] + weights[2];
        List<RoomType> mix = new ArrayList<>();
        if (total > 0) {
            for (int i = 0; i < 3; i++) {
                for (int n = count * weights[i] / total; n > 0; n--) {
                    mix.add(types[i]);
                }
            }
        }
        while (mix.size() < count) {
            mix.add(total > 0 ? pickType(tier, random) : RoomType.COMBAT);
        }
        for (int i = mix.size() - 1; i > 0; i--) {
            int j = random.nextInt(i + 1);
            RoomType swap = mix.get(i);
            mix.set(i, mix.get(j));
            mix.set(j, swap);
        }
        return mix;
    }

    private static RoomType pickType(TierDef tier, RandomSource random) {
        int total = tier.combatWeight() + tier.oreWeight() + tier.treasureWeight();
        if (total <= 0) {
            return RoomType.COMBAT;
        }
        int roll = random.nextInt(total);
        if (roll < tier.combatWeight()) {
            return RoomType.COMBAT;
        }
        return roll < tier.combatWeight() + tier.oreWeight() ? RoomType.ORE : RoomType.TREASURE;
    }

    /**
     * A room of the type for the zone, one the run does not have yet if possible; when the zone has none of that
     * type, one of any zone.
     */
    private static RoomDef pickRoom(RoomType type, int tier, String zone, java.util.Set<ResourceLocation> used,
                                    RandomSource random) {
        List<RoomDef> pool = DungeonData.rooms(type, tier, zone);
        if (pool.isEmpty() && zone != null) {
            pool = DungeonData.rooms(type, tier, null);
        }
        // A room the run does not have yet, while there is one
        List<RoomDef> fresh = pool.stream().filter(room -> !used.contains(room.template())).toList();
        if (!fresh.isEmpty()) {
            pool = fresh;
        }
        int total = 0;
        for (RoomDef room : pool) {
            total += room.weight();
        }
        if (total <= 0) {
            return null;
        }
        int roll = random.nextInt(total);
        for (RoomDef room : pool) {
            roll -= room.weight();
            if (roll < 0) {
                return room;
            }
        }
        return null;
    }
}
