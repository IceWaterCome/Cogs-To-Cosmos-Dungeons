package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.data.ArenaDef;
import com.cogstocosmos.dungeons.data.TierDef;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;

/**
 * Builds the part of an arena that lies in one chunk: asteroids, the spawn platform, the zone asteroids and the boss
 * asteroid.
 *
 * <p>Everything is a pure function of the run seed and the block position, so every chunk agrees with its
 * neighbours no matter in which order or on which thread they generate. Random asteroids sit on two 3D grids (small
 * ones on 32-block cells, big ones on 128-block cells); an asteroid never reaches further than one cell from its own,
 * so a chunk only has to look at the cells around it.
 */
final class ArenaGenerator {
    /** How much the surface noise moves the edge of an asteroid, as a share of its radius. */
    private static final double ROUGHNESS = 0.28;
    /** Furthest an asteroid can reach, as a multiple of its radius (noise slightly exceeds 1). */
    private static final double REACH = 1.32;
    private static final long SALT_SMALL = 0x51A11L;
    private static final long SALT_BIG = 0xB16B16L;
    private static final long SALT_ORE = 0x0E0E0EL;

    private final WorldGenLevel level;
    private final ChunkAccess chunk;
    private final RunLayout layout;
    private final ArenaLayout arena;
    private final ArenaDef def;
    private final TierDef tier;
    private final int chunkMinX;
    private final int chunkMinZ;
    private final int chunkMaxX;
    private final int chunkMaxZ;
    private final BlockState shell;
    private final BlockState core;
    private final List<BlockState> ores = new ArrayList<>();
    private final List<Integer> oreWeights = new ArrayList<>();
    private int oreWeightTotal;
    private final BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();

    private ArenaGenerator(WorldGenLevel level, ChunkAccess chunk, RunLayout layout, TierDef tier) {
        this.level = level;
        this.chunk = chunk;
        this.layout = layout;
        this.arena = layout.arena();
        this.def = arena.def();
        this.tier = tier;
        ChunkPos chunkPos = chunk.getPos();
        this.chunkMinX = chunkPos.getMinBlockX();
        this.chunkMinZ = chunkPos.getMinBlockZ();
        this.chunkMaxX = chunkPos.getMaxBlockX();
        this.chunkMaxZ = chunkPos.getMaxBlockZ();
        this.shell = block(def.shell());
        this.core = block(def.core());
        if (tier != null) {
            for (TierDef.WeightedId entry : tier.ores()) {
                Optional<Block> ore = BuiltInRegistries.BLOCK.getOptional(entry.id());
                if (ore.isPresent() && ore.get() != Blocks.AIR) {
                    ores.add(ore.get().defaultBlockState());
                    oreWeights.add(entry.weight());
                    oreWeightTotal += entry.weight();
                }
            }
        }
    }

    static void place(WorldGenLevel level, ChunkAccess chunk, RunLayout layout, TierDef tier) {
        new ArenaGenerator(level, chunk, layout, tier).place();
    }

    private void place() {
        if (chunkMaxX < arena.minX() || chunkMinX > arena.maxX() || chunkMaxZ < arena.minZ() || chunkMinZ > arena.maxZ()) {
            return;
        }
        asteroids(ArenaDef.SMALL_CELL, def.asteroidDensity(), def.minRadius(), Math.max(def.minRadius(), def.maxRadius()),
                SALT_SMALL);
        asteroids(ArenaDef.BIG_CELL, def.bigChance(), def.bigMinRadius(),
                Math.max(def.bigMinRadius(), def.bigMaxRadius()), SALT_BIG);
        for (ArenaLayout.Zone zone : arena.zones()) {
            zone(zone, true);
        }
        zone(arena.boss(), false);
        spawnPlatform();
    }

    // ------------------------------------------------------------------ random asteroids

    private void asteroids(int cell, float chance, int minRadius, int maxRadius, long salt) {
        if (chance <= 0F) {
            return;
        }
        int fromI = Math.floorDiv(chunkMinX - cell, cell);
        int toI = Math.floorDiv(chunkMaxX + cell, cell);
        int fromK = Math.floorDiv(chunkMinZ - cell, cell);
        int toK = Math.floorDiv(chunkMaxZ + cell, cell);
        int fromJ = Math.floorDiv(arena.minY() - cell, cell);
        int toJ = Math.floorDiv(arena.maxY() + cell, cell);
        long seed = layout.seed();
        for (int i = fromI; i <= toI; i++) {
            for (int k = fromK; k <= toK; k++) {
                for (int j = fromJ; j <= toJ; j++) {
                    long h = hash(seed, i, j, k, salt);
                    if (unit(h) >= chance) {
                        continue;
                    }
                    int radius = minRadius + (int) Math.floorMod(hash(h, 1, 0, 0, salt), (long) (maxRadius - minRadius + 1));
                    int reach = Mth.ceil(radius * REACH);
                    BlockPos center = new BlockPos(
                            i * cell + (int) Math.floorMod(hash(h, 2, 0, 0, salt), (long) cell),
                            j * cell + (int) Math.floorMod(hash(h, 3, 0, 0, salt), (long) cell),
                            k * cell + (int) Math.floorMod(hash(h, 4, 0, 0, salt), (long) cell));
                    if (allowed(center, reach)) {
                        asteroid(center, radius, reach, i * 31 + j * 17 + k * 23);
                    }
                }
            }
        }
    }

    /** Whether an asteroid fits in the box and keeps clear of the spawn, the zones and the boss zone. */
    private boolean allowed(BlockPos center, int reach) {
        if (center.getX() - reach < arena.minX() || center.getX() + reach > arena.maxX()
                || center.getY() - reach < arena.minY() || center.getY() + reach > arena.maxY()
                || center.getZ() - reach < arena.minZ() || center.getZ() + reach > arena.maxZ()) {
            return false;
        }
        if (!ArenaLayout.apart(center, reach, arena.spawn(), 8, ArenaLayout.CLEARANCE)
                || !ArenaLayout.apart(center, reach, arena.boss().center(), arena.boss().radius(), ArenaLayout.CLEARANCE)) {
            return false;
        }
        for (ArenaLayout.Zone zone : arena.zones()) {
            if (!ArenaLayout.apart(center, reach, zone.center(), zone.radius(), ArenaLayout.CLEARANCE)) {
                return false;
            }
        }
        return true;
    }

    private void asteroid(BlockPos center, int radius, int reach, int noiseOffset) {
        int fromX = Math.max(center.getX() - reach, chunkMinX);
        int toX = Math.min(center.getX() + reach, chunkMaxX);
        int fromZ = Math.max(center.getZ() - reach, chunkMinZ);
        int toZ = Math.min(center.getZ() + reach, chunkMaxZ);
        if (fromX > toX || fromZ > toZ) {
            return;
        }
        int fromY = center.getY() - reach;
        int toY = center.getY() + reach;
        double inverse = 1.0 / radius;
        for (int x = fromX; x <= toX; x++) {
            for (int z = fromZ; z <= toZ; z++) {
                for (int y = fromY; y <= toY; y++) {
                    double dx = x - center.getX();
                    double dy = y - center.getY();
                    double dz = z - center.getZ();
                    double distance = Math.sqrt(dx * dx + dy * dy + dz * dz) * inverse;
                    if (distance >= REACH) {
                        continue;
                    }
                    double edge = 1.0 - ROUGHNESS * arena.roughness(x + noiseOffset, y + noiseOffset, z + noiseOffset);
                    double depth = distance / edge;
                    if (depth < 1.0) {
                        set(x, y, z, depth > 0.7 ? shell : rock(x, y, z, def.oreChance()));
                    }
                }
            }
        }
    }

    // ------------------------------------------------------------------ zones and spawn

    /** A sphere cut flat at the top, with lamps in the plateau and, for combat zones, a loot chest in the middle. */
    private void zone(ArenaLayout.Zone zone, boolean chest) {
        BlockPos center = zone.center();
        int radius = zone.radius();
        int top = zone.topY();
        int fromX = Math.max(center.getX() - radius, chunkMinX);
        int toX = Math.min(center.getX() + radius, chunkMaxX);
        int fromZ = Math.max(center.getZ() - radius, chunkMinZ);
        int toZ = Math.min(center.getZ() + radius, chunkMaxZ);
        if (fromX > toX || fromZ > toZ) {
            return;
        }
        BlockState lamp = CtcDungeons.DUNGEON_LAMP.get().defaultBlockState();
        int lampOffset = radius / 2;
        for (int x = fromX; x <= toX; x++) {
            for (int z = fromZ; z <= toZ; z++) {
                for (int y = center.getY() - radius; y <= top; y++) {
                    double dx = x - center.getX();
                    double dy = y - center.getY();
                    double dz = z - center.getZ();
                    double distance = Math.sqrt(dx * dx + dy * dy + dz * dz);
                    if (distance > radius) {
                        continue;
                    }
                    boolean lampSpot = y == top && ((Math.abs(dx) == lampOffset && dz == 0)
                            || (Math.abs(dz) == lampOffset && dx == 0));
                    if (lampSpot) {
                        set(x, y, z, lamp);
                    } else if (y == top || radius - distance < 1.5) {
                        set(x, y, z, shell);
                    } else {
                        // Zones are richer than plain asteroids: worth digging into after the fight
                        set(x, y, z, rock(x, y, z, Math.min(1F, def.oreChance() * 2F)));
                    }
                }
            }
        }
        BlockPos chestPos = zone.top();
        if (chest && inChunk(chestPos)) {
            level.setBlock(chestPos, Blocks.CHEST.defaultBlockState().setValue(ChestBlock.FACING, Direction.NORTH),
                    Block.UPDATE_CLIENTS);
            if (tier != null) {
                RandomizableContainer.setBlockEntityLootTable(level, RandomSource.create(layout.seed() ^ chestPos.asLong()),
                        chestPos, ResourceKey.create(Registries.LOOT_TABLE, tier.treasureLoot()));
            }
        }
    }

    /** A small round platform of dungeon stone with lamps, and the exit back home. */
    private void spawnPlatform() {
        BlockPos spawn = arena.spawn();
        BlockState stone = CtcDungeons.DUNGEON_STONE.get().defaultBlockState();
        BlockState lamp = CtcDungeons.DUNGEON_LAMP.get().defaultBlockState();
        for (int dx = -6; dx <= 6; dx++) {
            for (int dz = -6; dz <= 6; dz++) {
                if (dx * dx + dz * dz > 40) {
                    continue;
                }
                boolean lampSpot = (Math.abs(dx) == 5 && dz == 0) || (Math.abs(dz) == 5 && dx == 0);
                int x = spawn.getX() + dx;
                int z = spawn.getZ() + dz;
                if (x >= chunkMinX && x <= chunkMaxX && z >= chunkMinZ && z <= chunkMaxZ) {
                    set(x, spawn.getY() - 1, z, lampSpot ? lamp : stone);
                }
            }
        }
        BlockPos exit = arena.spawnExit();
        if (inChunk(exit)) {
            level.setBlock(exit, CtcDungeons.DUNGEON_EXIT.get().defaultBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    // ------------------------------------------------------------------ helpers

    /** Core rock, or ore with the given chance. */
    private BlockState rock(int x, int y, int z, float oreChance) {
        if (oreWeightTotal > 0 && oreChance > 0F) {
            long h = hash(layout.seed(), x, y, z, SALT_ORE);
            if (unit(h) < oreChance) {
                int roll = (int) Math.floorMod(h >>> 7, (long) oreWeightTotal);
                for (int i = 0; i < ores.size(); i++) {
                    roll -= oreWeights.get(i);
                    if (roll < 0) {
                        return ores.get(i);
                    }
                }
            }
        }
        return core;
    }

    private void set(int x, int y, int z, BlockState state) {
        if (y < chunk.getMinBuildHeight() || y >= chunk.getMaxBuildHeight()) {
            return;
        }
        chunk.setBlockState(pos.set(x, y, z), state, false);
    }

    private boolean inChunk(BlockPos p) {
        return p.getX() >= chunkMinX && p.getX() <= chunkMaxX && p.getZ() >= chunkMinZ && p.getZ() <= chunkMaxZ;
    }

    private static BlockState block(ResourceLocation id) {
        Optional<Block> block = BuiltInRegistries.BLOCK.getOptional(id);
        return block.isPresent() && block.get() != Blocks.AIR ? block.get().defaultBlockState()
                : Blocks.STONE.defaultBlockState();
    }

    /** SplitMix64 over the inputs: the same inputs always give the same value, on any thread. */
    static long hash(long seed, long a, long b, long c, long salt) {
        long h = seed ^ salt * 0x9E3779B97F4A7C15L;
        h = mix(h + a * 0xBF58476D1CE4E5B9L);
        h = mix(h + b * 0x94D049BB133111EBL);
        return mix(h + c * 0xD6E8FEB86659FD93L);
    }

    private static long mix(long z) {
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }

    /** A hash as a number in [0, 1). */
    private static double unit(long h) {
        return (h >>> 11) * 0x1.0p-53;
    }
}
