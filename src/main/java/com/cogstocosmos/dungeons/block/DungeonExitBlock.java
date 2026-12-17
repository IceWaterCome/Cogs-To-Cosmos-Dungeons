package com.cogstocosmos.dungeons.block;

import com.cogstocosmos.dungeons.run.DungeonManager;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;

/** Sends the player who uses it out of the dungeon, back to where they entered. */
public class DungeonExitBlock extends Block {
    public DungeonExitBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
                                               BlockHitResult hit) {
        if (player instanceof ServerPlayer serverPlayer) {
            DungeonManager.get(serverPlayer.server).leave(serverPlayer, DungeonManager.LeaveReason.EXIT);
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }
}
