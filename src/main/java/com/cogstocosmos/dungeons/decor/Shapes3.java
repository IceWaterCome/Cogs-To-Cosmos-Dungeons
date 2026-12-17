package com.cogstocosmos.dungeons.decor;

import net.minecraft.core.Direction;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/** Turns shapes drawn pointing up so that they point another way (the same turns as the block state models). */
final class Shapes3 {
    private Shapes3() {
    }

    static VoxelShape rotate(VoxelShape up, Direction to) {
        VoxelShape result = Shapes.empty();
        for (AABB box : up.toAabbs()) {
            result = Shapes.or(result, Shapes.create(turn(box, to)));
        }
        return result.optimize();
    }

    private static AABB turn(AABB b, Direction to) {
        return switch (to) {
            case UP -> b;
            case DOWN -> new AABB(b.minX, 1 - b.maxY, 1 - b.maxZ, b.maxX, 1 - b.minY, 1 - b.minZ);
            // Up turns to north: y becomes -z, z becomes y
            case NORTH -> new AABB(b.minX, b.minZ, 1 - b.maxY, b.maxX, b.maxZ, 1 - b.minY);
            case SOUTH -> new AABB(1 - b.maxX, b.minZ, b.minY, 1 - b.minX, b.maxZ, b.maxY);
            case EAST -> new AABB(b.minY, b.minZ, b.minX, b.maxY, b.maxZ, b.maxX);
            case WEST -> new AABB(1 - b.maxY, b.minZ, 1 - b.maxX, 1 - b.minY, b.maxZ, 1 - b.minX);
        };
    }
}
