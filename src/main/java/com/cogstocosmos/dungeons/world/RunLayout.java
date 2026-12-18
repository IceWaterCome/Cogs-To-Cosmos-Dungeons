package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.data.RoomType;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;

/**
 * The fixed map of one run: its dimension and slot, and either which cell holds which room and how cells connect, or
 * (for arena tiers) the {@link ArenaLayout}.
 *
 * <p>Immutable, so the chunk generator can read it from world generation threads. It is saved with the run, which
 * keeps chunks that generate after a datapack change or a restart consistent with the ones already there.
 */
public final class RunLayout {
    public static final int NORTH = 1;
    public static final int EAST = 2;
    public static final int SOUTH = 4;
    public static final int WEST = 8;

    /**
     * @param size  size of the template when the run started. Walls, doorways and markers are placed from it, so a
     *              datapack reload that changes the template cannot shift a room that is already partly generated
     * @param links bit set of {@link #NORTH}, {@link #EAST}, {@link #SOUTH}, {@link #WEST}: tunnels to neighbours
     * @param depth number of rooms between this one and the start room
     * @param zone  index of the dungeon zone the room belongs to (0 for dungeons without zones)
     */
    public record Cell(int x, int z, RoomType type, ResourceLocation template, Vec3i size, int links, int depth,
                       int zone) {
        public int key() {
            return z * Slots.GRID + x;
        }
    }

    private final int slot;
    private final int tier;
    private final long seed;
    private final ResourceLocation dungeon;
    private final ResourceKey<Level> dimension;
    private final Map<Integer, Cell> cells;
    private final ArenaLayout arena;

    public RunLayout(int slot, ResourceLocation dungeon, int tier, long seed, ResourceKey<Level> dimension,
                     Collection<Cell> cells, ArenaLayout arena) {
        this.slot = slot;
        this.dungeon = dungeon;
        this.tier = tier;
        this.seed = seed;
        this.dimension = dimension;
        this.arena = arena;
        Map<Integer, Cell> map = new LinkedHashMap<>();
        for (Cell cell : cells) {
            map.put(cell.key(), cell);
        }
        this.cells = java.util.Collections.unmodifiableMap(map);
    }

    public int slot() {
        return slot;
    }

    public int tier() {
        return tier;
    }

    /** Id of the dungeon definition; null for runs saved before dungeons had ids. */
    public ResourceLocation dungeon() {
        return dungeon;
    }

    public long seed() {
        return seed;
    }

    public ResourceKey<Level> dimension() {
        return dimension;
    }

    /** The arena plan, or null for a run of rooms and tunnels. */
    public ArenaLayout arena() {
        return arena;
    }

    public boolean isArena() {
        return arena != null;
    }

    public Collection<Cell> cells() {
        return cells.values();
    }

    public Cell cell(int cellX, int cellZ) {
        return cellX < 0 || cellZ < 0 ? null : cells.get(cellZ * Slots.GRID + cellX);
    }

    public Cell cell(int key) {
        return cells.get(key);
    }

    /** The cell that contains a block, or null. */
    public Cell cellAt(BlockPos pos) {
        if (Slots.slotAt(pos.getX(), pos.getZ()) != slot) {
            return null;
        }
        return cell(Slots.cellX(slot, pos.getX()), Slots.cellZ(slot, pos.getZ()));
    }

    public Cell first(RoomType type) {
        for (Cell cell : cells.values()) {
            if (cell.type() == type) {
                return cell;
            }
        }
        return null;
    }

    /** World position of the template origin of a room: centred in its cell, floor at the floor level. */
    public BlockPos roomOrigin(Cell cell) {
        Vec3i size = cell.size();
        return new BlockPos(
                Slots.cellOriginX(slot, cell.x()) + (Slots.CELL - size.getX()) / 2,
                Slots.FLOOR_Y,
                Slots.cellOriginZ(slot, cell.z()) + (Slots.CELL - size.getZ()) / 2);
    }

    /** World positions of the markers of one kind in a room. Empty when the template is missing or has changed. */
    public List<BlockPos> markers(StructureTemplateManager manager, Cell cell, String kind) {
        List<BlockPos> result = new ArrayList<>();
        Optional<RoomTemplates.Info> info = RoomTemplates.get(manager, cell.template());
        if (info.isPresent() && info.get().size().equals(cell.size())) {
            BlockPos origin = roomOrigin(cell);
            for (RoomTemplates.Marker marker : info.get().markers()) {
                if (marker.kind().equals(kind)) {
                    result.add(origin.offset(marker.offset()));
                }
            }
        }
        return result;
    }

    public CompoundTag save() {
        CompoundTag tag = new CompoundTag();
        tag.putInt("slot", slot);
        tag.putInt("tier", tier);
        tag.putLong("seed", seed);
        if (dungeon != null) {
            tag.putString("dungeon", dungeon.toString());
        }
        tag.putString("dimension", dimension.location().toString());
        if (arena != null) {
            tag.put("arena", arena.save());
        }
        ListTag list = new ListTag();
        for (Cell cell : cells.values()) {
            CompoundTag entry = new CompoundTag();
            entry.putInt("x", cell.x());
            entry.putInt("z", cell.z());
            entry.putString("type", cell.type().getSerializedName());
            entry.putString("template", cell.template().toString());
            entry.putIntArray("size", new int[] {cell.size().getX(), cell.size().getY(), cell.size().getZ()});
            entry.putInt("links", cell.links());
            entry.putInt("depth", cell.depth());
            entry.putInt("zone", cell.zone());
            list.add(entry);
        }
        tag.put("cells", list);
        return tag;
    }

    public static RunLayout load(CompoundTag tag) {
        List<Cell> cells = new ArrayList<>();
        for (Tag element : tag.getList("cells", Tag.TAG_COMPOUND)) {
            CompoundTag entry = (CompoundTag) element;
            ResourceLocation template = ResourceLocation.tryParse(entry.getString("template"));
            int[] size = entry.getIntArray("size");
            if (template != null && size.length == 3) {
                cells.add(new Cell(entry.getInt("x"), entry.getInt("z"), RoomType.byName(entry.getString("type")),
                        template, new Vec3i(size[0], size[1], size[2]), entry.getInt("links"), entry.getInt("depth"),
                        entry.getInt("zone")));
            }
        }
        // Runs saved before there were several dungeon dimensions lived in the first one
        ResourceLocation dimension = ResourceLocation.tryParse(tag.getString("dimension"));
        long seed = tag.getLong("seed");
        ArenaLayout arena = tag.contains("arena") ? ArenaLayout.load(tag.getCompound("arena"), seed) : null;
        return new RunLayout(tag.getInt("slot"), ResourceLocation.tryParse(tag.getString("dungeon")), tag.getInt("tier"),
                seed,
                dimension == null ? CtcDungeons.DUNGEON_LEVEL : ResourceKey.create(Registries.DIMENSION, dimension),
                cells, arena);
    }
}
