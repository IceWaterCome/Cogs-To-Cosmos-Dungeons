package com.cogstocosmos.dungeons.block;

import com.cogstocosmos.dungeons.run.PartyInvites;
import com.mojang.serialization.MapCodec;
import java.util.ArrayDeque;
import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;

/**
 * The black surface of a dungeon portal, laid out up to 9 x 9 over a hidden {@link DungeonGateBlock}. Using any part of it
 * uses the gate: the gate holds the settings (which dungeon, cost, uses, cooldown).
 */
public class DungeonPortalBlock extends Block {
    public static final MapCodec<DungeonPortalBlock> CODEC = simpleCodec(DungeonPortalBlock::new);
    private static final int MAX_SIDE = 9;
    // Consecutive square grids in row-major order, matching make_portal_assets.py.
    private record Tile(int side, int x, int z) {
        int index() {
            return (side-1)*side*(2*side-1)/6 + z*side + x;
        }

        Tile transform(Rotation rotation, Mirror mirror) {
            int last = side-1;
            int u = mirror == Mirror.FRONT_BACK ? last-x : x;
            int v = mirror == Mirror.LEFT_RIGHT ? last-z : z;
            return switch (rotation) {
                case CLOCKWISE_90 -> new Tile(side, last-v, u);
                case CLOCKWISE_180 -> new Tile(side, last-u, last-v);
                case COUNTERCLOCKWISE_90 -> new Tile(side, v, last-u);
                default -> new Tile(side, u, v);
            };
        }
    }

    private static final Tile[] TILES = tiles();
    private static final IntegerProperty TILE = IntegerProperty.create("tile", 0, TILES.length-1);

    private static Tile[] tiles() {
        Tile[] tiles = new Tile[new Tile(MAX_SIDE+1, 0, 0).index()];
        for (int side = 1; side <= MAX_SIDE; side++) {
            for (int z = 0; z < side; z++) {
                for (int x = 0; x < side; x++) {
                    Tile tile = new Tile(side, x, z);
                    tiles[tile.index()] = tile;
                }
            }
        }
        return tiles;
    }

    public DungeonPortalBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(TILE, 0));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(TILE);
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(TILE, TILES[state.getValue(TILE)].transform(rotation, Mirror.NONE).index());
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return state.setValue(TILE, TILES[state.getValue(TILE)].transform(Rotation.NONE, mirror).index());
    }

    @Override
    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        if (!old.is(this) && level instanceof ServerLevel server) {
            server.scheduleTick(pos, this, 1);
        }
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        super.onRemove(state, level, pos, next, moving);
        if (!next.is(this) && level instanceof ServerLevel server) {
            for (Direction side : Direction.Plane.HORIZONTAL) {
                BlockPos neighbour = pos.relative(side);
                if (server.getBlockState(neighbour).is(this)) server.scheduleTick(neighbour, this, 1);
            }
        }
    }

    // Refresh after construction, not on every animation frame. Never change the hidden gate.
    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        Set<BlockPos> surface = new HashSet<>();
        ArrayDeque<BlockPos> pending = new ArrayDeque<>();
        pending.add(pos);
        int minX = pos.getX(), maxX = minX, minZ = pos.getZ(), maxZ = minZ;
        while (!pending.isEmpty()) {
            BlockPos p = pending.removeFirst();
            if (!surface.add(p)) continue;
            minX = Math.min(minX, p.getX());
            maxX = Math.max(maxX, p.getX());
            minZ = Math.min(minZ, p.getZ());
            maxZ = Math.max(maxZ, p.getZ());
            if (maxX-minX >= MAX_SIDE || maxZ-minZ >= MAX_SIDE) return;
            for (Direction side : Direction.Plane.HORIZONTAL) {
                BlockPos next = p.relative(side);
                if (!level.hasChunkAt(next)) return;
                if (level.getBlockState(next).is(this) && !surface.contains(next)) pending.add(next);
            }
        }
        int side = maxX-minX+1;
        boolean square = maxZ-minZ+1 == side && surface.size() == side*side;
        for (BlockPos p : surface) {
            int index = square ? new Tile(side, p.getX()-minX, p.getZ()-minZ).index() : 0;
            if (level.getBlockState(p).getValue(TILE) != index) {
                level.setBlock(p, defaultBlockState().setValue(TILE, index), Block.UPDATE_CLIENTS);
            }
        }
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
                                               BlockHitResult hit) {
        if (player instanceof ServerPlayer serverPlayer) {
            BlockPos gate = findGate(level, pos);
            if (gate != null) {
                PartyInvites.open(serverPlayer, gate);
            }
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    /** Prefer the shared center gate, then allow the original nearby gate layout. */
    public static BlockPos findGate(Level level, BlockPos pos) {
        BlockState state = level.getBlockState(pos);
        if (state.getBlock() instanceof DungeonPortalBlock) {
            Tile tile = TILES[state.getValue(TILE)];
            BlockPos center = pos.offset(tile.side/2-tile.x, 0, tile.side/2-tile.z);
            for (int depth = 1; depth <= 2; depth++) {
                if (level.getBlockEntity(center.below(depth)) instanceof DungeonGateBlockEntity) {
                    return center.below(depth);
                }
            }
        }
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos at : BlockPos.betweenClosed(pos.offset(-2, -2, -2), pos.offset(2, 1, 2))) {
            if (level.getBlockEntity(at) instanceof DungeonGateBlockEntity) {
                double distance = at.distSqr(pos);
                if (distance < bestDistance) {
                    bestDistance = distance;
                    best = at.immutable();
                }
            }
        }
        return best;
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        Tile tile = TILES[state.getValue(TILE)];
        if (random.nextInt(tile.side) != 0 || !level.getBlockState(pos.above()).isAir()) return;
        double x = random.nextDouble(), z = random.nextDouble();
        double dx = (tile.x+x)/tile.side-.5, dz = (tile.z+z)/tile.side-.5;
        double radius = Math.hypot(dx, dz);
        if (radius < .21 || radius > .51) return;
        double vx = -.045*dx + .065*dz;
        double vz = -.045*dz - .065*dx;
        level.addParticle(random.nextInt(4) == 0 ? ParticleTypes.SQUID_INK : ParticleTypes.SMOKE,
                pos.getX()+x, pos.getY()+1.03, pos.getZ()+z, vx, .015+random.nextDouble()*.027, vz);
    }
}
