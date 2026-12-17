package com.cogstocosmos.dungeons.decor;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A part on an axis (shaft, cog, gearbox); {@code shape} is given for the y axis. */
public class RustyAxisBlock extends RotatedPillarBlock {
    private final VoxelShape[] shapes;

    public RustyAxisBlock(Properties properties, VoxelShape shape) {
        super(properties);
        shapes = new VoxelShape[] {
                Shapes3.rotate(shape, Direction.EAST), Shapes3.rotate(shape, Direction.UP),
                Shapes3.rotate(shape, Direction.NORTH)};
    }

    @Override
    public MapCodec<? extends RotatedPillarBlock> codec() {
        return simpleCodec(p -> new RustyAxisBlock(p, shapes[1]));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shapes[state.getValue(AXIS).ordinal()];
    }
}
