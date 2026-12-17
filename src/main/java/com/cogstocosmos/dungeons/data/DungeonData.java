package com.cogstocosmos.dungeons.data;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.world.RoomTemplates;
import com.cogstocosmos.dungeons.world.RunLayout;
import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.mojang.serialization.Codec;
import com.mojang.serialization.JsonOps;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.Consumer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import net.neoforged.neoforge.event.AddReloadListenerEvent;

/**
 * Datapack-driven dungeon definitions: tiers and the room pool.
 *
 * <p>Both snapshots are immutable and swapped as a whole on reload, so world generation threads can read them.
 */
public final class DungeonData {
    private static volatile Map<ResourceLocation, TierDef> dungeons = Map.of();
    /** For dungeon keys: the first dungeon (by id) of each tier number. */
    private static volatile Map<Integer, ResourceLocation> byTier = Map.of();
    private static volatile List<RoomDef> rooms = List.of();

    private DungeonData() {
    }

    public static void onAddReloadListeners(AddReloadListenerEvent event) {
        event.addListener(new Loader<>("ctcdungeons/tier", TierDef.CODEC, loaded -> {
            Map<Integer, ResourceLocation> numbers = new TreeMap<>();
            loaded.forEach((id, dungeon) -> numbers.putIfAbsent(dungeon.tier(), id));
            dungeons = Map.copyOf(loaded);
            byTier = Map.copyOf(numbers);
            CtcDungeons.LOGGER.info("Loaded {} dungeons", loaded.size());
        }));
        event.addListener(new Loader<>("ctcdungeons/room", RoomDef.CODEC, loaded -> {
            rooms = List.copyOf(loaded.values());
            RoomTemplates.clear();
            CtcDungeons.LOGGER.info("Loaded {} dungeon rooms", loaded.size());
        }));
    }

    /** The dungeon with that id, or null. */
    public static TierDef dungeon(ResourceLocation id) {
        return id == null ? null : dungeons.get(id);
    }

    /** All dungeons by id, sorted. */
    public static Map<ResourceLocation, TierDef> dungeons() {
        return dungeons;
    }

    /** Id of the dungeon a key of that tier starts, or null. */
    public static ResourceLocation idOfTier(int tier) {
        return byTier.get(tier);
    }

    /** The dungeon of a run; runs saved before dungeons had ids are found by their tier number. */
    public static TierDef of(RunLayout layout) {
        TierDef dungeon = dungeon(layout.dungeon());
        return dungeon != null || layout.dungeon() != null ? dungeon : dungeon(idOfTier(layout.tier()));
    }

    /** Rooms of one type that the tier may use. */
    public static List<RoomDef> rooms(RoomType type, int tier) {
        List<RoomDef> result = new ArrayList<>();
        for (RoomDef room : rooms) {
            if (room.type() == type && room.minTier() <= tier) {
                result.add(room);
            }
        }
        return result;
    }

    private static final class Loader<T> extends SimpleJsonResourceReloadListener {
        private final Codec<T> codec;
        private final Consumer<Map<ResourceLocation, T>> sink;

        Loader(String directory, Codec<T> codec, Consumer<Map<ResourceLocation, T>> sink) {
            super(new Gson(), directory);
            this.codec = codec;
            this.sink = sink;
        }

        @Override
        protected void apply(Map<ResourceLocation, JsonElement> files, ResourceManager manager, ProfilerFiller profiler) {
            Map<ResourceLocation, T> loaded = new TreeMap<>();
            // Sorted, so that weighted picks do not depend on file system order
            new TreeMap<>(files).forEach((id, json) -> codec.parse(JsonOps.INSTANCE, json)
                    .resultOrPartial(error -> CtcDungeons.LOGGER.error("Bad dungeon definition {}: {}", id, error))
                    .ifPresent(value -> loaded.put(id, value)));
            sink.accept(loaded);
        }
    }
}
