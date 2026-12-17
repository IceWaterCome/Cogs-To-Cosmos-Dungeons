package com.cogstocosmos.dungeons.block;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityMobGriefingEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;

/**
 * Keeps the structure around a dungeon gate whole: inside a gate's protected box, players (survival and adventure),
 * machines acting as players, explosions and griefing mobs cannot break or place blocks. Creative players can.
 *
 * <p>The box only counts while the gate's chunk is loaded, which it is whenever a player is near enough to reach the
 * blocks it covers.
 */
public final class GateProtection {
    private static final Map<ResourceKey<Level>, Map<BlockPos, DungeonGateBlockEntity>> GATES = new ConcurrentHashMap<>();

    private GateProtection() {
    }

    public static void register(IEventBus bus) {
        bus.addListener(GateProtection::onBreak);
        bus.addListener(GateProtection::onPlace);
        bus.addListener(GateProtection::onExplosion);
        bus.addListener(GateProtection::onMobGriefing);
    }

    static void add(DungeonGateBlockEntity gate) {
        if (gate.getLevel() != null && !gate.getLevel().isClientSide) {
            GATES.computeIfAbsent(gate.getLevel().dimension(), key -> new ConcurrentHashMap<>())
                    .put(gate.getBlockPos().immutable(), gate);
        }
    }

    static void remove(DungeonGateBlockEntity gate) {
        if (gate.getLevel() != null && !gate.getLevel().isClientSide) {
            Map<BlockPos, DungeonGateBlockEntity> gates = GATES.get(gate.getLevel().dimension());
            if (gates != null) {
                gates.remove(gate.getBlockPos(), gate);
            }
        }
    }

    /** Whether a gate protects this position. */
    public static boolean isProtected(LevelAccessor accessor, BlockPos pos) {
        if (!(accessor instanceof Level level) || level.isClientSide) {
            return false;
        }
        Map<BlockPos, DungeonGateBlockEntity> gates = GATES.get(level.dimension());
        if (gates == null || gates.isEmpty()) {
            return false;
        }
        for (DungeonGateBlockEntity gate : gates.values()) {
            if (!gate.isRemoved() && gate.protects(pos)) {
                return true;
            }
        }
        return false;
    }

    private static boolean exempt(Player player) {
        return player.isCreative() || player.isSpectator();
    }

    private static void warn(Player player) {
        if (player instanceof ServerPlayer serverPlayer) {
            serverPlayer.displayClientMessage(Component.translatable("message.ctcdungeons.protected"), true);
        }
    }

    private static void onBreak(BlockEvent.BreakEvent event) {
        if (!exempt(event.getPlayer()) && isProtected(event.getLevel(), event.getPos())) {
            event.setCanceled(true);
            warn(event.getPlayer());
        }
    }

    private static void onPlace(BlockEvent.EntityPlaceEvent event) {
        Entity entity = event.getEntity();
        if (entity instanceof Player player && exempt(player)) {
            return;
        }
        if (isProtected(event.getLevel(), event.getPos())) {
            event.setCanceled(true);
            if (entity instanceof Player player) {
                warn(player);
            }
        }
    }

    private static void onExplosion(ExplosionEvent.Detonate event) {
        if (!GATES.isEmpty()) {
            event.getAffectedBlocks().removeIf(pos -> isProtected(event.getLevel(), pos));
        }
    }

    private static void onMobGriefing(EntityMobGriefingEvent event) {
        Entity entity = event.getEntity();
        if (!(entity instanceof Player) && isProtected(entity.level(), entity.blockPosition())) {
            event.setCanGrief(false);
        }
    }
}
