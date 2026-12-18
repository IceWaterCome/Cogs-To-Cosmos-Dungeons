package com.cogstocosmos.dungeons.block;

import com.cogstocosmos.dungeons.run.PartyInvites;
import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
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
 * The black surface of a dungeon portal, laid out 3 x 3 over a hidden {@link DungeonGateBlock}. Using any part of it
 * uses the gate: the gate holds the settings (which dungeon, cost, uses, cooldown).
 */
public class DungeonPortalBlock extends Block {
    public static final MapCodec<DungeonPortalBlock> CODEC = simpleCodec(DungeonPortalBlock::new);
    /** How far around a portal block the gate is looked for: across a 3 x 3 portal and up to two blocks below. */
    private static final int SEARCH = 2;

    public DungeonPortalBlock(Properties properties) {
        super(properties);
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

    /** The nearest gate under or beside this portal block, or null. */
    public static BlockPos findGate(Level level, BlockPos pos) {
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos at : BlockPos.betweenClosed(pos.offset(-SEARCH, -SEARCH, -SEARCH), pos.offset(SEARCH, 1, SEARCH))) {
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
        if (random.nextInt(3) == 0 && level.getBlockState(pos.above()).isAir()) {
            level.addParticle(ParticleTypes.REVERSE_PORTAL, pos.getX() + random.nextDouble(), pos.getY() + 1.05,
                    pos.getZ() + random.nextDouble(), 0, 0.02 + random.nextDouble() * 0.04, 0);
        }
        if (random.nextInt(12) == 0) {
            level.addParticle(ParticleTypes.SMOKE, pos.getX() + random.nextDouble(), pos.getY() + 1.05,
                    pos.getZ() + random.nextDouble(), 0, 0.01, 0);
        }
    }
}
