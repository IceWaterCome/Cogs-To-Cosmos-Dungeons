package com.cogstocosmos.dungeons.compat;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.run.DungeonManager;
import com.cogstocosmos.dungeons.run.DungeonRun;
import earth.terrarium.adastra.api.events.AdAstraEvents;
import earth.terrarium.adastra.common.config.AdAstraConfig;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;

/**
 * Hooks into Ad Astra, which gives the space dungeon dimensions their gravity, air, temperature and sky: those
 * dimensions are registered as Ad Astra planets by datapack ({@code data/ctcdungeons/planets}).
 *
 * <p>Only loaded when Ad Astra is installed.
 */
public final class AdAstraCompat {
    private AdAstraCompat() {
    }

    /** Called once from the mod constructor. */
    public static void register() {
        // The mobs of a run are its enemies: they should not choke or freeze in the planet's air
        AdAstraEvents.OxygenTickEvent.register((level, entity) -> !isRunMob(entity));
        AdAstraEvents.TemperatureTickEvent.register((level, entity) -> !isRunMob(entity));
    }

    private static boolean isRunMob(Entity entity) {
        return entity.getPersistentData().contains(DungeonRun.RUN_TAG);
    }

    /**
     * Adds every dungeon dimension to Ad Astra's {@code disabledPlanets}: they leave the planet selection of rockets
     * (and of the ctcships ship, which reads the same list), and Ad Astra refuses to land there. Their planet tier is
     * also out of reach of any rocket, and {@code EntityTravelToDimensionEvent} blocks every other way in.
     */
    public static void hideDungeonPlanets(MinecraftServer server) {
        Set<String> disabled = new LinkedHashSet<>();
        for (String id : AdAstraConfig.disabledPlanets.split(",")) {
            if (!id.isBlank()) {
                disabled.add(id.trim());
            }
        }
        List<String> added = new ArrayList<>();
        for (ServerLevel level : server.getAllLevels()) {
            String id = level.dimension().location().toString();
            if (DungeonManager.isDungeon(level) && disabled.add(id)) {
                added.add(id);
            }
        }
        if (!added.isEmpty()) {
            AdAstraConfig.disabledPlanets = String.join(",", disabled);
            CtcDungeons.LOGGER.info("Hid dungeon dimensions from Ad Astra's planet list: {}", added);
        }
    }
}
