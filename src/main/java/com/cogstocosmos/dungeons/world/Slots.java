package com.cogstocosmos.dungeons.world;

import net.minecraft.core.BlockPos;

/**
 * Geometry of the dungeon dimension.
 *
 * <p>Slots lie on a grid of {@link #COLUMNS} columns: slot {@code s} has column {@code s % COLUMNS} and row
 * {@code s / COLUMNS}, and owns the 512 x 512 blocks that start at {@code (column * 1024, row * 1024)}: exactly
 * region file {@code r.(2 * column).(2 * row).mca}. The odd regions between slots stay empty, so players of one run
 * never load chunks of another. Inside a slot, rooms sit on a {@link #GRID} x {@link #GRID} grid of {@link #CELL} block cells.
 * A cell is 3 x 3 chunks and is aligned to chunk borders, so every chunk belongs to at most one cell.
 */
public final class Slots {
    /** Distance in blocks between the origins of two slots (two region files). */
    public static final int PITCH = 1024;
    /** Blocks per side of a slot (one region file). */
    public static final int SIZE = 512;
    /** Slots per row of the slot grid. */
    public static final int COLUMNS = 64;
    /** Number of slots; a server session can start this many runs at most. */
    public static final int COUNT = COLUMNS * COLUMNS;
    /** Cells per side of a slot. */
    public static final int GRID = 9;
    /** Blocks per side of a cell. */
    public static final int CELL = 48;
    /** Empty border between the slot origin and the first cell. */
    public static final int MARGIN = 32;
    /** Y of the floor layer of every room and tunnel (template y = 0). */
    public static final int FLOOR_Y = 64;

    /** First block of the tunnel shell across a cell (walls included), and its width. */
    public static final int TUNNEL_START = 21;
    public static final int TUNNEL_WIDTH = 6;
    /** Height of the tunnel shell, floor and ceiling included. */
    public static final int TUNNEL_HEIGHT = 6;

    private Slots() {
    }

    /** First block of a slot along X. */
    public static int originX(int slot) {
        return slot % COLUMNS * PITCH;
    }

    /** First block of a slot along Z. */
    public static int originZ(int slot) {
        return slot / COLUMNS * PITCH;
    }

    public static int cellOriginX(int slot, int cellX) {
        return originX(slot) + MARGIN + cellX * CELL;
    }

    public static int cellOriginZ(int slot, int cellZ) {
        return originZ(slot) + MARGIN + cellZ * CELL;
    }

    /** Slot that owns a block column, or -1 when it lies between or outside the slots. */
    public static int slotAt(int blockX, int blockZ) {
        if (blockX < 0 || blockZ < 0 || blockX % PITCH >= SIZE || blockZ % PITCH >= SIZE) {
            return -1;
        }
        int column = blockX / PITCH;
        int row = blockZ / PITCH;
        return column < COLUMNS && row < COLUMNS ? row * COLUMNS + column : -1;
    }

    /** Cell index along X for a block inside slot {@code slot}, or -1 when the block is in the border. */
    public static int cellX(int slot, int blockX) {
        return cellIndex(blockX - originX(slot) - MARGIN);
    }

    public static int cellZ(int slot, int blockZ) {
        return cellIndex(blockZ - originZ(slot) - MARGIN);
    }

    private static int cellIndex(int local) {
        return local < 0 || local >= GRID * CELL ? -1 : local / CELL;
    }

    public static BlockPos cellCenter(int slot, int cellX, int cellZ) {
        return new BlockPos(cellOriginX(slot, cellX) + CELL / 2, FLOOR_Y + 1, cellOriginZ(slot, cellZ) + CELL / 2);
    }
}
