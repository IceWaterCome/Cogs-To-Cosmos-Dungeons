package com.cogstocosmos.dungeons.world;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.world.phys.AABB;

/** Where the parts of a placed room are: its inside, its doorways. */
public final class RoomGeometry {
    private RoomGeometry() {
    }

    /** The space inside the walls of a room, floor and ceiling excluded. */
    public static AABB inside(RunLayout layout, RunLayout.Cell cell) {
        BlockPos origin = layout.roomOrigin(cell);
        Vec3i size = cell.size();
        return new AABB(origin.getX() + 1, origin.getY() + 1, origin.getZ() + 1,
                origin.getX() + size.getX() - 1, origin.getY() + size.getY() - 1, origin.getZ() + size.getZ() - 1);
    }

    /** The whole cell, tunnels included, and the cells around it: where the mobs of a room may have gone. */
    public static AABB reach(RunLayout layout, RunLayout.Cell cell) {
        int x = Slots.cellOriginX(layout.slot(), cell.x());
        int z = Slots.cellOriginZ(layout.slot(), cell.z());
        return new AABB(x - Slots.CELL, Slots.FLOOR_Y - 16, z - Slots.CELL,
                x + 2 * Slots.CELL, Slots.FLOOR_Y + 64, z + 2 * Slots.CELL);
    }

    /** The blocks of every doorway of a room: 4 x 4 in its wall, one per tunnel. */
    public static List<BlockPos> doorways(RunLayout layout, RunLayout.Cell cell) {
        List<BlockPos> result = new ArrayList<>();
        BlockPos origin = layout.roomOrigin(cell);
        Vec3i size = cell.size();
        int cellX = Slots.cellOriginX(layout.slot(), cell.x());
        int cellZ = Slots.cellOriginZ(layout.slot(), cell.z());
        int minX = origin.getX();
        int minZ = origin.getZ();
        int maxX = minX + size.getX() - 1;
        int maxZ = minZ + size.getZ() - 1;
        for (int across = Slots.TUNNEL_START + 1; across < Slots.TUNNEL_START + Slots.TUNNEL_WIDTH - 1; across++) {
            for (int y = Slots.FLOOR_Y + 1; y < Slots.FLOOR_Y + Slots.TUNNEL_HEIGHT - 1; y++) {
                if ((cell.links() & RunLayout.EAST) != 0) {
                    result.add(new BlockPos(maxX, y, cellZ + across));
                }
                if ((cell.links() & RunLayout.WEST) != 0) {
                    result.add(new BlockPos(minX, y, cellZ + across));
                }
                if ((cell.links() & RunLayout.SOUTH) != 0) {
                    result.add(new BlockPos(cellX + across, y, maxZ));
                }
                if ((cell.links() & RunLayout.NORTH) != 0) {
                    result.add(new BlockPos(cellX + across, y, minZ));
                }
            }
        }
        return result;
    }
}
