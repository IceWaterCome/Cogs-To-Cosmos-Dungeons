package com.cogstocosmos.dungeons.run;

import net.minecraft.sounds.SoundSource;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.Item;
import net.minecraft.network.chat.MutableComponent;
import com.cogstocosmos.dungeons.data.BriefingDef;
import com.cogstocosmos.dungeons.Config;
import com.cogstocosmos.dungeons.block.DungeonGateBlockEntity;
import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.data.RoomType;
import com.cogstocosmos.dungeons.data.TierDef;
import com.cogstocosmos.dungeons.world.ArenaBuilder;
import com.cogstocosmos.dungeons.world.ArenaLayout;
import com.cogstocosmos.dungeons.world.DungeonLayouts;
import com.cogstocosmos.dungeons.world.LayoutBuilder;
import com.cogstocosmos.dungeons.world.RoomGeometry;
import com.cogstocosmos.dungeons.world.RoomTemplates;
import com.cogstocosmos.dungeons.world.TunnelTheme;
import com.cogstocosmos.dungeons.world.RunLayout;
import com.cogstocosmos.dungeons.world.Slots;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.advancements.AdvancementProgress;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.EventHooks;

/**
 * All dungeon runs of a server: starts them, ticks them, sends players in and out, and saves them with the world.
 *
 * <p>Everything here runs on the server thread. The only state shared with other threads is {@link DungeonLayouts}.
 * Runs may live in any dungeon dimension (every dimension of this mod's namespace); slot numbers are shared by all
 * of them.
 */
public final class DungeonManager extends SavedData {
    public static final String DATA_NAME = "ctcdungeons_runs";

    public enum LeaveReason {
        EXIT("message.ctcdungeons.left"),
        DEFEATED("message.ctcdungeons.defeated"),
        TIMEOUT("message.ctcdungeons.timeout"),
        COMPLETED("message.ctcdungeons.completed"),
        ABORTED("message.ctcdungeons.aborted"),
        STRAY("message.ctcdungeons.stray");

        final String message;

        LeaveReason(String message) {
            this.message = message;
        }
    }

    /** Where a player was before entering, to send them back there. */
    private record ReturnPoint(ResourceKey<Level> dimension, double x, double y, double z, float yaw, float pitch) {
    }

    /** Keeps the start room loaded while it generates. Expires on its own, so nothing has to release it. */
    private static final TicketType<ChunkPos> PREPARE_TICKET =
            TicketType.create("ctcdungeons_prepare", Comparator.comparingLong(ChunkPos::toLong), 200);
    private static final int PREPARE_TIMEOUT_TICKS = 20 * 60;
    private static final ResourceLocation SCALE_MODIFIER = CtcDungeons.id("tier_scale");
    /** Arena: how far outside the box a player may drift before being put back on the platform. */
    private static final double BOUNDARY_TELEPORT = 24;
    private static final float BOUNDARY_DAMAGE = 4F;
    /** Arena: distance from a zone's edge at which it wakes up. */
    private static final int ZONE_TRIGGER = 28;
    /** Arena: how far from its zone's edge a mob may roam. */
    private static final int LEASH = 48;
    private static final int TARGET_RANGE = 48;
    private static final int WAVE_INTERVAL = 20 * 20;

    private final Map<Integer, DungeonRun> runs = new TreeMap<>();
    private final Map<UUID, ReturnPoint> returnPoints = new HashMap<>();
    /** Items (keys, gate prices) owed to players who were offline or dead when their run was cancelled. */
    private final Map<UUID, List<ItemStack>> owed = new HashMap<>();

    // Not saved
    /** Slots used since the server started. Their chunks are only deleted at the next start, so they are not reused. */
    private final Set<Integer> usedSlots = new HashSet<>();
    private final Map<UUID, LeaveReason> pendingLeaves = new HashMap<>();
    /** Server tick of each player's last altar start, for the start cooldown. */
    private final Map<UUID, Integer> lastStart = new HashMap<>();
    private final RandomSource random = RandomSource.create();
    private SelfTest selfTest;
    /**
     * True while this class itself moves players into a dungeon dimension. Anything else that tries (rockets, the
     * ship, other mods' teleports) is refused by {@link DungeonEvents}.
     */
    static boolean entering;

    public static DungeonManager get(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(
                new SavedData.Factory<>(DungeonManager::new, DungeonManager::load), DATA_NAME);
    }

    // ------------------------------------------------------------------ queries

    public Collection<DungeonRun> runs() {
        return Collections.unmodifiableCollection(runs.values());
    }

    public DungeonRun run(int slot) {
        return runs.get(slot);
    }

    public DungeonRun runOf(UUID player) {
        for (DungeonRun run : runs.values()) {
            if (run.members.contains(player)) {
                return run;
            }
        }
        return null;
    }

    private DungeonRun runById(long id) {
        for (DungeonRun run : runs.values()) {
            if (run.id() == id) {
                return run;
            }
        }
        return null;
    }

    /** The level a run takes place in, or null when its dimension no longer exists. */
    public static ServerLevel level(MinecraftServer server, DungeonRun run) {
        return server.getLevel(run.layout.dimension());
    }

    public static boolean isDungeon(Level level) {
        return isDungeon(level.dimension());
    }

    /** Every dimension of this mod is a dungeon dimension. */
    public static boolean isDungeon(ResourceKey<Level> dimension) {
        return dimension.location().getNamespace().equals(CtcDungeons.MOD_ID);
    }

    // ------------------------------------------------------------------ starting

    /**
     * Starts a run for the player who used an altar or a dungeon gate, and the players around it.
     *
     * @param paid what the player paid, given back if the start is cancelled; empty for nothing
     * @return null on success, else the reason shown to the player
     */
    public Component startFromBlock(ServerPlayer activator, BlockPos altar, ResourceLocation dungeon, ItemStack paid) {
        return startFromBlock(activator, altar, dungeon, paid, null);
    }

    /**
     * Starts a run for the player who used an altar or a dungeon gate.
     *
     * @param others the players who come along (they agreed on the entry screen), or null for everyone around
     */
    public Component startFromBlock(ServerPlayer activator, BlockPos altar, ResourceLocation dungeon, ItemStack paid,
                                    List<ServerPlayer> others) {
        MinecraftServer server = activator.server;
        Component cooldown = startCooldown(activator);
        if (cooldown != null) {
            return cooldown;
        }
        int radius = Config.PARTY_RADIUS.get();
        List<ServerPlayer> party = new ArrayList<>();
        party.add(activator);
        List<ServerPlayer> nearby = others != null ? new ArrayList<>(others)
                : activator.serverLevel().getEntitiesOfClass(ServerPlayer.class,
                new AABB(altar).inflate(radius), player -> player != activator && player.isAlive()
                        && !player.isSpectator() && runOf(player.getUUID()) == null);
        Vec3 center = Vec3.atCenterOf(altar);
        nearby.sort(Comparator.comparingDouble(player -> player.distanceToSqr(center)));
        TierDef def = DungeonData.dungeon(dungeon);
        int limit = def != null ? def.partyLimit(Config.MAX_PARTY_SIZE.get()) : Config.MAX_PARTY_SIZE.get();
        for (ServerPlayer player : nearby) {
            if (party.size() < limit) {
                party.add(player);
            }
        }
        Component error = start(server, dungeon, party, paid, false);
        if (error == null) {
            lastStart.put(activator.getUUID(), server.getTickCount());
            DungeonRun run = runOf(activator.getUUID());
            if (run != null) {
                run.startedAt = GlobalPos.of(activator.level().dimension(), altar.immutable());
            }
        }
        return error;
    }

    /** Why this player cannot start another run yet (the time between two starts), or null. */
    public Component startCooldown(ServerPlayer player) {
        Integer last = lastStart.get(player.getUUID());
        int wait = last == null ? 0
                : Config.START_COOLDOWN_SECONDS.get() - (player.server.getTickCount() - last) / 20;
        return wait > 0 && !player.hasInfiniteMaterials()
                ? Component.translatable("message.ctcdungeons.cooldown", wait) : null;
    }

    /**
     * Starts a run. Players enter once the start room has generated.
     *
     * @param paid what the first player of the party paid, which a cancelled start gives back; may be empty
     * @return null on success, else the reason
     */
    public Component start(MinecraftServer server, ResourceLocation id, List<ServerPlayer> party, ItemStack paid,
                           boolean headless) {
        TierDef tier = DungeonData.dungeon(id);
        if (tier == null) {
            return Component.translatable("message.ctcdungeons.no_tier", String.valueOf(id));
        }
        ResourceKey<Level> dimension = ResourceKey.create(Registries.DIMENSION, tier.dimension());
        ServerLevel level = server.getLevel(dimension);
        if (level == null || !isDungeon(dimension)) {
            return Component.translatable("message.ctcdungeons.no_dimension", tier.dimension().toString());
        }
        if (level.getDifficulty() == Difficulty.PEACEFUL) {
            // Monsters, the boss included, vanish at once on peaceful: the run could never be won
            return Component.translatable("message.ctcdungeons.peaceful");
        }
        if (runs.size() >= Config.MAX_RUNS.get()) {
            return Component.translatable("message.ctcdungeons.full");
        }
        for (ServerPlayer player : party) {
            if (runOf(player.getUUID()) != null || isDungeon(player.level())) {
                return Component.translatable("message.ctcdungeons.already_inside", player.getDisplayName());
            }
        }
        int slot = freeSlot(level);
        if (slot < 0) {
            return Component.translatable("message.ctcdungeons.full");
        }
        long seed = random.nextLong();
        RunLayout layout = tier.arena().isPresent()
                ? ArenaBuilder.build(slot, id, tier, tier.arena().get(), seed, dimension, level)
                : LayoutBuilder.build(slot, id, tier, seed, dimension, server.getStructureManager());
        if (layout == null || (!layout.isArena() && layout.first(RoomType.START) == null)) {
            return Component.translatable("message.ctcdungeons.no_rooms");
        }
        DungeonRun run = new DungeonRun(layout);
        run.totalTicks = tier.timeSeconds() * 20;
        run.ticksLeft = run.totalTicks;
        run.refund = paid.copy();
        run.activator = !paid.isEmpty() && !party.isEmpty() ? party.get(0).getUUID() : null;
        run.headless = headless;
        for (ServerPlayer player : party) {
            run.members.add(player.getUUID());
            player.displayClientMessage(Component.translatable("message.ctcdungeons.preparing"), true);
        }
        usedSlots.add(slot);
        runs.put(slot, run);
        DungeonLayouts.put(layout);
        setDirty();
        CtcDungeons.LOGGER.info("Dungeon run started: slot {} in {}, {}, {}, {} players", slot,
                dimension.location(), id, layout.isArena()
                        ? layout.arena().zones().size() + " zones" : layout.cells().size() + " rooms", party.size());
        return null;
    }

    /**
     * The lowest slot that was not used since the server started, has no stray chunks and lies inside the world
     * border (the dungeon dimension shares the overworld's border), or -1.
     */
    private int freeSlot(ServerLevel level) {
        for (int slot = 0; slot < Slots.COUNT; slot++) {
            if (usedSlots.contains(slot) || DungeonLayouts.isSpoiled(slot)) {
                continue;
            }
            int x = Slots.originX(slot);
            int z = Slots.originZ(slot);
            if (level.getWorldBorder().isWithinBounds(x, z, 16)
                    && level.getWorldBorder().isWithinBounds(x + Slots.SIZE, z + Slots.SIZE, 16)) {
                return slot;
            }
        }
        return -1;
    }

    // ------------------------------------------------------------------ ticking

    public void tick(MinecraftServer server) {
        if (!pendingLeaves.isEmpty()) {
            Map<UUID, LeaveReason> leaves = new HashMap<>(pendingLeaves);
            pendingLeaves.clear();
            leaves.forEach((uuid, reason) -> {
                ServerPlayer player = server.getPlayerList().getPlayer(uuid);
                if (player != null) {
                    leave(player, reason);
                }
            });
        }
        boolean second = server.getTickCount() % 20 == 0;
        for (DungeonRun run : new ArrayList<>(runs.values())) {
            ServerLevel level = level(server, run);
            if (level == null) {
                CtcDungeons.LOGGER.error("Dimension {} of dungeon slot {} is gone; ending the run",
                        run.layout.dimension().location(), run.slot());
                end(server, run, LeaveReason.ABORTED);
                continue;
            }
            tickRun(server, level, run, second);
        }
        if (second) {
            // Nobody stays in a dungeon dimension without a run, except admins looking around
            for (ServerLevel level : server.getAllLevels()) {
                if (!isDungeon(level)) {
                    continue;
                }
                for (ServerPlayer player : new ArrayList<>(level.players())) {
                    if (runOf(player.getUUID()) == null && !player.isCreative() && !player.isSpectator()) {
                        sendHome(player, LeaveReason.STRAY);
                    }
                }
            }
            if (!owed.isEmpty()) {
                for (ServerPlayer player : server.getPlayerList().getPlayers()) {
                    giveOwed(player);
                }
            }
            if (!runs.isEmpty()) {
                setDirty();
            }
        }
        if (selfTest != null && selfTest.tick(server, this)) {
            selfTest = null;
        }
    }

    private void tickRun(MinecraftServer server, ServerLevel level, DungeonRun run, boolean second) {
        if (run.state == DungeonRun.State.PREPARING) {
            tickPreparing(server, level, run);
            return;
        }
        if (run.state == DungeonRun.State.ACTIVE) {
            if (--run.ticksLeft <= 0) {
                end(server, run, LeaveReason.TIMEOUT);
                return;
            }
        } else if (--run.exitTicks <= 0) {
            end(server, run, LeaveReason.COMPLETED);
            return;
        }
        if (server.getTickCount() % 10 == 0) {
            for (Iterator<UUID> iterator = run.members.iterator(); iterator.hasNext(); ) {
                ServerPlayer player = server.getPlayerList().getPlayer(iterator.next());
                if (player == null) {
                    continue;
                }
                if (player.level() != level) {
                    // Left some other way (command, another mod's teleport): no longer part of the run
                    iterator.remove();
                    run.timerBar.removePlayer(player);
                    run.bossBar.removePlayer(player);
                    returnPoints.remove(player.getUUID());
                    continue;
                }
                run.timerBar.addPlayer(player);
                run.bossBar.addPlayer(player);
                if (run.layout.isArena()) {
                    tickArenaMember(level, run, player);
                    continue;
                }
                if (Slots.slotAt(player.getBlockX(), player.getBlockZ()) != run.slot()
                        && !player.isCreative() && !player.isSpectator()) {
                    // Got out of the walls somehow: back to the start, before chunks of other slots load
                    BlockPos spawn = startSpawn(server, run);
                    player.stopRiding();
                    player.teleportTo(level, spawn.getX() + 0.5, spawn.getY(), spawn.getZ() + 0.5, player.getYRot(), 0F);
                    player.fallDistance = 0F;
                    continue;
                }
                RunLayout.Cell cell = run.layout.cellAt(player.blockPosition());
                if (cell != null && cell.type() != RoomType.START && run.activated.add(cell.key())) {
                    activateRoom(level, run, cell);
                }
            }
            if (run.members.isEmpty() && !run.headless) {
                end(server, run, LeaveReason.ABORTED);
                return;
            }
        }
        if (second) {
            if (run.layout.isArena()) {
                tickArena(server, level, run);
            } else if (run.state == DungeonRun.State.ACTIVE) {
                tickRooms(level, run);
            }
            updateBars(level, run);
        }
    }

    private void tickPreparing(MinecraftServer server, ServerLevel level, DungeonRun run) {
        BlockPos center = startSpawn(server, run);
        ChunkPos centerChunk = new ChunkPos(center);
        if (run.prepareTicks++ % 100 == 0) {
            level.getChunkSource().addRegionTicket(PREPARE_TICKET, centerChunk, 2, centerChunk);
        }
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                if (level.getChunkSource().getChunkNow(centerChunk.x + dx, centerChunk.z + dz) == null) {
                    if (run.prepareTicks > PREPARE_TIMEOUT_TICKS) {
                        CtcDungeons.LOGGER.error("Dungeon run in slot {} did not generate in time", run.slot());
                        end(server, run, LeaveReason.ABORTED);
                    }
                    return;
                }
            }
        }
        BlockPos spawn = startSpawn(server, run);
        if (level.getBlockState(spawn.below()).isAir()) {
            // The chunks were there before the run (void): never send players into that
            CtcDungeons.LOGGER.error("Dungeon slot {} did not generate its start room", run.slot());
            end(server, run, LeaveReason.ABORTED);
            return;
        }
        TierDef tier = DungeonData.of(run.layout);
        for (Iterator<UUID> iterator = run.members.iterator(); iterator.hasNext(); ) {
            ServerPlayer player = server.getPlayerList().getPlayer(iterator.next());
            if (player == null || !player.isAlive() || isDungeon(player.level())) {
                iterator.remove();
                continue;
            }
            if (player.isSleeping()) {
                player.stopSleepInBed(true, true); // else the bed would stay occupied for good
            }
            returnPoints.put(player.getUUID(), new ReturnPoint(player.level().dimension(),
                    player.getX(), player.getY(), player.getZ(), player.getYRot(), player.getXRot()));
            player.stopRiding();
            entering = true;
            try {
                player.teleportTo(level, spawn.getX() + 0.5, spawn.getY(), spawn.getZ() + 0.5, player.getYRot(), 0F);
            } finally {
                entering = false;
            }
            player.setDeltaMovement(Vec3.ZERO);
            player.fallDistance = 0F;
            player.connection.send(new ClientboundSetTitleTextPacket(
                    name(run).copy().withStyle(ChatFormatting.GOLD)));
            if (tier != null && run.layout.isArena()) {
                ArenaLayout arena = run.layout.arena();
                player.sendSystemMessage(Component.translatable("message.ctcdungeons.entered_arena",
                        arena.zones().size(), arena.zonesToUnlockBoss(), tier.timeSeconds() / 60));
            } else if (tier != null) {
                player.sendSystemMessage(Component.translatable("message.ctcdungeons.entered",
                        run.layout.cells().size(), tier.timeSeconds() / 60));
            }
        }
        if (run.members.isEmpty() && !run.headless) {
            end(server, run, LeaveReason.ABORTED);
            return;
        }
        run.refund = ItemStack.EMPTY;
        run.state = DungeonRun.State.ACTIVE;
        updateBars(level, run);
        setDirty();
    }

    /** Where players arrive: the spawn marker of the start room, or the middle of its cell. */
    static BlockPos startSpawn(MinecraftServer server, DungeonRun run) {
        if (run.layout.isArena()) {
            return run.layout.arena().spawn();
        }
        RunLayout.Cell start = run.layout.first(RoomType.START);
        List<BlockPos> spawns = run.layout.markers(server.getStructureManager(), start, RoomTemplates.SPAWN);
        return spawns.isEmpty() ? Slots.cellCenter(run.slot(), start.x(), start.z()) : spawns.get(0);
    }

    private void updateBars(ServerLevel level, DungeonRun run) {
        if (run.state == DungeonRun.State.COMPLETE) {
            run.timerBar.setName(Component.translatable("bar.ctcdungeons.leaving", formatTime(run.exitTicks)));
            run.timerBar.setProgress(1F);
            run.bossBar.setVisible(false);
            return;
        }
        run.timerBar.setName(Component.translatable("bar.ctcdungeons.timer", name(run), formatTime(run.ticksLeft)));
        run.timerBar.setProgress(run.totalTicks <= 0 ? 0F : Math.clamp((float) run.ticksLeft / run.totalTicks, 0F, 1F));
        Entity boss = run.bossId == null || run.bossKilled ? null : level.getEntity(run.bossId);
        BlockPos bossHome;
        int bossKey;
        if (run.layout.isArena()) {
            bossHome = run.layout.arena().boss().top();
            bossKey = run.layout.arena().bossIndex();
        } else {
            RunLayout.Cell bossCell = run.layout.first(RoomType.BOSS);
            bossHome = bossCell == null ? null : Slots.cellCenter(run.slot(), bossCell.x(), bossCell.z());
            bossKey = bossCell == null ? -1 : bossCell.key();
        }
        if (boss == null && run.bossId != null && !run.bossKilled && bossHome != null
                && level.isPositionEntityTicking(bossHome)) {
            // The boss is gone without dying (peaceful difficulty, a command): let the room spawn a new one
            run.mobs.remove(run.bossId);
            run.bossId = null;
            run.activated.remove(bossKey);
        }
        if (boss instanceof LivingEntity living && living.isAlive()) {
            run.bossBar.setName(living.getDisplayName());
            run.bossBar.setProgress(Math.clamp(living.getHealth() / living.getMaxHealth(), 0F, 1F));
            run.bossBar.setVisible(true);
        } else {
            run.bossBar.setVisible(false);
        }
    }

    /** The dungeon's name for players. */
    static Component name(DungeonRun run) {
        TierDef dungeon = DungeonData.of(run.layout);
        return dungeon != null ? dungeon.displayName() : Component.translatable("dungeon.ctcdungeons.tier", run.tier());
    }

    private static String formatTime(int ticks) {
        int seconds = Math.max(0, ticks) / 20;
        return String.format("%d:%02d", seconds / 60, seconds % 60);
    }

    // ------------------------------------------------------------------ rooms and mobs

    /**
     * Spawns the first wave of a room. Called once per room, when the first player enters its cell. A room with
     * enough mobs keeps half of them for a second wave, which comes when the first is nearly gone; the elite of a
     * combat room comes with the last wave.
     */
    void activateRoom(ServerLevel level, DungeonRun run, RunLayout.Cell cell) {
        TierDef tier = DungeonData.of(run.layout);
        if (tier == null) {
            return;
        }
        announceZone(level, run, tier, cell);
        int total = cell.type() == RoomType.COMBAT ? tier.mobsPerRoom(cell.zone()) : tier.mobsPerRoom(cell.zone()) / 2;
        boolean elite = cell.type() == RoomType.COMBAT && tier.elite().isPresent() && total > 0;
        int normal = elite ? total - 1 : total;
        int first = normal >= 6 ? (normal + 1) / 2 : normal;
        if (normal - first > 0) {
            run.pending.put(cell.key(), normal - first);
        }
        if (elite) {
            run.elitePending.add(cell.key());
        }
        spawnWave(level, run, tier, cell, first, run.pending.isEmpty() || !run.pending.containsKey(cell.key()));
        if (cell.type() == RoomType.BOSS && run.bossId == null && !run.bossKilled) {
            List<BlockPos> bossSpots = run.layout.markers(level.getServer().getStructureManager(), cell, RoomTemplates.BOSS);
            BlockPos spot = bossSpots.isEmpty() ? Slots.cellCenter(run.slot(), cell.x(), cell.z()) : bossSpots.get(0);
            spawnBoss(level, run, tier, spot, cell.key());
        }
        setDirty();
    }

    /** Spawns mobs of a room at its mob markers, away from players where it can, and its elite if it is due. */
    private void spawnWave(ServerLevel level, DungeonRun run, TierDef tier, RunLayout.Cell cell, int count,
                           boolean withElite) {
        List<BlockPos> spots = new ArrayList<>(
                run.layout.markers(level.getServer().getStructureManager(), cell, RoomTemplates.MOB));
        if (spots.isEmpty()) {
            run.elitePending.remove(cell.key());
            return;
        }
        Collections.shuffle(spots, new java.util.Random(random.nextLong()));
        List<ServerPlayer> players = onlineMembers(level, run);
        spots.sort(Comparator.comparing(spot -> players.stream().anyMatch(player -> player.blockPosition()
                .distSqr(spot) < 36)));
        int players0 = partySize(level, run, tier);
        float health = tier.healthMultiplier() * scaling(tier, players0, false, true);
        float damage = tier.damageMultiplier() * scaling(tier, players0, false, false);
        int wanted = Math.max(0, Math.min(count, Config.MAX_MOBS_PER_RUN.get() - run.mobs.size()));
        for (int i = 0; i < wanted; i++) {
            TierDef.WeightedId entry = TierDef.pick(tier.mobs(cell.zone()), random);
            if (entry != null) {
                spawn(level, run, entry.id(), spots.get(i % spots.size()), health, damage, 0F, cell.key());
            }
        }
        if (withElite && run.elitePending.remove(cell.key())) {
            TierDef.EliteDef def = tier.elite().orElse(null);
            TierDef.WeightedId entry = TierDef.pick(tier.mobs(cell.zone()), random);
            Entity entity = def == null || entry == null ? null : spawn(level, run, entry.id(),
                    spots.get(wanted % spots.size()), health * def.healthMultiplier(), damage * def.damageMultiplier(),
                    0F, cell.key());
            if (entity instanceof LivingEntity living) {
                AttributeInstance scale = living.getAttribute(Attributes.SCALE);
                if (scale != null) {
                    scale.setBaseValue(def.scale());
                }
                entity.getPersistentData().putString(DungeonRun.ELITE_TAG,
                        def.loot().map(ResourceLocation::toString).orElse(""));
                entity.setCustomName(Component.translatable("entity.ctcdungeons.elite", entity.getType().getDescription())
                        .withStyle(ChatFormatting.GOLD));
                entity.setCustomNameVisible(true);
            }
        }
    }

    /** Tells the party the name of a zone when they enter its first room. */
    private void announceZone(ServerLevel level, DungeonRun run, TierDef tier, RunLayout.Cell cell) {
        TierDef.ZoneDef zone = tier.zone(cell.zone());
        if (zone == null || zone.label().isEmpty()) {
            return;
        }
        for (int key : run.activated) {
            RunLayout.Cell other = run.layout.cell(key);
            if (other != null && other != cell && other.zone() == cell.zone()) {
                return;
            }
        }
        for (ServerPlayer player : onlineMembers(level, run)) {
            player.connection.send(new net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket(
                    zone.label().get().copy().withStyle(ChatFormatting.GRAY)));
            player.connection.send(new ClientboundSetTitleTextPacket(Component.empty()));
        }
    }

    /** Players of the run inside its dimension, at least 1 and at most the dungeon's limit. */
    private int partySize(ServerLevel level, DungeonRun run, TierDef tier) {
        return Math.clamp(onlineMembers(level, run).size(), 1, tier.partyLimit(Config.MAX_PARTY_SIZE.get()));
    }

    /** The multiplier the party size adds to mobs: 1 for one player. */
    private static float scaling(TierDef tier, int players, boolean boss, boolean health) {
        TierDef.PartyScaling scaling = tier.partyScaling().orElse(null);
        if (scaling == null || players <= 1) {
            return 1F;
        }
        float step = boss ? (health ? scaling.bossHealth() : scaling.bossDamage())
                : (health ? scaling.health() : scaling.damage());
        return 1F + step * (players - 1);
    }

    /**
     * Once a second for a room run: closes the doors of combat rooms the party went into, sends second waves, opens
     * rooms whose mobs are all dead, and lets the boss call its minions.
     */
    private void tickRooms(ServerLevel level, DungeonRun run) {
        TierDef tier = DungeonData.of(run.layout);
        if (tier == null) {
            return;
        }
        List<ServerPlayer> players = onlineMembers(level, run);
        for (int key : new ArrayList<>(run.activated)) {
            RunLayout.Cell cell = run.layout.cell(key);
            if (cell == null || cell.type() == RoomType.START || run.cleared.contains(key)) {
                continue;
            }
            BlockPos center = Slots.cellCenter(run.slot(), cell.x(), cell.z());
            if (!level.isPositionEntityTicking(center)) {
                continue;
            }
            AABB inside = RoomGeometry.inside(run.layout, cell);
            boolean partyInside = players.stream().anyMatch(player -> !player.isSpectator()
                    && inside.contains(player.position()));
            List<Mob> alive = level.getEntitiesOfClass(Mob.class, RoomGeometry.reach(run.layout, cell),
                    mob -> mob.isAlive() && mob.getPersistentData().getLong(DungeonRun.RUN_TAG) == run.id()
                            && mob.getPersistentData().contains(DungeonRun.ZONE_TAG)
                            && mob.getPersistentData().getInt(DungeonRun.ZONE_TAG) == key);
            int pending = run.pending.getOrDefault(key, 0);
            if (pending > 0 && alive.size() <= 2) {
                run.pending.remove(key);
                spawnWave(level, run, tier, cell, pending, true);
                continue;
            }
            if (cell.type() == RoomType.BOSS) {
                callMinions(level, run, tier, cell);
            }
            boolean bossAlive = cell.type() == RoomType.BOSS && !run.bossKilled;
            if (pending == 0 && !run.elitePending.contains(key) && alive.isEmpty() && !bossAlive) {
                clearRoom(level, run, cell);
                continue;
            }
            boolean lockable = cell.type() == RoomType.COMBAT || cell.type() == RoomType.BOSS;
            boolean gaveUp = run.lockedSeconds.getOrDefault(key, 0) > LOCK_LIMIT_SECONDS;
            if (lockable && !run.locked.contains(key) && partyInside && !gaveUp) {
                run.locked.add(key);
                run.lockedSeconds.put(key, 0);
                for (ServerPlayer player : players) {
                    if (inside.contains(player.position())) {
                        player.displayClientMessage(Component.translatable("message.ctcdungeons.room_locked")
                                .withStyle(ChatFormatting.RED), true);
                    }
                }
            }
            if (run.locked.contains(key)) {
                int seconds = run.lockedSeconds.merge(key, 1, Integer::sum);
                if (!partyInside || seconds > LOCK_LIMIT_SECONDS) {
                    // Nobody left to fight (they died or left), or a mob hides out of reach: never trap anyone
                    openDoors(level, run, cell);
                    if (seconds > LOCK_LIMIT_SECONDS) {
                        run.lockedSeconds.put(key, seconds); // and do not close this room again
                    }
                    continue;
                }
                closeDoors(level, run, cell, tier);
                if (seconds > 60) {
                    for (Mob mob : alive) {
                        mob.addEffect(new net.minecraft.world.effect.MobEffectInstance(
                                net.minecraft.world.effect.MobEffects.GLOWING, 40, 0, false, false));
                    }
                }
            }
        }
    }

    /** Longest time the doors of a room stay closed; then they open even with mobs left. */
    private static final int LOCK_LIMIT_SECONDS = 300;

    /** All mobs of a room are dead: open its doors and its vault. */
    private void clearRoom(ServerLevel level, DungeonRun run, RunLayout.Cell cell) {
        run.cleared.add(cell.key());
        boolean wasLocked = run.locked.contains(cell.key());
        openDoors(level, run, cell);
        boolean vault = !run.layout.markers(level.getServer().getStructureManager(), cell, RoomTemplates.TREASURE)
                .isEmpty();
        if (!wasLocked && !vault) {
            return;
        }
        AABB reach = RoomGeometry.inside(run.layout, cell).inflate(8);
        for (ServerPlayer player : onlineMembers(level, run)) {
            if (reach.contains(player.position())) {
                player.displayClientMessage(Component.translatable(vault ? "message.ctcdungeons.vault_open"
                        : "message.ctcdungeons.room_cleared").withStyle(ChatFormatting.GREEN), true);
                level.playSound(null, player.blockPosition(), net.minecraft.sounds.SoundEvents.IRON_DOOR_OPEN,
                        net.minecraft.sounds.SoundSource.BLOCKS, 1F, 0.8F);
            }
        }
        setDirty();
    }

    /** Fills the doorways of a locked room with bars, leaving out blocks where someone stands. */
    private void closeDoors(ServerLevel level, DungeonRun run, RunLayout.Cell cell, TierDef tier) {
        TierDef.ZoneDef zone = tier.zone(cell.zone());
        BlockState door = (zone == null ? TunnelTheme.STONE : TunnelTheme.byName(zone.tunnel())).door();
        for (BlockPos pos : RoomGeometry.doorways(run.layout, cell)) {
            if (level.getBlockState(pos).isAir()
                    && level.getEntitiesOfClass(LivingEntity.class, new AABB(pos)).isEmpty()) {
                level.setBlockAndUpdate(pos, Block.updateFromNeighbourShapes(door, level, pos));
            }
        }
    }

    /** Takes the bars out of the doorways of a room. */
    private void openDoors(ServerLevel level, DungeonRun run, RunLayout.Cell cell) {
        run.locked.remove(cell.key());
        run.lockedSeconds.remove(cell.key());
        for (BlockPos pos : RoomGeometry.doorways(run.layout, cell)) {
            if (!level.getBlockState(pos).isAir()) {
                level.setBlockAndUpdate(pos, Blocks.AIR.defaultBlockState());
            }
        }
        setDirty();
    }

    /** At half health the boss calls its minions, once. */
    private void callMinions(ServerLevel level, DungeonRun run, TierDef tier, RunLayout.Cell cell) {
        if (run.bossMinions <= 0 || run.bossId == null || run.bossKilled
                || !(level.getEntity(run.bossId) instanceof LivingEntity boss)
                || boss.getHealth() > boss.getMaxHealth() / 2) {
            return;
        }
        int count = run.bossMinions;
        run.bossMinions = 0;
        List<BlockPos> spots = run.layout.markers(level.getServer().getStructureManager(), cell, RoomTemplates.MOB);
        if (spots.isEmpty()) {
            spots = List.of(boss.blockPosition());
        }
        int players = partySize(level, run, tier);
        for (int i = 0; i < count && run.mobs.size() < Config.MAX_MOBS_PER_RUN.get(); i++) {
            TierDef.WeightedId entry = TierDef.pick(tier.mobs(cell.zone()), random);
            if (entry != null) {
                spawn(level, run, entry.id(), spots.get(random.nextInt(spots.size())),
                        tier.healthMultiplier() * scaling(tier, players, false, true),
                        tier.damageMultiplier() * scaling(tier, players, false, false), 0F, cell.key());
            }
        }
        for (ServerPlayer player : onlineMembers(level, run)) {
            player.displayClientMessage(Component.translatable("message.ctcdungeons.boss_minions", boss.getDisplayName())
                    .withStyle(ChatFormatting.RED), true);
        }
        setDirty();
    }

    /** For the self test: closes and opens the doors of a room; returns what went wrong, or null. */
    String testDoors(ServerLevel level, DungeonRun run, RunLayout.Cell cell) {
        TierDef tier = DungeonData.of(run.layout);
        List<BlockPos> doorways = RoomGeometry.doorways(run.layout, cell);
        if (tier == null || doorways.isEmpty()) {
            return "room " + cell.template() + " has no doorways";
        }
        run.locked.add(cell.key());
        closeDoors(level, run, cell, tier);
        long closed = doorways.stream().filter(pos -> !level.getBlockState(pos).isAir()).count();
        boolean guarded = isGuarded(level, doorways.get(0));
        openDoors(level, run, cell);
        long open = doorways.stream().filter(pos -> level.getBlockState(pos).isAir()).count();
        if (closed != doorways.size()) {
            return "the doors of " + cell.template() + " closed " + closed + " of " + doorways.size() + " blocks";
        }
        if (!guarded) {
            return "the closed doors of " + cell.template() + " are not protected";
        }
        return open == doorways.size() ? null : "the doors of " + cell.template() + " did not open again";
    }

    /** Whether players may not take this block: closed doors, and the vault chests of rooms not yet cleared. */
    public boolean isGuarded(ServerLevel level, BlockPos pos) {
        DungeonRun run = runs.get(Slots.slotAt(pos.getX(), pos.getZ()));
        if (run == null || run.layout.isArena() || run.layout.dimension() != level.dimension()) {
            return false;
        }
        RunLayout.Cell cell = run.layout.cellAt(pos);
        if (cell == null || cell.type() == RoomType.START) {
            return false;
        }
        if (run.locked.contains(cell.key()) && RoomGeometry.doorways(run.layout, cell).contains(pos)) {
            return true;
        }
        return isVault(level, run, cell, pos);
    }

    /** Whether the block is a treasure chest of a room whose mobs still live. */
    public boolean isLockedVault(ServerLevel level, BlockPos pos) {
        DungeonRun run = runs.get(Slots.slotAt(pos.getX(), pos.getZ()));
        if (run == null || run.layout.isArena() || run.layout.dimension() != level.dimension()) {
            return false;
        }
        RunLayout.Cell cell = run.layout.cellAt(pos);
        return cell != null && cell.type() != RoomType.START && isVault(level, run, cell, pos);
    }

    private boolean isVault(ServerLevel level, DungeonRun run, RunLayout.Cell cell, BlockPos pos) {
        return !run.cleared.contains(cell.key()) && !run.bossKilled
                && run.layout.markers(level.getServer().getStructureManager(), cell, RoomTemplates.TREASURE).contains(pos);
    }

    /** Spawns the boss of a run, or completes the run when no boss can spawn. */
    private void spawnBoss(ServerLevel level, DungeonRun run, TierDef tier, BlockPos spot, int zone) {
        TierDef.BossDef boss = tier.pickBoss(random);
        int players = partySize(level, run, tier);
        Entity entity = boss == null ? null
                : spawn(level, run, boss.entity(), spot, 1F, boss.damageMultiplier() * scaling(tier, players, true, false),
                boss.health() * scaling(tier, players, true, true), zone);
        if (entity instanceof LivingEntity living && boss.scale() != 1F) {
            AttributeInstance scale = living.getAttribute(Attributes.SCALE);
            if (scale != null) {
                scale.setBaseValue(boss.scale());
            }
        }
        if (entity != null) {
            entity.getPersistentData().putBoolean(DungeonRun.BOSS_TAG, true);
            entity.setCustomName(boss.name().map(name -> name.copy().withStyle(ChatFormatting.RED)).orElseGet(() ->
                    Component.translatable("entity.ctcdungeons.boss", entity.getType().getDescription())
                            .withStyle(ChatFormatting.RED)));
            entity.setCustomNameVisible(true);
            run.bossId = entity.getUUID();
            run.bossMinions = run.layout.isArena() ? 0 : boss.minions();
            for (ServerPlayer player : onlineMembers(level, run)) {
                player.connection.send(new ClientboundSetTitleTextPacket(
                        Component.translatable("title.ctcdungeons.boss").withStyle(ChatFormatting.RED)));
            }
        } else {
            // No boss can spawn: do not leave the party stuck until the timer ends
            CtcDungeons.LOGGER.error("Dungeon {} has no boss that can spawn", run.layout.dungeon());
            complete(level, run, Vec3.atCenterOf(spot));
        }
        updateBars(level, run);
    }

    /**
     * Spawns one mob of a run.
     *
     * @param health fixed max health, or 0 to scale the mob's own health by {@code healthMultiplier}
     * @param zone   arena zone the mob belongs to, or -1
     */
    private Entity spawn(ServerLevel level, DungeonRun run, ResourceLocation id, BlockPos pos, float healthMultiplier,
                         float damageMultiplier, float health, int zone) {
        Optional<EntityType<?>> type = BuiltInRegistries.ENTITY_TYPE.getOptional(id);
        Entity entity = type.isEmpty() ? null : type.get().create(level);
        if (entity == null) {
            CtcDungeons.LOGGER.warn("Dungeon mob {} cannot be created", id);
            return null;
        }
        entity.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, random.nextFloat() * 360F, 0F);
        if (entity instanceof Mob mob) {
            // Keep the test complex zombie-only, including on hard difficulty (no chicken mounts or reinforcements).
            boolean crew = run.layout.dungeon().equals(CtcDungeons.id("dungeon")) && mob.getType() == EntityType.ZOMBIE;
            EventHooks.finalizeMobSpawn(mob, level, level.getCurrentDifficultyAt(pos), MobSpawnType.EVENT,
                    crew ? new net.minecraft.world.entity.monster.Zombie.ZombieGroupData(false, false) : null);
            if (crew) {
                AttributeInstance reinforcements = mob.getAttribute(Attributes.SPAWN_REINFORCEMENTS_CHANCE);
                if (reinforcements != null) {
                    reinforcements.removeModifiers();
                    reinforcements.setBaseValue(0);
                }
            }
            mob.setPersistenceRequired();
            AttributeInstance maxHealth = mob.getAttribute(Attributes.MAX_HEALTH);
            if (maxHealth != null) {
                if (health > 0F) {
                    maxHealth.setBaseValue(health);
                } else {
                    scale(maxHealth, healthMultiplier);
                }
                mob.setHealth(mob.getMaxHealth());
            }
            scale(mob.getAttribute(Attributes.ATTACK_DAMAGE), damageMultiplier);
        }
        // Riders (spider jockeys) come along and count as mobs of the run too
        List<Entity> all = entity.getSelfAndPassengers().toList();
        all.forEach(each -> {
            each.getPersistentData().putLong(DungeonRun.RUN_TAG, run.id());
            if (zone >= 0) {
                each.getPersistentData().putInt(DungeonRun.ZONE_TAG, zone);
            }
        });
        if (!level.tryAddFreshEntityWithPassengers(entity)) {
            return null;
        }
        all.forEach(each -> run.mobs.add(each.getUUID()));
        return entity;
    }

    private static void scale(AttributeInstance attribute, float multiplier) {
        if (attribute != null && multiplier != 1F) {
            attribute.addOrReplacePermanentModifier(new AttributeModifier(SCALE_MODIFIER, multiplier - 1F,
                    AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
        }
    }

    /** Called when any entity dies; does nothing unless it is a mob of a run. */
    public void onMobDeath(LivingEntity entity) {
        CompoundTag data = entity.getPersistentData();
        if (!data.contains(DungeonRun.RUN_TAG) || !(entity.level() instanceof ServerLevel level)) {
            return;
        }
        DungeonRun run = runById(data.getLong(DungeonRun.RUN_TAG));
        if (run == null) {
            return;
        }
        run.mobs.remove(entity.getUUID());
        if (data.contains(DungeonRun.ELITE_TAG)) {
            ResourceLocation table = ResourceLocation.tryParse(data.getString(DungeonRun.ELITE_TAG));
            if (table != null && !data.getString(DungeonRun.ELITE_TAG).isEmpty()) {
                dropLoot(level, table, entity.position(), 1);
            }
        }
        if (data.getBoolean(DungeonRun.BOSS_TAG) && !run.bossKilled) {
            complete(level, run, entity.position());
        }
    }

    /** The boss is dead: drop its loot, open the exit and start the exit countdown. */
    private void complete(ServerLevel level, DungeonRun run, Vec3 position) {
        run.bossKilled = true;
        run.state = DungeonRun.State.COMPLETE;
        run.exitTicks = Config.EXIT_DELAY_SECONDS.get() * 20;
        if (run.layout.isArena()) {
            // A flying boss often dies off the asteroid: its loot would drift away into space
            position = Vec3.atBottomCenterOf(run.layout.arena().boss().top());
        }
        TierDef tier = DungeonData.of(run.layout);
        if (tier != null) {
            // One share of the boss loot for every player who fought it
            dropLoot(level, tier.bossLoot(), position, Math.max(1, onlineMembers(level, run).size()));
        }
        // The fight is over: the remaining mobs go, so players can collect the loot in peace
        for (UUID mob : run.mobs) {
            Entity entity = level.getEntity(mob);
            if (entity != null && entity.isAlive()) {
                entity.discard();
            }
        }
        run.mobs.clear();
        RunLayout.Cell cell = run.layout.first(RoomType.BOSS);
        if (cell != null && !run.layout.isArena()) {
            run.cleared.add(cell.key());
            openDoors(level, run, cell);
        }
        if (run.layout.isArena()) {
            level.setBlockAndUpdate(run.layout.arena().boss().top().offset(0, 0, 3),
                    CtcDungeons.DUNGEON_EXIT.get().defaultBlockState());
        } else if (cell != null) {
            List<BlockPos> exits = run.layout.markers(level.getServer().getStructureManager(), cell, RoomTemplates.EXIT);
            BlockPos exit = exits.isEmpty() ? BlockPos.containing(position) : exits.get(0);
            level.setBlockAndUpdate(exit, CtcDungeons.DUNGEON_EXIT.get().defaultBlockState());
        }
        TierDef dungeon = DungeonData.of(run.layout);
        if (dungeon != null && dungeon.advancement().isPresent()) {
            grantAdvancement(level, run, dungeon.advancement().get());
        }
        for (ServerPlayer player : onlineMembers(level, run)) {
            player.connection.send(new ClientboundSetTitleTextPacket(
                    Component.translatable("title.ctcdungeons.victory").withStyle(ChatFormatting.GREEN)));
            player.sendSystemMessage(Component.translatable("message.ctcdungeons.victory",
                    Config.EXIT_DELAY_SECONDS.get()));
            if (dungeon != null && dungeon.briefing().isPresent()) {
                giveRewards(player, dungeon.briefing().get());
            }
        }
        updateBars(level, run);
        setDirty();
    }

    /**
     * Gives a player the rewards the entry screen promised, and says so. What does not fit in the inventory drops at
     * the player's feet, for that player only, with a warning.
     */
    private static void giveRewards(ServerPlayer player, BriefingDef briefing) {
        MutableComponent given = Component.empty();
        MutableComponent dropped = Component.empty();
        boolean anyGiven = false;
        boolean anyDropped = false;
        for (BriefingDef.Reward reward : briefing.rewards()) {
            Item item = BuiltInRegistries.ITEM.getOptional(reward.id()).orElse(null);
            if (item == null) {
                continue; // from a mod that is not installed: the entry screen did not show it either
            }
            ItemStack stack = new ItemStack(item, reward.count());
            Component name = stack.getHoverName();
            player.getInventory().add(stack); // takes what fits and leaves the rest in the stack
            int left = stack.getCount();
            if (left < reward.count()) {
                given.append(anyGiven ? ", " : "").append(Component.translatable("message.ctcdungeons.reward_entry",
                        reward.count() - left, name));
                anyGiven = true;
            }
            if (left > 0) {
                dropped.append(anyDropped ? ", " : "").append(Component.translatable(
                        "message.ctcdungeons.reward_entry", left, name));
                anyDropped = true;
                // Laid down, not thrown: it stays where the message says it is
                ItemEntity entity = new ItemEntity(player.level(), player.getX(), player.getY() + 0.25, player.getZ(),
                        stack.copy(), 0, 0, 0);
                entity.setNoPickUpDelay();
                entity.setTarget(player.getUUID()); // nobody else picks it up
                player.level().addFreshEntity(entity);
            }
        }
        if (anyGiven) {
            player.sendSystemMessage(Component.translatable("message.ctcdungeons.rewards_given", given)
                    .withStyle(ChatFormatting.GREEN));
        }
        if (anyDropped) {
            player.sendSystemMessage(Component.translatable("message.ctcdungeons.rewards_dropped", dropped)
                    .withStyle(ChatFormatting.RED));
            player.displayClientMessage(Component.translatable("message.ctcdungeons.inventory_full")
                    .withStyle(ChatFormatting.RED), true);
        }
        if (anyGiven || anyDropped) {
            player.inventoryMenu.broadcastChanges();
            player.playNotifySound(SoundEvents.PLAYER_LEVELUP, SoundSource.PLAYERS, 0.6F, 1.2F);
        }
    }

    /** Drops the items of a loot table at a position, rolled that many times. */
    private static void dropLoot(ServerLevel level, ResourceLocation id, Vec3 position, int rolls) {
        LootTable table = level.getServer().reloadableRegistries()
                .getLootTable(ResourceKey.create(Registries.LOOT_TABLE, id));
        for (int roll = 0; roll < rolls; roll++) {
            LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, position)
                    .create(LootContextParamSets.CHEST);
            for (ItemStack stack : table.getRandomItems(params)) {
                ItemEntity item = new ItemEntity(level, position.x, position.y + 0.5, position.z, stack);
                item.setDefaultPickUpDelay();
                level.addFreshEntity(item);
            }
        }
    }

    /** Gives every member inside the run the dungeon's advancement, so that quests can check for the clear. */
    private void grantAdvancement(ServerLevel level, DungeonRun run, ResourceLocation id) {
        AdvancementHolder advancement = level.getServer().getAdvancements().get(id);
        if (advancement == null) {
            CtcDungeons.LOGGER.warn("Dungeon {} names advancement {}, which does not exist", run.layout.dungeon(), id);
            return;
        }
        for (ServerPlayer player : onlineMembers(level, run)) {
            AdvancementProgress progress = player.getAdvancements().getOrStartProgress(advancement);
            for (String criterion : progress.getRemainingCriteria()) {
                player.getAdvancements().award(advancement, criterion);
            }
        }
    }

    private List<ServerPlayer> onlineMembers(ServerLevel level, DungeonRun run) {
        List<ServerPlayer> players = new ArrayList<>();
        for (UUID member : run.members) {
            ServerPlayer player = level.getServer().getPlayerList().getPlayer(member);
            if (player != null && player.level() == level) {
                players.add(player);
            }
        }
        return players;
    }

    // ------------------------------------------------------------------ arenas

    /** Every 10 ticks for each member inside an arena: keep them in the box and open the zones they come near. */
    private void tickArenaMember(ServerLevel level, DungeonRun run, ServerPlayer player) {
        ArenaLayout arena = run.layout.arena();
        if (!player.isCreative() && !player.isSpectator()) {
            double outside = arena.distanceOutside(player.getX(), player.getY(), player.getZ());
            if (outside > BOUNDARY_TELEPORT || player.getY() < arena.minY()) {
                // Drifted off, or fell below the floor (pushing up would fight gravity forever): back to the
                // platform, with a small penalty
                BlockPos spawn = arena.spawn();
                player.stopRiding();
                player.teleportTo(level, spawn.getX() + 0.5, spawn.getY(), spawn.getZ() + 0.5, player.getYRot(), 0F);
                player.setDeltaMovement(Vec3.ZERO);
                player.fallDistance = 0F;
                player.hurt(level.damageSources().outOfBorder(), BOUNDARY_DAMAGE);
                player.displayClientMessage(Component.translatable("message.ctcdungeons.arena_returned")
                        .withStyle(ChatFormatting.RED), true);
                return;
            }
            if (outside > 0) {
                Vec3 back = Vec3.atCenterOf(arena.center()).subtract(player.position()).normalize().scale(0.6);
                player.setDeltaMovement(back);
                player.hurtMarked = true;
                player.displayClientMessage(Component.translatable("message.ctcdungeons.arena_edge")
                        .withStyle(ChatFormatting.YELLOW), true);
            }
        }
        for (int i = 0; i <= arena.bossIndex(); i++) {
            ArenaLayout.Zone zone = arena.zone(i);
            if (run.activated.contains(i)
                    || player.distanceToSqr(Vec3.atCenterOf(zone.center())) > square(zone.radius() + ZONE_TRIGGER)) {
                continue;
            }
            if (i == arena.bossIndex()) {
                int missing = arena.zonesToUnlockBoss() - run.cleared.size();
                if (missing > 0) {
                    player.displayClientMessage(Component.translatable("message.ctcdungeons.boss_locked", missing)
                            .withStyle(ChatFormatting.RED), true);
                    continue;
                }
            }
            activateZone(level, run, i);
        }
    }

    /** Opens a zone: its first wave, or for the boss zone the boss and its escort. */
    void activateZone(ServerLevel level, DungeonRun run, int index) {
        TierDef tier = DungeonData.of(run.layout);
        ArenaLayout arena = run.layout.arena();
        if (tier == null || !run.activated.add(index)) {
            return;
        }
        if (index == arena.bossIndex()) {
            spawnWave(level, run, tier, index, arena.def().zoneMobs() / 2);
            if (run.bossId == null && !run.bossKilled) {
                spawnBoss(level, run, tier, arena.boss().top(), index);
            }
        } else {
            run.wavesLeft.put(index, arena.def().waves() - 1);
            spawnWave(level, run, tier, index, arena.def().zoneMobs());
        }
        setDirty();
    }

    private void spawnWave(ServerLevel level, DungeonRun run, TierDef tier, int index, int count) {
        ArenaLayout.Zone zone = run.layout.arena().zone(index);
        int room = Math.min(count, Config.MAX_MOBS_PER_RUN.get() - run.mobs.size());
        int spread = Math.max(1, zone.plateauRadius() * 2 / 3);
        for (int i = 0; i < room; i++) {
            TierDef.WeightedId entry = TierDef.pick(tier.mobs(), random);
            if (entry == null) {
                break;
            }
            BlockPos spot = zone.top().offset(random.nextInt(2 * spread + 1) - spread, 0,
                    random.nextInt(2 * spread + 1) - spread);
            Entity entity = spawn(level, run, entry.id(), spot, tier.healthMultiplier(), tier.damageMultiplier(), 0F,
                    index);
            if (entity != null && entity.getBbHeight() > 2.5F) {
                entity.teleportTo(entity.getX(), entity.getY() + 6, entity.getZ()); // ghasts float above the plateau
            }
        }
        run.lastWave.put(index, level.getServer().getTickCount());
    }

    /** Once a second for an arena run: next waves, cleared zones, and mobs that strayed or lost their target. */
    private void tickArena(MinecraftServer server, ServerLevel level, DungeonRun run) {
        ArenaLayout arena = run.layout.arena();
        TierDef tier = DungeonData.of(run.layout);
        Map<Integer, Integer> alive = new HashMap<>();
        List<ServerPlayer> players = onlineMembers(level, run);
        for (UUID uuid : new ArrayList<>(run.mobs)) {
            Entity entity = level.getEntity(uuid);
            if (entity == null) {
                continue; // in an unloaded chunk; it counts again once loaded
            }
            if (!entity.isAlive()) {
                run.mobs.remove(uuid);
                continue;
            }
            int index = entity.getPersistentData().getInt(DungeonRun.ZONE_TAG);
            if (index < 0 || index > arena.bossIndex()) {
                continue;
            }
            alive.merge(index, 1, Integer::sum);
            ArenaLayout.Zone zone = arena.zone(index);
            if (!arena.contains(entity.getX(), entity.getY(), entity.getZ())
                    || entity.distanceToSqr(Vec3.atCenterOf(zone.center())) > square(zone.radius() + LEASH)) {
                // Flying mobs drift off in open space, and ground mobs fall off: back to their zone
                BlockPos top = zone.top();
                entity.teleportTo(top.getX() + 0.5, top.getY() + (entity.getBbHeight() > 2.5F ? 6 : 0), top.getZ() + 0.5);
                entity.setDeltaMovement(Vec3.ZERO);
                entity.fallDistance = 0F;
            }
            if (entity instanceof Mob mob && (mob.getTarget() == null || !mob.getTarget().isAlive())) {
                // Ghasts only pick targets within a few blocks of their own height: help every mob find the party
                ServerPlayer nearest = null;
                for (ServerPlayer player : players) {
                    if (!player.isCreative() && !player.isSpectator() && player.distanceToSqr(mob) < square(TARGET_RANGE)
                            && (nearest == null || player.distanceToSqr(mob) < nearest.distanceToSqr(mob))) {
                        nearest = player;
                    }
                }
                if (nearest != null) {
                    mob.setTarget(nearest);
                }
            }
        }
        int now = server.getTickCount();
        for (int i = 0; i < arena.zones().size(); i++) {
            if (!run.activated.contains(i) || run.cleared.contains(i)) {
                continue;
            }
            int left = run.wavesLeft.getOrDefault(i, 0);
            int count = alive.getOrDefault(i, 0);
            if (left > 0 && tier != null && (count <= arena.def().zoneMobs() / 3
                    || now - run.lastWave.getOrDefault(i, now) > WAVE_INTERVAL)) {
                run.wavesLeft.put(i, left - 1);
                spawnWave(level, run, tier, i, arena.def().zoneMobs());
            } else if (left <= 0 && count == 0 && level.isPositionEntityTicking(arena.zone(i).top())) {
                run.cleared.add(i);
                int cleared = run.cleared.size();
                for (ServerPlayer player : players) {
                    player.displayClientMessage(Component.translatable("message.ctcdungeons.zone_cleared", cleared,
                            arena.zones().size()).withStyle(ChatFormatting.GREEN), false);
                    if (cleared == arena.zonesToUnlockBoss()) {
                        player.connection.send(new ClientboundSetTitleTextPacket(
                                Component.translatable("title.ctcdungeons.boss_open").withStyle(ChatFormatting.RED)));
                    }
                }
                setDirty();
            }
        }
    }

    /**
     * A run mob fell into the void. Cancelling its death alone would leave it at zero health and remove it a second
     * later without any event, so it is healed and put back in its zone instead.
     *
     * @return true when the mob was saved
     */
    public boolean rescueFallenMob(LivingEntity entity) {
        CompoundTag data = entity.getPersistentData();
        DungeonRun run = data.contains(DungeonRun.RUN_TAG) ? runById(data.getLong(DungeonRun.RUN_TAG)) : null;
        if (run == null) {
            return false;
        }
        BlockPos home;
        if (run.layout.isArena()) {
            int index = data.getInt(DungeonRun.ZONE_TAG);
            ArenaLayout arena = run.layout.arena();
            home = index >= 0 && index <= arena.bossIndex() ? arena.zone(index).top() : arena.spawn();
        } else {
            home = startSpawn(entity.getServer(), run);
        }
        entity.setHealth(entity.getMaxHealth());
        entity.deathTime = 0;
        entity.fallDistance = 0F;
        entity.setDeltaMovement(Vec3.ZERO);
        entity.teleportTo(home.getX() + 0.5, home.getY() + (entity.getBbHeight() > 2.5F ? 6 : 0), home.getZ() + 0.5);
        return true;
    }

    private static double square(double value) {
        return value * value;
    }

    // ------------------------------------------------------------------ leaving and ending

    /** Takes the player out of their run at the end of this tick. Safe to call from inside damage handling. */
    public void leaveLater(ServerPlayer player, LeaveReason reason) {
        pendingLeaves.putIfAbsent(player.getUUID(), reason);
    }

    /** Takes the player out of their run and sends them home. Does nothing for players without a run. */
    public void leave(ServerPlayer player, LeaveReason reason) {
        DungeonRun run = runOf(player.getUUID());
        if (run == null) {
            return;
        }
        run.members.remove(player.getUUID());
        run.timerBar.removePlayer(player);
        run.bossBar.removePlayer(player);
        if (isDungeon(player.level())) {
            sendHome(player, reason);
        }
        if (run.members.isEmpty() && !run.headless) {
            end(player.server, run, LeaveReason.ABORTED);
        }
        setDirty();
    }

    /** Ends a run: everyone still inside goes home and its mobs are removed. */
    public void end(MinecraftServer server, DungeonRun run, LeaveReason reason) {
        if (runs.remove(run.slot()) == null) {
            return;
        }
        ServerLevel level = level(server, run);
        for (UUID member : new ArrayList<>(run.members)) {
            ServerPlayer player = server.getPlayerList().getPlayer(member);
            if (player == null) {
                continue; // offline: sent home when they log in again
            }
            if (isDungeon(player.level())) {
                sendHome(player, reason);
            } else if (run.state == DungeonRun.State.PREPARING) {
                player.displayClientMessage(Component.translatable(LeaveReason.ABORTED.message), false);
            }
        }
        if (!run.refund.isEmpty() && run.activator != null) {
            // Nobody got in: the price goes back to the player who paid it, now or when they are next online and alive
            owed.computeIfAbsent(run.activator, uuid -> new ArrayList<>()).add(run.refund.copy());
            run.refund = ItemStack.EMPTY;
        }
        if (run.state == DungeonRun.State.PREPARING && run.activator != null && run.startedAt != null) {
            // A gate that allows one use per player (or one at all) should not count a run nobody entered
            ServerLevel gateLevel = server.getLevel(run.startedAt.dimension());
            if (gateLevel != null && gateLevel.isLoaded(run.startedAt.pos())
                    && gateLevel.getBlockEntity(run.startedAt.pos()) instanceof DungeonGateBlockEntity gate) {
                gate.unmarkUsed(run.activator);
            }
        }
        if (run.activator != null) {
            ServerPlayer payer = server.getPlayerList().getPlayer(run.activator);
            if (payer != null) {
                giveOwed(payer);
            }
        }
        if (level != null) {
            for (UUID mob : run.mobs) {
                Entity entity = level.getEntity(mob);
                if (entity != null) {
                    entity.discard();
                }
            }
        }
        run.members.clear();
        run.mobs.clear();
        run.timerBar.removeAllPlayers();
        run.bossBar.removeAllPlayers();
        DungeonLayouts.remove(run.slot());
        setDirty();
        CtcDungeons.LOGGER.info("Dungeon run ended: slot {}, {}", run.slot(), reason);
    }

    private void giveOwed(ServerPlayer player) {
        if (!player.isAlive() || !owed.containsKey(player.getUUID())) {
            return;
        }
        for (ItemStack key : owed.remove(player.getUUID())) {
            if (!key.isEmpty() && !player.getInventory().add(key)) {
                player.drop(key, false);
            }
        }
        setDirty();
    }

    /** Teleports a player from the dungeon dimension back to where they entered (or to the world spawn). */
    private void sendHome(ServerPlayer player, LeaveReason reason) {
        MinecraftServer server = player.server;
        ReturnPoint point = returnPoints.remove(player.getUUID());
        ServerLevel target = point == null ? null : server.getLevel(point.dimension());
        player.stopRiding();
        player.fallDistance = 0F;
        if (target != null && !isDungeon(target)) {
            player.teleportTo(target, point.x(), point.y(), point.z(), point.yaw(), point.pitch());
        } else {
            ServerLevel overworld = server.overworld();
            BlockPos spawn = overworld.getSharedSpawnPos();
            player.teleportTo(overworld, spawn.getX() + 0.5, spawn.getY(), spawn.getZ() + 0.5,
                    overworld.getSharedSpawnAngle(), 0F);
        }
        player.fallDistance = 0F;
        player.displayClientMessage(Component.translatable(reason.message), false);
        setDirty();
    }

    /** A player logged in: put them back on the bars of their run, or send them home if the run is gone. */
    public void onLogin(ServerPlayer player) {
        DungeonRun run = runOf(player.getUUID());
        if (isDungeon(player.level()) && run == null && !player.isCreative() && !player.isSpectator()) {
            sendHome(player, LeaveReason.STRAY);
        }
        giveOwed(player);
    }

    public void onLogout(ServerPlayer player) {
        for (DungeonRun run : runs.values()) {
            run.timerBar.removePlayer(player);
            run.bossBar.removePlayer(player);
        }
    }

    // ------------------------------------------------------------------ self test

    /** Starts the built-in end-to-end check; the result goes to the log and to {@code report}. */
    public Component startSelfTest(MinecraftServer server, ResourceLocation dungeon,
                                   java.util.function.Consumer<Component> report) {
        if (selfTest != null) {
            return Component.literal("A self test is already running");
        }
        Component error = start(server, dungeon, List.of(), ItemStack.EMPTY, true);
        if (error != null) {
            return error;
        }
        DungeonRun newest = null;
        for (DungeonRun run : runs.values()) {
            if (run.headless && run.state == DungeonRun.State.PREPARING) {
                newest = run;
            }
        }
        selfTest = new SelfTest(newest, report);
        return null;
    }

    // ------------------------------------------------------------------ saving

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        ListTag runList = new ListTag();
        for (DungeonRun run : runs.values()) {
            runList.add(run.save(registries));
        }
        tag.put("runs", runList);
        ListTag returnList = new ListTag();
        returnPoints.forEach((uuid, point) -> {
            CompoundTag entry = new CompoundTag();
            entry.putUUID("player", uuid);
            entry.putString("dimension", point.dimension().location().toString());
            entry.putDouble("x", point.x());
            entry.putDouble("y", point.y());
            entry.putDouble("z", point.z());
            entry.putFloat("yaw", point.yaw());
            entry.putFloat("pitch", point.pitch());
            returnList.add(entry);
        });
        tag.put("returnPoints", returnList);
        ListTag owedList = new ListTag();
        owed.forEach((uuid, items) -> {
            CompoundTag entry = new CompoundTag();
            entry.putUUID("player", uuid);
            ListTag stacks = new ListTag();
            items.stream().filter(stack -> !stack.isEmpty()).forEach(stack -> stacks.add(stack.save(registries)));
            entry.put("items", stacks);
            owedList.add(entry);
        });
        tag.put("owed", owedList);
        return tag;
    }

    private static DungeonManager load(CompoundTag tag, HolderLookup.Provider registries) {
        DungeonManager manager = new DungeonManager();
        for (Tag element : tag.getList("runs", Tag.TAG_COMPOUND)) {
            DungeonRun run = DungeonRun.load((CompoundTag) element, registries);
            // The chunks of every saved run survive the startup cleanup, so its slot is taken either way
            manager.usedSlots.add(run.slot());
            if ((!run.layout.isArena() && run.layout.first(RoomType.START) == null) || run.headless) {
                continue;
            }
            manager.runs.put(run.slot(), run);
            manager.usedSlots.add(run.slot());
            DungeonLayouts.put(run.layout);
        }
        for (Tag element : tag.getList("returnPoints", Tag.TAG_COMPOUND)) {
            CompoundTag entry = (CompoundTag) element;
            ResourceLocation dimension = ResourceLocation.tryParse(entry.getString("dimension"));
            if (dimension != null && entry.hasUUID("player")) {
                manager.returnPoints.put(entry.getUUID("player"), new ReturnPoint(
                        ResourceKey.create(Registries.DIMENSION, dimension), entry.getDouble("x"), entry.getDouble("y"),
                        entry.getDouble("z"), entry.getFloat("yaw"), entry.getFloat("pitch")));
            }
        }
        for (Tag element : tag.getList("owed", Tag.TAG_COMPOUND)) {
            CompoundTag entry = (CompoundTag) element;
            if (entry.hasUUID("player")) {
                List<ItemStack> items = new ArrayList<>();
                for (Tag stack : entry.getList("items", Tag.TAG_COMPOUND)) {
                    ItemStack.parse(registries, stack).ifPresent(items::add);
                }
                manager.owed.put(entry.getUUID("player"), items);
            }
        }
        return manager;
    }
}
