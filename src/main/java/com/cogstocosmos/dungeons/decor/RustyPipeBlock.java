package com.cogstocosmos.dungeons.decor;

import com.mojang.serialization.MapCodec;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A pipe with the arms its state names; the arms are set by whoever places it and never change. */
public class RustyPipeBlock extends Block {
    public static final MapCodec<RustyPipeBlock> CODEC = simpleCodec(RustyPipeBlock::new);
    private static final Map<Direction, BooleanProperty> ARMS = PipeBlock.PROPERTY_BY_DIRECTION;
    private static final VoxelShape CORE = box(5, 5, 5, 11, 11, 11);
    private static final VoxelShape ELBOW = box(4, 4, 4, 12, 12, 12);
    private static final Map<Direction, VoxelShape> ARM_SHAPES = Map.of(
            Direction.NORTH, box(5, 5, 0, 11, 11, 5), Direction.SOUTH, box(5, 5, 11, 11, 11, 16),
            Direction.WEST, box(0, 5, 5, 5, 11, 11), Direction.EAST, box(11, 5, 5, 16, 11, 11),
            Direction.DOWN, box(5, 0, 5, 11, 5, 11), Direction.UP, box(5, 11, 5, 11, 16, 11));

    public RustyPipeBlock(Properties properties) {
        super(properties);
        BlockState state = stateDefinition.any();
        for (BooleanProperty arm : ARMS.values()) {
            state = state.setValue(arm, false);
        }
        registerDefaultState(state);
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        ARMS.values().forEach(builder::add);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        int count = 0;
        Direction.Axis firstAxis = null;
        boolean turns = false;
        VoxelShape shape = CORE;
        for (Map.Entry<Direction, BooleanProperty> arm : ARMS.entrySet()) {
            if (state.getValue(arm.getValue())) {
                count++;
                Direction.Axis axis = arm.getKey().getAxis();
                if (firstAxis == null) firstAxis = axis;
                else if (firstAxis != axis) turns = true;
                shape = Shapes.or(shape, ARM_SHAPES.get(arm.getKey()));
            }
        }
        return count == 2 && turns ? Shapes.or(shape, ELBOW) : shape;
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
