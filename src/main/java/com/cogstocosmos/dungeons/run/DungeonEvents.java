package com.cogstocosmos.dungeons.run;

import com.cogstocosmos.dungeons.compat.AdAstraCompat;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.world.DungeonLayouts;
import com.cogstocosmos.dungeons.world.RoomTemplates;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RespawnAnchorBlock;
import net.minecraft.world.level.block.SpawnerBlock;
import net.minecraft.world.level.block.TrialSpawnerBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.EntityMobGriefingEvent;
import net.neoforged.neoforge.event.entity.EntityTravelToDimensionEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.AddReloadListenerEvent;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityTeleportEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerAboutToStartEvent;
import net.neoforged.neoforge.event.server.ServerStartingEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Game event hooks of the dungeon system. */
public final class DungeonEvents {
    private DungeonEvents() {
    }

    public static void register(IEventBus bus) {
        bus.addListener(DungeonData::onAddReloadListeners);
        bus.addListener(DungeonEvents::onRegisterCommands);
        bus.addListener(DungeonEvents::onServerAboutToStart);
        bus.addListener(DungeonEvents::onServerStarting);
        bus.addListener(DungeonEvents::onServerStopped);
        bus.addListener(DungeonEvents::onServerTick);
        bus.addListener(EventPriority.HIGH, DungeonEvents::onLivingDeath);
        bus.addListener(DungeonEvents::onLogin);
        bus.addListener(DungeonEvents::onLogout);
        bus.addListener(DungeonEvents::onChorusFruit);
        bus.addListener(DungeonEvents::onRightClickBlock);
        bus.addListener(DungeonEvents::onServerStarted);
        bus.addListener(DungeonEvents::onTravelToDimension);
        bus.addListener(DungeonEvents::onMobGriefing);
        bus.addListener(DungeonEvents::onExplosion);
        bus.addListener(DungeonEvents::onEntityJoin);
        bus.addListener(DungeonEvents::onBreak);
        bus.addListener(DungeonEvents::onPlace);
    }

    /** Ad Astra's wandering trader of the Moon; it would come to dungeon planets too. */
    private static final ResourceLocation LUNARIAN_TRADER =
            ResourceLocation.fromNamespaceAndPath("ad_astra", "lunarian_wandering_trader");

    private static void onServerStarted(ServerStartedEvent event) {
        if (ModList.get().isLoaded("ad_astra")) {
            AdAstraCompat.hideDungeonPlanets(event.getServer());
        }
    }

    private static void onTravelToDimension(EntityTravelToDimensionEvent event) {
        // Only runs bring players into a dungeon: not rockets, ships, portals or other mods' teleports.
        // Operators may still go there with commands, for instance to look at a run.
        if (DungeonManager.isDungeon(event.getDimension()) && !DungeonManager.entering
                && !(event.getEntity() instanceof ServerPlayer player && player.hasPermissions(2))) {
            event.setCanceled(true);
        }
    }

    private static void onMobGriefing(EntityMobGriefingEvent event) {
        // Nothing breaks the dungeon: not the boss, not creepers, ghast fireballs or a wither
        if (DungeonManager.isDungeon(event.getEntity().level())) {
            event.setCanGrief(false);
        }
    }

    private static void onExplosion(ExplosionEvent.Detonate event) {
        if (DungeonManager.isDungeon(event.getLevel())) {
            event.getAffectedBlocks().clear();
        }
    }

    private static void onEntityJoin(EntityJoinLevelEvent event) {
        if (!event.loadedFromDisk() && DungeonManager.isDungeon(event.getLevel())
                && LUNARIAN_TRADER.equals(BuiltInRegistries.ENTITY_TYPE.getKey(event.getEntity().getType()))) {
            event.setCanceled(true);
        }
    }

    private static void onRegisterCommands(RegisterCommandsEvent event) {
        DungeonCommands.register(event.getDispatcher(), event.getBuildContext());
    }

    private static void onServerAboutToStart(ServerAboutToStartEvent event) {
        DungeonLayouts.clear();
        RoomTemplates.clear();
        PartyInvites.clear();
        StorageCleanup.run(event.getServer());
    }

    private static void onServerStarting(ServerStartingEvent event) {
        // Load the saved runs now: the chunk generator needs their layouts before any dungeon chunk generates
        DungeonManager.get(event.getServer());
    }

    private static void onServerStopped(ServerStoppedEvent event) {
        DungeonLayouts.clear();
        RoomTemplates.clear();
    }

    private static void onServerTick(ServerTickEvent.Post event) {
        DungeonManager.get(event.getServer()).tick(event.getServer());
        PartyInvites.tick(event.getServer());
    }

    private static void onLivingDeath(LivingDeathEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            // Dying in a run means leaving it, alive and with the inventory: what drops in a dungeon is lost for good
            DungeonManager manager = DungeonManager.get(player.server);
            if (DungeonManager.isDungeon(player.level()) && manager.runOf(player.getUUID()) != null) {
                event.setCanceled(true);
                player.setHealth(player.getMaxHealth());
                player.clearFire();
                player.fallDistance = 0F;
                manager.leaveLater(player, DungeonManager.LeaveReason.DEFEATED);
            }
        } else if (event.getEntity().getServer() != null) {
            DungeonManager manager = DungeonManager.get(event.getEntity().getServer());
            if (event.getSource().is(DamageTypes.FELL_OUT_OF_WORLD) && DungeonManager.isDungeon(event.getEntity().level())
                    && manager.rescueFallenMob(event.getEntity())) {
                event.setCanceled(true); // knocking the boss into the void must not win the run
                return;
            }
            manager.onMobDeath(event.getEntity());
        }
    }

    private static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            DungeonManager.get(player.server).onLogin(player);
        }
    }

    private static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            DungeonManager.get(player.server).onLogout(player);
        }
    }

    private static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        // Beds and respawn anchors do not work in the dungeon dimension, so using one would blow it up
        if (DungeonManager.isDungeon(event.getLevel())) {
            Block block = event.getLevel().getBlockState(event.getPos()).getBlock();
            if (block instanceof BedBlock || block instanceof RespawnAnchorBlock) {
                event.setCanceled(true);
            } else if (event.getLevel() instanceof ServerLevel level && event.getEntity() instanceof ServerPlayer player
                    && !player.isCreative() && DungeonManager.get(level.getServer()).isLockedVault(level, event.getPos())) {
                // The treasure of a room opens once its mobs are dead
                event.setCanceled(true);
                player.displayClientMessage(Component.translatable("message.ctcdungeons.vault_locked")
                        .withStyle(ChatFormatting.RED), true);
            }
        }
    }

    private static void onBreak(BlockEvent.BreakEvent event) {
        // Closed doors and locked vaults cannot be broken open. Nor can spawners: with Silk Touch (Apothic Spawners)
        // a player would carry one home, and the blaze spawner is meant to be a boss reward only
        if (event.getLevel() instanceof ServerLevel level && DungeonManager.isDungeon(level)
                && !event.getPlayer().isCreative() && (isSpawner(event.getState())
                || DungeonManager.get(level.getServer()).isGuarded(level, event.getPos()))) {
            event.setCanceled(true);
        }
    }

    private static void onPlace(BlockEvent.EntityPlaceEvent event) {
        // A spawner set down in a run could never be taken back out (see onBreak), and the run's area is wiped later
        if (event.getLevel() instanceof ServerLevel level && DungeonManager.isDungeon(level)
                && isSpawner(event.getPlacedBlock())
                && !(event.getEntity() instanceof ServerPlayer player && player.isCreative())) {
            event.setCanceled(true);
        }
    }

    private static boolean isSpawner(BlockState state) {
        return state.getBlock() instanceof SpawnerBlock || state.getBlock() instanceof TrialSpawnerBlock;
    }

    private static void onChorusFruit(EntityTeleportEvent.ChorusFruit event) {
        // Chorus fruit could put a player on top of a room, outside the walls
        if (DungeonManager.isDungeon(event.getEntity().level())) {
            event.setCanceled(true);
        }
    }
}
