package com.cogstocosmos.dungeons.block;

import com.cogstocosmos.dungeons.run.DungeonManager;
import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.neoforged.neoforge.common.util.FakePlayer;

/**
 * Starts one particular dungeon (a named dungeon, not a key tier) for the player who uses it and the players around
 * it. Meant to be placed in the world by the pack: in a structure, at a quest location. What it opens, what it costs
 * and how often it can be used is set per block (see {@link DungeonGateBlockEntity}).
 */
public class DungeonGateBlock extends BaseEntityBlock {
    public static final MapCodec<DungeonGateBlock> CODEC = simpleCodec(DungeonGateBlock::new);

    public DungeonGateBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new DungeonGateBlockEntity(pos, state);
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
                                              Player player, InteractionHand hand, BlockHitResult hit) {
        if (hand == InteractionHand.MAIN_HAND) {
            use(level, pos, player, stack);
        }
        return ItemInteractionResult.sidedSuccess(level.isClientSide);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
                                               BlockHitResult hit) {
        use(level, pos, player, ItemStack.EMPTY);
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    private static void use(Level level, BlockPos pos, Player player, ItemStack held) {
        // Not for machines (deployers and other fake players): they cannot enter a run
        if (!(player instanceof ServerPlayer serverPlayer) || player instanceof FakePlayer
                || !(level.getBlockEntity(pos) instanceof DungeonGateBlockEntity gate)) {
            return;
        }
        if (gate.dungeon() == null) {
            serverPlayer.displayClientMessage(Component.translatable("message.ctcdungeons.gate_unset"), true);
            return;
        }
        if (!gate.usableBy(player.getUUID())) {
            serverPlayer.displayClientMessage(Component.translatable("message.ctcdungeons.gate_used"), true);
            return;
        }
        int wait = gate.cooldownLeft(level.getGameTime());
        if (wait > 0) {
            serverPlayer.displayClientMessage(Component.translatable("message.ctcdungeons.gate_cooldown", wait), true);
            return;
        }
        ItemStack cost = gate.cost();
        boolean pays = !cost.isEmpty() && !player.hasInfiniteMaterials();
        if (pays && (!ItemStack.isSameItemSameComponents(held, cost) || held.getCount() < cost.getCount())) {
            serverPlayer.displayClientMessage(Component.translatable("message.ctcdungeons.gate_cost",
                    cost.getCount(), cost.getHoverName()), true);
            return;
        }
        Component error = DungeonManager.get(serverPlayer.server).startFromBlock(serverPlayer, pos, gate.dungeon(),
                pays ? cost.copy() : ItemStack.EMPTY);
        if (error != null) {
            serverPlayer.displayClientMessage(error, true);
            return;
        }
        if (pays) {
            held.shrink(cost.getCount());
        }
        gate.markUsed(player.getUUID(), level.getGameTime());
    }
}
