package com.cogstocosmos.dungeons.run;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.world.Slots;
import java.io.IOException;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.storage.LevelResource;

/**
 * Deletes the saved chunks of finished runs.
 *
 * <p>Runs once per server start, before the dungeon dimension is loaded: region files are never touched while the
 * level has them open. A finished run only leaves files behind until the next start. A slot is one region file
 * (see {@link Slots}); the regions around it hold only the void chunks players had in view, and are kept while the
 * slot is in use.
 */
public final class StorageCleanup {
    private StorageCleanup() {
    }

    public static void run(MinecraftServer server) {
        Path root = server.getWorldPath(LevelResource.ROOT);
        Path dimensions = root.resolve("dimensions").resolve(CtcDungeons.MOD_ID);
        if (!Files.isDirectory(dimensions)) {
            return;
        }
        Map<String, Set<Integer>> activeSlots =
                readActiveSlots(root.resolve("data").resolve(DungeonManager.DATA_NAME + ".dat"));
        if (activeSlots == null) {
            return;
        }
        int deleted = 0;
        try (DirectoryStream<Path> folders = Files.newDirectoryStream(dimensions, Files::isDirectory)) {
            for (Path dimension : folders) {
                String id = CtcDungeons.MOD_ID + ":" + dimension.getFileName();
                deleted += clean(dimension, activeSlots.getOrDefault(id, Set.of()));
            }
        } catch (IOException e) {
            CtcDungeons.LOGGER.warn("Could not clean up {}", dimensions, e);
        }
        if (deleted > 0) {
            CtcDungeons.LOGGER.info("Deleted {} region files of finished dungeon runs", deleted);
        }
    }

    private static int clean(Path dimension, Set<Integer> activeSlots) {
        int deleted = 0;
        for (String folder : new String[] {"region", "entities", "poi"}) {
            Path directory = dimension.resolve(folder);
            if (!Files.isDirectory(directory)) {
                continue;
            }
            try (DirectoryStream<Path> files = Files.newDirectoryStream(directory, "r.*.*.mca")) {
                for (Path file : files) {
                    if (!belongsToActiveSlot(file.getFileName().toString(), activeSlots)) {
                        Files.deleteIfExists(file);
                        deleted++;
                    }
                }
            } catch (IOException e) {
                CtcDungeons.LOGGER.warn("Could not clean up {}", directory, e);
            }
        }
        return deleted;
    }

    private static boolean belongsToActiveSlot(String fileName, Set<Integer> activeSlots) {
        String[] parts = fileName.split("\\.");
        try {
            int regionX = Integer.parseInt(parts[1]);
            int regionZ = Integer.parseInt(parts[2]);
            for (int slot : activeSlots) {
                if (Math.abs(regionX - Slots.originX(slot) / Slots.SIZE) <= 1
                        && Math.abs(regionZ - Slots.originZ(slot) / Slots.SIZE) <= 1) {
                    return true;
                }
            }
            return false;
        } catch (NumberFormatException | ArrayIndexOutOfBoundsException e) {
            return true; // not a region file we understand: leave it alone
        }
    }

    /**
     * Slots of the saved runs by dimension id, or null when the file cannot be read (then nothing is deleted). Runs
     * saved before there were several dungeon dimensions belong to the first one.
     */
    private static Map<String, Set<Integer>> readActiveSlots(Path file) {
        Map<String, Set<Integer>> slots = new HashMap<>();
        if (!Files.isRegularFile(file)) {
            return slots;
        }
        try {
            CompoundTag data = NbtIo.readCompressed(file, NbtAccounter.unlimitedHeap()).getCompound("data");
            for (Tag run : data.getList("runs", Tag.TAG_COMPOUND)) {
                CompoundTag layout = ((CompoundTag) run).getCompound("layout");
                String dimension = layout.contains("dimension") ? layout.getString("dimension")
                        : CtcDungeons.DUNGEON_LEVEL.location().toString();
                slots.computeIfAbsent(dimension, key -> new HashSet<>()).add(layout.getInt("slot"));
            }
            return slots;
        } catch (IOException | RuntimeException e) {
            CtcDungeons.LOGGER.warn("Could not read {}; keeping all dungeon chunks", file, e);
            return null;
        }
    }
}
