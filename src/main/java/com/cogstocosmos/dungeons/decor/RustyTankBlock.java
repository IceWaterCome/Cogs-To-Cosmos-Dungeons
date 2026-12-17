package com.cogstocosmos.dungeons.decor;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;

/** A tank plate; neighbouring tank plates join into one tank with seams only around its outside. */
public class RustyTankBlock extends Block {
    public static final MapCodec<RustyTankBlock> CODEC = simpleCodec(RustyTankBlock::new);

    public RustyTankBlock(Properties properties) {
        super(properties);
        registerDefaultState(Connections.none(stateDefinition.any()));
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    private static boolean joins(BlockState other) {
        return other.getBlock() instanceof RustyTankBlock;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        PipeBlock.PROPERTY_BY_DIRECTION.values().forEach(builder::add);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return Connections.all(defaultBlockState(), context.getLevel(), context.getClickedPos(), RustyTankBlock::joins);
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighbour, LevelAccessor level,
            BlockPos pos, BlockPos neighbourPos) {
        return Connections.one(state, direction, neighbour, RustyTankBlock::joins);
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return Connections.rotate(state, rotation);
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return Connections.mirror(state, mirror);
    }
}
