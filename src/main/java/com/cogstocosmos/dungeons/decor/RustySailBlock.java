package com.cogstocosmos.dungeons.decor;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.DirectionalBlock;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A windmill sail or sail frame. Its frame bars are drawn only on the sides where no other sail continues: sails join
 * sails and frames, frames join only frames, so the spar of an arm keeps its bars.
 */
public class RustySailBlock extends RustyFacingBlock {
    private final boolean canvas;

    public RustySailBlock(Properties properties, VoxelShape up, boolean canvas) {
        super(properties, up);
        this.canvas = canvas;
        registerDefaultState(Connections.none(defaultBlockState()));
    }

    @Override
    protected MapCodec<? extends DirectionalBlock> codec() {
        return simpleCodec(p -> new RustySailBlock(p, up, canvas));
    }

    private boolean joins(BlockState other) {
        return other.getBlock() instanceof RustySailBlock sail && (canvas || !sail.canvas);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        PipeBlock.PROPERTY_BY_DIRECTION.values().forEach(builder::add);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return Connections.all(super.getStateForPlacement(context), context.getLevel(), context.getClickedPos(),
                this::joins);
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighbour, LevelAccessor level,
            BlockPos pos, BlockPos neighbourPos) {
        return Connections.one(state, direction, neighbour, this::joins);
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return Connections.rotate(super.rotate(state, rotation), rotation);
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return Connections.mirror(super.mirror(state, mirror), mirror);
    }
}
