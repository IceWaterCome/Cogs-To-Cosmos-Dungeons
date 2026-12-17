package com.cogstocosmos.dungeons.world;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;

/**
 * Size and markers of room templates, cached per template id.
 *
 * <p>A marker is a structure block in Data mode. Its metadata is a kind and an optional argument, separated by a
 * space, for example {@code mob} or {@code chest east}. Kinds: {@code spawn} (where players arrive), {@code exit},
 * {@code mob}, {@code boss}, {@code chest}, {@code treasure}, {@code ore}. Markers never appear in the world.
 */
public final class RoomTemplates {
    public static final String SPAWN = "spawn";
    public static final String EXIT = "exit";
    public static final String MOB = "mob";
    public static final String BOSS = "boss";
    public static final String CHEST = "chest";
    public static final String TREASURE = "treasure";
    public static final String ORE = "ore";

    private static final Map<ResourceLocation, Optional<Info>> CACHE = new ConcurrentHashMap<>();

    private RoomTemplates() {
    }

    /** @param offset position relative to the template origin */
    public record Marker(BlockPos offset, String kind, String argument) {
    }

    public record Info(Vec3i size, List<Marker> markers) {
    }

    public static Optional<Info> get(StructureTemplateManager manager, ResourceLocation id) {
        return CACHE.computeIfAbsent(id, key -> manager.get(key).map(RoomTemplates::read));
    }

    public static void clear() {
        CACHE.clear();
    }

    private static Info read(StructureTemplate template) {
        List<Marker> markers = new ArrayList<>();
        for (StructureTemplate.StructureBlockInfo block
                : template.filterBlocks(BlockPos.ZERO, new StructurePlaceSettings(), Blocks.STRUCTURE_BLOCK)) {
            Marker marker = marker(block.pos(), block.nbt());
            if (marker != null) {
                markers.add(marker);
            }
        }
        return new Info(template.getSize(), List.copyOf(markers));
    }

    /** Parses the marker of a structure block, or returns null when the block is not a Data mode marker. */
    public static Marker marker(BlockPos pos, CompoundTag nbt) {
        if (nbt == null || !"DATA".equals(nbt.getString("mode"))) {
            return null;
        }
        String metadata = nbt.getString("metadata").trim();
        if (metadata.isEmpty()) {
            return null;
        }
        int space = metadata.indexOf(' ');
        return space < 0
                ? new Marker(pos, metadata, "")
                : new Marker(pos, metadata.substring(0, space), metadata.substring(space + 1).trim());
    }
}
