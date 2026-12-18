package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.data.RoomType;
import com.cogstocosmos.dungeons.data.TierDef;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.util.RandomSource;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.NoiseColumn;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.biome.BiomeManager;
import net.minecraft.world.level.biome.BiomeSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.blending.Blender;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.BlockIgnoreProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;

/**
 * Chunk generator of the dungeon dimensions: void, plus the rooms and tunnels, or the arenas, of the active runs.
 *
 * <p>Nothing is built when a run starts. Each chunk looks up the run of its slot and places only the part of the
 * room template and of the tunnels (or of the arena) that lies inside the chunk, so only the chunks players come
 * near ever generate. Slot numbers are shared by all dungeon dimensions: a slot belongs to one run in one of them.
 */
public class DungeonChunkGenerator extends ChunkGenerator {
    public static final MapCodec<DungeonChunkGenerator> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            BiomeSource.CODEC.fieldOf("biome_source").forGetter(ChunkGenerator::getBiomeSource)
    ).apply(i, DungeonChunkGenerator::new));

    public DungeonChunkGenerator(BiomeSource biomeSource) {
        super(biomeSource);
    }

    @Override
    protected MapCodec<? extends ChunkGenerator> codec() {
        return CODEC;
    }

    @Override
    public void applyBiomeDecoration(WorldGenLevel level, ChunkAccess chunk, StructureManager structureManager) {
        ChunkPos chunkPos = chunk.getPos();
        int minX = chunkPos.getMinBlockX();
        int minZ = chunkPos.getMinBlockZ();
        int slot = Slots.slotAt(minX, minZ);
        if (slot < 0) {
            return;
        }
        RunLayout layout = DungeonLayouts.get(slot);
        if (layout == null) {
            // Someone loaded chunks of a slot without a run (an admin looking around): a later run must not get it
            DungeonLayouts.markSpoiled(slot);
            return;
        }
        if (layout.dimension() != level.getLevel().dimension()) {
            return; // the run of this slot is in another dungeon dimension
        }
        if (layout.isArena()) {
            try {
                ArenaGenerator.place(level, chunk, layout, DungeonData.of(layout));
            } catch (RuntimeException e) {
                CtcDungeons.LOGGER.error("Failed to generate dungeon arena chunk {}", chunkPos, e);
            }
            return;
        }
        RunLayout.Cell cell = layout.cell(Slots.cellX(slot, minX), Slots.cellZ(slot, minZ));
        if (cell == null) {
            return;
        }
        try {
            placeCell(level, layout, cell, new BoundingBox(minX, level.getMinBuildHeight(), minZ,
                    minX + 15, level.getMaxBuildHeight() - 1, minZ + 15),
                    RandomSource.create(layout.seed() ^ chunkPos.toLong() * 0x9E3779B97F4A7C15L));
        } catch (RuntimeException e) {
            CtcDungeons.LOGGER.error("Failed to place dungeon room {} in chunk {}", cell.template(), chunkPos, e);
        }
    }

    private static void placeCell(WorldGenLevel level, RunLayout layout, RunLayout.Cell cell, BoundingBox chunkBox,
                                  RandomSource random) {
        StructureTemplateManager templates = level.getLevel().getServer().getStructureManager();
        Optional<StructureTemplate> template = templates.get(cell.template());
        TierDef tier = DungeonData.of(layout);
        int cellX = Slots.cellOriginX(layout.slot(), cell.x());
        int cellZ = Slots.cellOriginZ(layout.slot(), cell.z());

        // The room box comes from the size saved with the run, so tunnels fit even if the template changed since
        Vec3i size = cell.size();
        BlockPos origin = layout.roomOrigin(cell);
        int roomMinX = origin.getX();
        int roomMinZ = origin.getZ();
        int roomMaxX = roomMinX + size.getX() - 1;
        int roomMaxZ = roomMinZ + size.getZ() - 1;
        if (template.isPresent() && template.get().getSize().equals(size)) {
            StructurePlaceSettings settings = new StructurePlaceSettings().setBoundingBox(chunkBox)
                    .addProcessor(BlockIgnoreProcessor.STRUCTURE_BLOCK);
            template.get().placeInWorld(level, origin, origin, settings, random, Block.UPDATE_CLIENTS);
            for (StructureTemplate.StructureBlockInfo block
                    : template.get().filterBlocks(origin, settings, Blocks.STRUCTURE_BLOCK)) {
                RoomTemplates.Marker marker = RoomTemplates.marker(block.pos(), block.nbt());
                if (marker != null) {
                    placeMarker(level, marker, cell, tier, random);
                }
            }
        } else {
            CtcDungeons.LOGGER.error("Dungeon room template {} is missing or changed size during a run", cell.template());
        }

        skin(level, chunkBox, roomMinX, roomMinZ, roomMaxX, roomMaxZ, size.getY(), cellX, cellZ);

        int tunnel = Slots.TUNNEL_START;
        TunnelTheme theme = tier != null && tier.zone(cell.zone()) != null
                ? TunnelTheme.byName(tier.zone(cell.zone()).tunnel()) : TunnelTheme.STONE;
        int cellMaxX = cellX + Slots.CELL - 1;
        int cellMaxZ = cellZ + Slots.CELL - 1;
        if ((cell.links() & RunLayout.EAST) != 0) {
            tunnel(level, chunkBox, true, roomMaxX + 1, cellMaxX, cellZ + tunnel, roomMaxX, theme, random);
        }
        if ((cell.links() & RunLayout.WEST) != 0) {
            tunnel(level, chunkBox, true, cellX, roomMinX - 1, cellZ + tunnel, roomMinX, theme, random);
        }
        if ((cell.links() & RunLayout.SOUTH) != 0) {
            tunnel(level, chunkBox, false, roomMaxZ + 1, cellMaxZ, cellX + tunnel, roomMaxZ, theme, random);
        }
        if ((cell.links() & RunLayout.NORTH) != 0) {
            tunnel(level, chunkBox, false, cellZ, roomMinZ - 1, cellX + tunnel, roomMinZ, theme, random);
        }
    }

    /**
     * Wraps a room in a layer of dungeon stone, one block outside its template on every side that fits in the cell.
     * The template's own walls can then be any block: breaking them only reaches the skin. The tunnels, built after,
     * cut their way through it.
     */
    private static void skin(WorldGenLevel level, BoundingBox chunkBox, int minX, int minZ, int maxX, int maxZ,
                             int height, int cellX, int cellZ) {
        BlockState stone = CtcDungeons.DUNGEON_STONE.get().defaultBlockState();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        int bottom = Slots.FLOOR_Y - 1;
        int top = Slots.FLOOR_Y + height;
        for (int x = Math.max(minX - 1, cellX); x <= Math.min(maxX + 1, cellX + Slots.CELL - 1); x++) {
            for (int z = Math.max(minZ - 1, cellZ); z <= Math.min(maxZ + 1, cellZ + Slots.CELL - 1); z++) {
                boolean side = x < minX || x > maxX || z < minZ || z > maxZ;
                for (int y = bottom; y <= top; y++) {
                    if (side || y == bottom || y == top) {
                        pos.set(x, y, z);
                        if (chunkBox.isInside(pos)) {
                            level.setBlock(pos, stone, Block.UPDATE_CLIENTS);
                        }
                    }
                }
            }
        }
    }

    private static void placeMarker(WorldGenLevel level, RoomTemplates.Marker marker, RunLayout.Cell cell, TierDef tier,
                                    RandomSource random) {
        BlockPos pos = marker.offset();
        switch (marker.kind()) {
            case RoomTemplates.CHEST, RoomTemplates.TREASURE -> {
                Direction facing = Direction.byName(marker.argument());
                if (facing == null || facing.getAxis().isVertical()) {
                    facing = Direction.NORTH;
                }
                level.setBlock(pos, Blocks.CHEST.defaultBlockState().setValue(ChestBlock.FACING, facing),
                        Block.UPDATE_CLIENTS);
                if (tier != null) {
                    ResourceLocation table = marker.kind().equals(RoomTemplates.CHEST)
                            ? tier.commonLoot(cell.zone()) : tier.treasureLoot(cell.zone());
                    RandomizableContainer.setBlockEntityLootTable(level, random, pos,
                            ResourceKey.create(Registries.LOOT_TABLE, table));
                }
            }
            case RoomTemplates.ORE -> level.setBlock(pos, ore(tier, cell.zone(), random), Block.UPDATE_CLIENTS);
            case RoomTemplates.EXIT -> {
                // The exit of the boss room appears when the boss dies
                if (cell.type() == RoomType.START) {
                    level.setBlock(pos, CtcDungeons.DUNGEON_EXIT.get().defaultBlockState(), Block.UPDATE_CLIENTS);
                }
            }
            default -> {
            }
        }
    }

    private static BlockState ore(TierDef tier, int zone, RandomSource random) {
        if (tier != null) {
            // Entries of mods that are not installed are skipped
            for (int attempt = 0; attempt < 8; attempt++) {
                TierDef.WeightedId entry = TierDef.pick(tier.ores(zone), random);
                Optional<Block> block = entry == null ? Optional.empty() : BuiltInRegistries.BLOCK.getOptional(entry.id());
                if (block.isPresent() && block.get() != Blocks.AIR) {
                    return block.get().defaultBlockState();
                }
            }
        }
        return CtcDungeons.DUNGEON_STONE.get().defaultBlockState();
    }

    /**
     * Builds the part of a tunnel inside the chunk: a shell in the zone's look around a 4 x 4 passage, a layer of
     * dungeon stone around that shell, and the doorway through the room wall.
     *
     * @param alongX whether the tunnel runs along X (else along Z)
     * @param from   first block along the tunnel axis
     * @param to     last block along the tunnel axis
     * @param side   first block of the shell across the tunnel
     * @param door   position of the room wall along the tunnel axis
     */
    private static void tunnel(WorldGenLevel level, BoundingBox chunkBox, boolean alongX, int from, int to, int side,
                               int door, TunnelTheme theme, RandomSource random) {
        BlockState air = Blocks.AIR.defaultBlockState();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        int top = Slots.FLOOR_Y + Slots.TUNNEL_HEIGHT - 1;
        // A layer of dungeon stone around the shell, like the skin of the rooms: breaking the shell leads nowhere
        BlockState stone = CtcDungeons.DUNGEON_STONE.get().defaultBlockState();
        for (int along = from; along <= to; along++) {
            for (int across = side - 1; across <= side + Slots.TUNNEL_WIDTH; across++) {
                boolean edge = across < side || across >= side + Slots.TUNNEL_WIDTH;
                for (int y = Slots.FLOOR_Y - 1; y <= top + 1; y++) {
                    if (edge || y < Slots.FLOOR_Y || y > top) {
                        pos.set(alongX ? along : across, y, alongX ? across : along);
                        if (chunkBox.isInside(pos)) {
                            level.setBlock(pos, stone, Block.UPDATE_CLIENTS);
                        }
                    }
                }
            }
        }
        for (int along = Math.min(from, door); along <= Math.max(to, door); along++) {
            boolean isDoor = along < from || along > to;
            for (int across = side; across < side + Slots.TUNNEL_WIDTH; across++) {
                boolean insideAcross = across > side && across < side + Slots.TUNNEL_WIDTH - 1;
                for (int y = Slots.FLOOR_Y; y <= top; y++) {
                    pos.set(alongX ? along : across, y, alongX ? across : along);
                    if (!chunkBox.isInside(pos)) {
                        continue;
                    }
                    boolean inside = insideAcross && y > Slots.FLOOR_Y && y < top;
                    if (inside) {
                        level.setBlock(pos, isDoor ? air : theme.inside(along, across - side, y - Slots.FLOOR_Y),
                                Block.UPDATE_CLIENTS);
                    } else if (!isDoor) {
                        level.setBlock(pos, theme.shell(along, across - side, y - Slots.FLOOR_Y, random),
                                Block.UPDATE_CLIENTS);
                    }
                }
            }
        }
    }

    @Override
    public void createStructures(RegistryAccess registryAccess, ChunkGeneratorStructureState structureState,
                                 StructureManager structureManager, ChunkAccess chunk,
                                 StructureTemplateManager structureTemplateManager) {
    }

    @Override
    public void createReferences(WorldGenLevel level, StructureManager structureManager, ChunkAccess chunk) {
    }

    @Override
    public void applyCarvers(WorldGenRegion level, long seed, RandomState random, BiomeManager biomeManager,
                             StructureManager structureManager, ChunkAccess chunk, GenerationStep.Carving step) {
    }

    @Override
    public void buildSurface(WorldGenRegion level, StructureManager structureManager, RandomState random,
                             ChunkAccess chunk) {
    }

    @Override
    public void spawnOriginalMobs(WorldGenRegion level) {
    }

    @Override
    public CompletableFuture<ChunkAccess> fillFromNoise(Blender blender, RandomState random,
                                                        StructureManager structureManager, ChunkAccess chunk) {
        return CompletableFuture.completedFuture(chunk);
    }

    @Override
    public int getGenDepth() {
        return 384;
    }

    @Override
    public int getSeaLevel() {
        return 0;
    }

    @Override
    public int getMinY() {
        return 0;
    }

    @Override
    public int getBaseHeight(int x, int z, Heightmap.Types type, LevelHeightAccessor level, RandomState random) {
        return level.getMinBuildHeight();
    }

    @Override
    public NoiseColumn getBaseColumn(int x, int z, LevelHeightAccessor level, RandomState random) {
        return new NoiseColumn(level.getMinBuildHeight(), new BlockState[0]);
    }

    @Override
    public void addDebugScreenInfo(List<String> info, RandomState random, BlockPos pos) {
    }
}
