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

        List<RunLayout.Cell> cells = new ArrayList<>();
        for (Node node : nodes) {
            RoomType type = node == start ? RoomType.START : node == boss ? RoomType.BOSS : pickType(tier, random);
            RoomDef room = pickRoom(type, tier.tier(), random);
            if (room == null && type != RoomType.START && type != RoomType.BOSS) {
                type = RoomType.COMBAT;
                room = pickRoom(type, tier.tier(), random);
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
            cells.add(new RunLayout.Cell(node.x, node.z, type, room.template(), size, node.links, node.depth));
        }
        return new RunLayout(slot, id, tier.tier(), seed, dimension, cells, null);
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

    private static RoomDef pickRoom(RoomType type, int tier, RandomSource random) {
        List<RoomDef> pool = DungeonData.rooms(type, tier);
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
