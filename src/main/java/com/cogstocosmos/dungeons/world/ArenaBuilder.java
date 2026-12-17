package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.data.ArenaDef;
import com.cogstocosmos.dungeons.data.TierDef;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;

/**
 * Plans an arena run on the server thread: the box inside the slot, the spawn platform at one end, the boss zone at
 * the other and the combat zones in between. Asteroids are not planned here; the chunk generator derives them from
 * the seed.
 */
public final class ArenaBuilder {
    /** Space kept free between the arena box and the slot edge, and between the box and the build limits. */
    private static final int EDGE = 32;
    private static final int VERTICAL_EDGE = 40;
    private static final int ATTEMPTS = 400;

    private ArenaBuilder() {
    }

    /** Returns the layout, or null when the dimension is too low for an arena. */
    public static RunLayout build(int slot, ResourceLocation id, TierDef tier, ArenaDef def, long seed,
                                  ResourceKey<Level> dimension, ServerLevel level) {
        int minX = Slots.originX(slot) + EDGE;
        int minZ = Slots.originZ(slot) + EDGE;
        int maxX = Slots.originX(slot) + Slots.SIZE - EDGE - 1;
        int maxZ = Slots.originZ(slot) + Slots.SIZE - EDGE - 1;
        int minY = level.getMinBuildHeight() + VERTICAL_EDGE;
        int maxY = level.getMaxBuildHeight() - VERTICAL_EDGE - 1;
        if (maxY - minY < 96) {
            return null;
        }
        RandomSource random = RandomSource.create(seed);
        int midY = (minY + maxY) / 2;
        int midZ = (minZ + maxZ) / 2;
        BlockPos spawn = new BlockPos(minX + 36, midY, midZ);

        int bossRadius = def.bossRadius();
        BlockPos bossCenter = new BlockPos(maxX - 36 - bossRadius,
                clamp(midY + random.nextInt(61) - 30, minY + bossRadius + 8, maxY - bossRadius - 8),
                clamp(midZ + random.nextInt(201) - 100, minZ + bossRadius + 8, maxZ - bossRadius - 8));
        ArenaLayout.Zone boss = new ArenaLayout.Zone(bossCenter, bossRadius);

        List<ArenaLayout.Zone> zones = new ArrayList<>();
        int radius = def.zoneRadius();
        for (int i = 0; i < def.zones(); i++) {
            for (int attempt = 0; attempt < ATTEMPTS; attempt++) {
                BlockPos center = new BlockPos(
                        minX + radius + 16 + random.nextInt(Math.max(1, maxX - minX - 2 * radius - 32)),
                        minY + radius + 16 + random.nextInt(Math.max(1, maxY - minY - 2 * radius - 32)),
                        minZ + radius + 16 + random.nextInt(Math.max(1, maxZ - minZ - 2 * radius - 32)));
                if (!ArenaLayout.apart(center, radius, spawn, 0, 48)
                        || !ArenaLayout.apart(center, radius, bossCenter, bossRadius, 40)) {
                    continue;
                }
                boolean free = true;
                for (ArenaLayout.Zone other : zones) {
                    free &= ArenaLayout.apart(center, radius, other.center(), other.radius(), 32);
                }
                if (free) {
                    zones.add(new ArenaLayout.Zone(center, radius));
                    break;
                }
            }
        }
        ArenaLayout arena = new ArenaLayout(def, minX, minY, minZ, maxX, maxY, maxZ, spawn, zones, boss, seed);
        return new RunLayout(slot, id, tier.tier(), seed, dimension, List.of(), arena);
    }

    private static int clamp(int value, int min, int max) {
        return Math.max(min, Math.min(max, value));
    }
}
