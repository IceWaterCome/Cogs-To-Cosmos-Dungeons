package com.cogstocosmos.dungeons.block;

import com.cogstocosmos.dungeons.data.DungeonData;
import net.minecraft.resources.ResourceLocation;
import com.cogstocosmos.dungeons.item.DungeonKeyItem;
import com.cogstocosmos.dungeons.run.DungeonManager;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Using a dungeon key on the altar starts a run for the player and the other players standing nearby. */
public class DungeonAltarBlock extends Block {
    public DungeonAltarBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
                                              Player player, InteractionHand hand, BlockHitResult hit) {
        if (!(stack.getItem() instanceof DungeonKeyItem key)) {
            return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        }
        // Not for machines (deployers and other fake players): they cannot enter a run
        if (player instanceof ServerPlayer serverPlayer && !(player instanceof FakePlayer)) {
            boolean refund = !player.hasInfiniteMaterials();
            ResourceLocation dungeon = DungeonData.idOfTier(key.tier());
            Component error = dungeon == null
                    ? Component.translatable("message.ctcdungeons.no_tier", String.valueOf(key.tier()))
                    : DungeonManager.get(serverPlayer.server).startFromBlock(serverPlayer, pos, dungeon,
                            refund ? stack.copyWithCount(1) : ItemStack.EMPTY);
            if (error != null) {
                serverPlayer.displayClientMessage(error, true);
            } else if (refund) {
                stack.shrink(1);
            }
        }
        return ItemInteractionResult.sidedSuccess(level.isClientSide);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
                                               BlockHitResult hit) {
        if (!level.isClientSide) {
            player.displayClientMessage(Component.translatable("message.ctcdungeons.altar_hint"), true);
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }
}
