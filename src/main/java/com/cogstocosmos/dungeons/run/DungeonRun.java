package com.cogstocosmos.dungeons.run;

import com.cogstocosmos.dungeons.world.RunLayout;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.item.ItemStack;
import net.minecraft.nbt.IntArrayTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.world.BossEvent;

/** State of one dungeon run. Owned and changed only by {@link DungeonManager}, on the server thread. */
public final class DungeonRun {
    public enum State {
        /** The start room is still generating; players have not entered yet. */
        PREPARING,
        /** Players are inside and the timer runs. */
        ACTIVE,
        /** The boss is dead; players are sent home when the exit delay ends. */
        COMPLETE
    }

    /** Tag on the persistent data of every mob of a run; the value is {@link #id()}. */
    public static final String RUN_TAG = "ctcdungeons_run";
    /** Tag on the persistent data of the boss. */
    public static final String BOSS_TAG = "ctcdungeons_boss";
    /** Tag on the persistent data of arena mobs (the index of their zone) and room mobs (the key of their cell). */
    public static final String ZONE_TAG = "ctcdungeons_zone";
    /** Tag on the persistent data of elite mobs: the loot table they drop, or an empty string. */
    public static final String ELITE_TAG = "ctcdungeons_elite";

    final RunLayout layout;
    State state = State.PREPARING;
    int totalTicks;
    int ticksLeft;
    int exitTicks;
    int prepareTicks;
    /** Players of the run; offline players stay members until the run ends. */
    final Set<UUID> members = new HashSet<>();
    /** Cell keys of the rooms (or zone indexes of the arena) that already spawned their mobs. */
    final Set<Integer> activated = new HashSet<>();
    /** Arena: waves each zone still has to send, by zone index. */
    final Map<Integer, Integer> wavesLeft = new HashMap<>();
    /** Arena: zones whose waves are all dead. Rooms: cell keys of the rooms whose mobs are all dead. */
    final Set<Integer> cleared = new HashSet<>();
    /** Rooms: mobs of the second wave each room still has to send, by cell key. */
    final Map<Integer, Integer> pending = new HashMap<>();
    /** Rooms: cell keys of the rooms whose elite comes with the next wave. */
    final Set<Integer> elitePending = new HashSet<>();
    /** Rooms: cell keys of the rooms whose doors are closed until their mobs are dead. */
    final Set<Integer> locked = new HashSet<>();
    /** Mobs the boss calls at half health; 0 once it did (or never will). */
    int bossMinions;
    UUID bossId;
    boolean bossKilled;
    /** What the run cost (a gate's price), given back when it is cancelled before anyone entered. */
    ItemStack refund = ItemStack.EMPTY;
    /** The gate that started the run, whose use is taken back with the refund; null by command. */
    GlobalPos startedAt;
    /** The player who paid, who gets it back; null for runs started by command. */
    UUID activator;
    /** Runs without players (self test) are not ended for being empty. */
    boolean headless;

    // Not saved
    /** Living mobs of the run, for the mob cap. Empty again after a restart, which only loosens the cap. */
    final Set<UUID> mobs = new HashSet<>();
    /** Arena: server tick of the last wave of each zone. */
    final Map<Integer, Integer> lastWave = new HashMap<>();
    /** Rooms: seconds each locked room has been closed, for the safety valve that opens it. */
    final Map<Integer, Integer> lockedSeconds = new HashMap<>();
    final ServerBossEvent timerBar =
            new ServerBossEvent(Component.empty(), BossEvent.BossBarColor.BLUE, BossEvent.BossBarOverlay.PROGRESS);
    final ServerBossEvent bossBar =
            new ServerBossEvent(Component.empty(), BossEvent.BossBarColor.RED, BossEvent.BossBarOverlay.NOTCHED_10);

    DungeonRun(RunLayout layout) {
        this.layout = layout;
        this.bossBar.setVisible(false);
    }

    public int slot() {
        return layout.slot();
    }

    public int tier() {
        return layout.tier();
    }

    /** Identifies the run on its mobs. Slots are reused, seeds are not. */
    public long id() {
        return layout.seed();
    }

    public State state() {
        return state;
    }

    public RunLayout layout() {
        return layout;
    }

    public int ticksLeft() {
        return ticksLeft;
    }

    public Set<UUID> members() {
        return members;
    }

    CompoundTag save(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        if (!refund.isEmpty()) {
            tag.put("refund", refund.save(registries));
        }
        if (startedAt != null) {
            GlobalPos.CODEC.encodeStart(NbtOps.INSTANCE, startedAt).result().ifPresent(pos -> tag.put("startedAt", pos));
        }
        tag.put("layout", layout.save());
        tag.putString("state", state.name());
        tag.putInt("totalTicks", totalTicks);
        tag.putInt("ticksLeft", ticksLeft);
        tag.putInt("exitTicks", exitTicks);
        tag.putBoolean("bossKilled", bossKilled);
        tag.putBoolean("headless", headless);
        if (bossId != null) {
            tag.putUUID("boss", bossId);
        }
        if (activator != null) {
            tag.putUUID("activator", activator);
        }
        ListTag memberList = new ListTag();
        for (UUID member : members) {
            memberList.add(NbtUtils.createUUID(member));
        }
        tag.put("members", memberList);
        tag.putIntArray("activated", activated.stream().mapToInt(Integer::intValue).toArray());
        tag.putIntArray("cleared", cleared.stream().mapToInt(Integer::intValue).toArray());
        tag.putIntArray("elitePending", elitePending.stream().mapToInt(Integer::intValue).toArray());
        tag.putIntArray("locked", locked.stream().mapToInt(Integer::intValue).toArray());
        tag.putInt("bossMinions", bossMinions);
        CompoundTag pendingTag = new CompoundTag();
        pending.forEach((key, left) -> pendingTag.putInt(Integer.toString(key), left));
        tag.put("pending", pendingTag);
        CompoundTag waves = new CompoundTag();
        wavesLeft.forEach((zone, left) -> waves.putInt(Integer.toString(zone), left));
        tag.put("wavesLeft", waves);
        return tag;
    }

    static DungeonRun load(CompoundTag tag, HolderLookup.Provider registries) {
        DungeonRun run = new DungeonRun(RunLayout.load(tag.getCompound("layout")));
        try {
            run.state = State.valueOf(tag.getString("state"));
        } catch (IllegalArgumentException e) {
            run.state = State.ACTIVE;
        }
        run.totalTicks = tag.getInt("totalTicks");
        run.ticksLeft = tag.getInt("ticksLeft");
        run.exitTicks = tag.getInt("exitTicks");
        if (tag.contains("startedAt")) {
            run.startedAt = GlobalPos.CODEC.parse(NbtOps.INSTANCE, tag.get("startedAt")).result().orElse(null);
        }
        if (tag.contains("refund")) {
            run.refund = ItemStack.parse(registries, tag.getCompound("refund")).orElse(ItemStack.EMPTY);
        }
        run.bossKilled = tag.getBoolean("bossKilled");
        run.headless = tag.getBoolean("headless");
        if (tag.hasUUID("boss")) {
            run.bossId = tag.getUUID("boss");
        }
        if (tag.hasUUID("activator")) {
            run.activator = tag.getUUID("activator");
        }
        for (Tag member : tag.getList("members", Tag.TAG_INT_ARRAY)) {
            run.members.add(NbtUtils.loadUUID((IntArrayTag) member));
        }
        for (int key : tag.getIntArray("activated")) {
            run.activated.add(key);
        }
        for (int zone : tag.getIntArray("cleared")) {
            run.cleared.add(zone);
        }
        for (int key : tag.getIntArray("elitePending")) {
            run.elitePending.add(key);
        }
        for (int key : tag.getIntArray("locked")) {
            run.locked.add(key);
        }
        run.bossMinions = tag.getInt("bossMinions");
        CompoundTag pendingTag = tag.getCompound("pending");
        for (String key : pendingTag.getAllKeys()) {
            try {
                run.pending.put(Integer.parseInt(key), pendingTag.getInt(key));
            } catch (NumberFormatException ignored) {
                // not written by us
            }
        }
        CompoundTag waves = tag.getCompound("wavesLeft");
        for (String key : waves.getAllKeys()) {
            try {
                run.wavesLeft.put(Integer.parseInt(key), waves.getInt(key));
            } catch (NumberFormatException ignored) {
                // not written by us
            }
        }
        return run;
    }
}
