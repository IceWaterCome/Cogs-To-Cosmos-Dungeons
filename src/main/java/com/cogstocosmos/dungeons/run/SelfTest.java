package com.cogstocosmos.dungeons.run;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.data.RoomType;
import com.cogstocosmos.dungeons.data.TierDef;
import com.cogstocosmos.dungeons.world.ArenaLayout;
import com.cogstocosmos.dungeons.world.RunLayout;
import com.cogstocosmos.dungeons.world.Slots;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.function.Consumer;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.level.block.Block;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.entity.RandomizableContainerBlockEntity;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.common.Tags;

/**
 * End-to-end check of a run without players ({@code /ctcdungeons selftest <tier>}): generates every room, then
 * checks rooms, tunnels, chests, ores, mob spawning, the boss kill and the exit. For an arena tier: the spawn
 * platform and its exit, every zone asteroid with its chest and ores, the zones' waves, the boss and the exit.
 *
 * <p>For developers and pack makers who add rooms or tiers: a failing line names what is wrong.
 */
final class SelfTest {
    private static final int TIMEOUT_TICKS = 20 * 120;
    /** Not saved with the world, unlike forced chunks: a test cut short by a shutdown leaves nothing loaded. */
    private static final TicketType<ChunkPos> TICKET =
            TicketType.create("ctcdungeons_selftest", Comparator.comparingLong(ChunkPos::toLong));

    private final DungeonRun run;
    private final Consumer<Component> report;
    private final List<String> failures = new ArrayList<>();
    private final Set<ChunkPos> forced = new LinkedHashSet<>();
    private int phase;
    private int ticks;
    private int chests;
    private int ores;
    private int mobs;

    SelfTest(DungeonRun run, Consumer<Component> report) {
        this.run = run;
        this.report = report;
    }

    /** @return true when the test is over */
    boolean tick(MinecraftServer server, DungeonManager manager) {
        ServerLevel level = DungeonManager.level(server, run);
        if (level == null) {
            say("Dungeon self test FAILED: the dimension of the run is missing");
            return true;
        }
        if (manager.run(run.slot()) != run) {
            return finish(server, level, manager, "the run ended before the test finished");
        }
        if (ticks++ > TIMEOUT_TICKS) {
            return finish(server, level, manager, "timed out in phase " + phase);
        }
        switch (phase) {
            case 0 -> {
                if (run.state == DungeonRun.State.ACTIVE && run.layout.isArena()) {
                    ArenaLayout arena = run.layout.arena();
                    load(level, arena.spawn(), 8);
                    for (int i = 0; i <= arena.bossIndex(); i++) {
                        load(level, arena.zone(i).center(), arena.zone(i).radius() + 4);
                    }
                    phase = 1;
                } else if (run.state == DungeonRun.State.ACTIVE) {
                    for (RunLayout.Cell cell : run.layout.cells()) {
                        ChunkPos first = new ChunkPos(new BlockPos(
                                Slots.cellOriginX(run.slot(), cell.x()), 0, Slots.cellOriginZ(run.slot(), cell.z())));
                        for (int dx = 0; dx < 3; dx++) {
                            for (int dz = 0; dz < 3; dz++) {
                                ChunkPos pos = new ChunkPos(first.x + dx, first.z + dz);
                                level.getChunkSource().addRegionTicket(TICKET, pos, 0, pos);
                                forced.add(pos);
                            }
                        }
                    }
                    phase = 1;
                }
            }
            case 1 -> {
                for (ChunkPos pos : forced) {
                    if (level.getChunkSource().getChunkNow(pos.x, pos.z) == null) {
                        return false;
                    }
                }
                if (run.layout.isArena()) {
                    checkArena(level);
                    for (int i = 0; i <= run.layout.arena().bossIndex(); i++) {
                        manager.activateZone(level, run, i);
                    }
                } else {
                    checkWorld(level);
                    RunLayout.Cell combat = run.layout.first(RoomType.COMBAT);
                    String doors = combat == null ? null : manager.testDoors(level, run, combat);
                    if (doors != null) {
                        failures.add(doors);
                    }
                    for (RunLayout.Cell cell : run.layout.cells()) {
                        if (cell.type() != RoomType.START && run.activated.add(cell.key())) {
                            manager.activateRoom(level, run, cell);
                        }
                    }
                }
                mobs = run.mobs.size();
                if (mobs == 0) {
                    failures.add("no mobs spawned (peaceful difficulty, or no mob markers)");
                }
                phase = 2;
            }
            case 2 -> {
                Entity boss = run.bossId == null ? null : level.getEntity(run.bossId);
                if (!(boss instanceof LivingEntity living)) {
                    return finish(server, level, manager, "the boss did not spawn");
                }
                living.kill();
                phase = 3;
            }
            default -> {
                if (run.state != DungeonRun.State.COMPLETE) {
                    failures.add("the run is not complete after the boss died");
                }
                if (run.layout.isArena()) {
                    BlockPos top = run.layout.arena().boss().top();
                    if (!level.getBlockState(top.offset(0, 0, 3)).is(CtcDungeons.DUNGEON_EXIT.get())) {
                        failures.add("no exit appeared on the boss asteroid");
                    }
                    if (level.getEntitiesOfClass(ItemEntity.class, new AABB(top).inflate(24)).isEmpty()) {
                        failures.add("the boss dropped no loot");
                    }
                    return finish(server, level, manager, null);
                }
                RunLayout.Cell bossCell = run.layout.first(RoomType.BOSS);
                if (count(level, bossCell, state -> state.is(CtcDungeons.DUNGEON_EXIT.get())) == 0) {
                    failures.add("no exit appeared in the boss room");
                }
                AABB bossRoom = cellBox(bossCell);
                if (level.getEntitiesOfClass(ItemEntity.class, bossRoom).isEmpty()) {
                    failures.add("the boss dropped no loot");
                }
                return finish(server, level, manager, null);
            }
        }
        return false;
    }

    private void checkWorld(ServerLevel level) {
        RunLayout.Cell start = run.layout.first(RoomType.START);
        if (count(level, start, state -> state.is(CtcDungeons.DUNGEON_EXIT.get())) == 0) {
            failures.add("the start room has no exit");
        }
        if (run.layout.first(RoomType.BOSS) == null) {
            failures.add("the layout has no boss room");
        }
        for (RunLayout.Cell cell : run.layout.cells()) {
            if (count(level, cell, state -> state.is(CtcDungeons.DUNGEON_STONE.get())) == 0) {
                failures.add("room " + cell.template() + " at " + cell.x() + "," + cell.z() + " did not generate");
            }
            int cellOres = count(level, cell, state -> state.is(Tags.Blocks.ORES));
            ores += cellOres;
            if (cell.type() == RoomType.ORE && cellOres == 0) {
                failures.add("ore room " + cell.template() + " has no ores");
            }
            chests += lootChests(level, cell);
            int x = Slots.cellOriginX(run.slot(), cell.x());
            int z = Slots.cellOriginZ(run.slot(), cell.z());
            int middle = Slots.TUNNEL_START + 2;
            int y = Slots.FLOOR_Y + 1;
            checkTunnel(level, cell, RunLayout.WEST, new BlockPos(x, y, z + middle));
            checkTunnel(level, cell, RunLayout.EAST, new BlockPos(x + Slots.CELL - 1, y, z + middle));
            checkTunnel(level, cell, RunLayout.NORTH, new BlockPos(x + middle, y, z));
            checkTunnel(level, cell, RunLayout.SOUTH, new BlockPos(x + middle, y, z + Slots.CELL - 1));
        }
        if (chests == 0) {
            failures.add("no chest with a loot table in the whole run");
        }
    }

    /** Keeps the chunks around a point loaded for the test. */
    private void load(ServerLevel level, BlockPos center, int radius) {
        ChunkPos from = new ChunkPos(center.offset(-radius, 0, -radius));
        ChunkPos to = new ChunkPos(center.offset(radius, 0, radius));
        for (int x = from.x; x <= to.x; x++) {
            for (int z = from.z; z <= to.z; z++) {
                ChunkPos pos = new ChunkPos(x, z);
                if (forced.add(pos)) {
                    level.getChunkSource().addRegionTicket(TICKET, pos, 0, pos);
                }
            }
        }
    }

    private void checkArena(ServerLevel level) {
        ArenaLayout arena = run.layout.arena();
        if (!level.getBlockState(arena.spawn().below()).is(CtcDungeons.DUNGEON_STONE.get())) {
            failures.add("no spawn platform under " + arena.spawn());
        }
        if (!level.getBlockState(arena.spawnExit()).is(CtcDungeons.DUNGEON_EXIT.get())) {
            failures.add("no exit on the spawn platform at " + arena.spawnExit());
        }
        if (arena.zones().size() < arena.def().zones()) {
            failures.add("only " + arena.zones().size() + " of " + arena.def().zones() + " zones fit in the arena");
        }
        Set<Block> oreBlocks = new HashSet<>();
        TierDef tier = DungeonData.of(run.layout);
        if (tier != null) {
            for (TierDef.WeightedId entry : tier.ores()) {
                Optional<Block> block = BuiltInRegistries.BLOCK.getOptional(entry.id());
                block.ifPresent(oreBlocks::add);
            }
        }
        for (int i = 0; i <= arena.bossIndex(); i++) {
            ArenaLayout.Zone zone = arena.zone(i);
            BlockPos top = zone.top();
            if (level.getBlockState(top.below()).isAir()) {
                failures.add("zone " + i + " has no ground under " + top);
            }
            if (i < arena.bossIndex()) {
                if (level.getBlockEntity(top) instanceof RandomizableContainerBlockEntity chest
                        && chest.getLootTable() != null) {
                    chests++;
                } else {
                    failures.add("zone " + i + " has no loot chest at " + top);
                }
            }
            int r = zone.radius();
            for (BlockPos pos : BlockPos.betweenClosed(zone.center().offset(-r, -r, -r), zone.center().offset(r, r, r))) {
                if (oreBlocks.contains(level.getBlockState(pos).getBlock())) {
                    ores++;
                }
            }
        }
        if (!oreBlocks.isEmpty() && arena.def().oreChance() > 0F && ores == 0) {
            failures.add("no ores in any zone asteroid");
        }
    }

    private void checkTunnel(ServerLevel level, RunLayout.Cell cell, int direction, BlockPos edge) {
        if ((cell.links() & direction) != 0 && !level.getBlockState(edge).isAir()) {
            failures.add("tunnel " + direction + " of cell " + cell.x() + "," + cell.z() + " is blocked at " + edge);
        }
    }

    private AABB cellBox(RunLayout.Cell cell) {
        int x = Slots.cellOriginX(run.slot(), cell.x());
        int z = Slots.cellOriginZ(run.slot(), cell.z());
        return new AABB(x, Slots.FLOOR_Y, z, x + Slots.CELL, Slots.FLOOR_Y + 32, z + Slots.CELL);
    }

    private int count(ServerLevel level, RunLayout.Cell cell, java.util.function.Predicate<BlockState> test) {
        if (cell == null) {
            return 0;
        }
        int found = 0;
        int x = Slots.cellOriginX(run.slot(), cell.x());
        int z = Slots.cellOriginZ(run.slot(), cell.z());
        for (BlockPos pos : BlockPos.betweenClosed(x, Slots.FLOOR_Y, z,
                x + Slots.CELL - 1, Slots.FLOOR_Y + 31, z + Slots.CELL - 1)) {
            if (test.test(level.getBlockState(pos))) {
                found++;
            }
        }
        return found;
    }

    private int lootChests(ServerLevel level, RunLayout.Cell cell) {
        int found = 0;
        int x = Slots.cellOriginX(run.slot(), cell.x());
        int z = Slots.cellOriginZ(run.slot(), cell.z());
        for (BlockPos pos : BlockPos.betweenClosed(x, Slots.FLOOR_Y, z,
                x + Slots.CELL - 1, Slots.FLOOR_Y + 31, z + Slots.CELL - 1)) {
            if (level.getBlockEntity(pos) instanceof RandomizableContainerBlockEntity chest && chest.getLootTable() != null) {
                found++;
            }
        }
        return found;
    }

    private boolean finish(MinecraftServer server, ServerLevel level, DungeonManager manager, String fatal) {
        if (fatal != null) {
            failures.add(fatal);
        }
        for (ChunkPos pos : forced) {
            level.getChunkSource().removeRegionTicket(TICKET, pos, 0, pos);
        }
        String summary;
        if (run.layout.isArena()) {
            summary = String.format("%s, arena in %s, %d zones, %d loot chests, %d ores in zones, %d mobs",
                    run.layout.dungeon(), run.layout.dimension().location(), run.layout.arena().zones().size(), chests,
                    ores, mobs);
        } else {
            StringBuilder types = new StringBuilder();
            for (RoomType type : RoomType.values()) {
                long rooms = run.layout.cells().stream().filter(cell -> cell.type() == type).count();
                types.append(' ').append(rooms).append(' ').append(type.getSerializedName());
            }
            int zoneCount = run.layout.cells().stream().mapToInt(RunLayout.Cell::zone).max().orElse(0) + 1;
            StringBuilder zones = new StringBuilder();
            for (int zone = 0; zone < zoneCount; zone++) {
                int index = zone;
                zones.append(zone == 0 ? "" : "/").append(run.layout.cells().stream().filter(cell -> cell.zone() == index).count());
            }
            summary = String.format("%s, %d rooms (%s; by zone %s), %d loot chests, %d ores, %d mobs",
                    run.layout.dungeon(), run.layout.cells().size(), types.toString().trim(), zones, chests, ores, mobs);
        }
        manager.end(server, run, DungeonManager.LeaveReason.ABORTED);
        if (failures.isEmpty()) {
            say("Dungeon self test PASSED: " + summary);
        } else {
            say("Dungeon self test FAILED: " + summary);
            failures.forEach(failure -> say("  - " + failure));
        }
        return true;
    }

    private void say(String text) {
        CtcDungeons.LOGGER.info(text);
        report.accept(Component.literal(text));
    }
}
