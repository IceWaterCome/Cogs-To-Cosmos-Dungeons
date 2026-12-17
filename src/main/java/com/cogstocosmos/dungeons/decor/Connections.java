package com.cogstocosmos.dungeons.decor;

import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;

/** The six "connected to the same kind of block" flags that the connected-texture models read. */
final class Connections {
    private Connections() {
    }

    static BlockState all(BlockState state, LevelAccessor level, BlockPos pos, Predicate<BlockState> joins) {
        for (Direction direction : Direction.values()) {
            state = state.setValue(PipeBlock.PROPERTY_BY_DIRECTION.get(direction),
                    joins.test(level.getBlockState(pos.relative(direction))));
        }
        return state;
    }

    static BlockState one(BlockState state, Direction direction, BlockState neighbour, Predicate<BlockState> joins) {
        return state.setValue(PipeBlock.PROPERTY_BY_DIRECTION.get(direction), joins.test(neighbour));
    }

    /** Moves the flags with the block when a structure is placed turned. */
    static BlockState rotate(BlockState state, Rotation rotation) {
        BlockState result = state;
        for (Direction direction : Direction.Plane.HORIZONTAL) {
            result = result.setValue(PipeBlock.PROPERTY_BY_DIRECTION.get(rotation.rotate(direction)),
                    state.getValue(PipeBlock.PROPERTY_BY_DIRECTION.get(direction)));
        }
        return result;
    }

    /** Moves the flags with the block when a structure is placed mirrored. */
    static BlockState mirror(BlockState state, Mirror mirror) {
        BlockState result = state;
        for (Direction direction : Direction.Plane.HORIZONTAL) {
            result = result.setValue(PipeBlock.PROPERTY_BY_DIRECTION.get(mirror.mirror(direction)),
                    state.getValue(PipeBlock.PROPERTY_BY_DIRECTION.get(direction)));
        }
        return result;
    }

    static BlockState none(BlockState state) {
        for (Direction direction : Direction.values()) {
            state = state.setValue(PipeBlock.PROPERTY_BY_DIRECTION.get(direction), false);
        }
        return state;
    }
}
