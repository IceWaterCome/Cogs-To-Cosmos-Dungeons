package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import javax.annotation.Nullable;
import net.minecraft.Util;
import net.minecraft.core.BlockPos;
import net.minecraft.core.QuartPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.TemplateStructurePiece;
import net.minecraft.world.level.levelgen.structure.pieces.PiecesContainer;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;
import net.minecraft.world.level.levelgen.structure.templatesystem.BlockIgnoreProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * One large template set into the terrain, like the Lost Launch Site. Jigsaw structures take the ground height at a
 * single point (the centre), which lifts a wide site off the ground whenever that point is high. This one samples the
 * ground over the whole footprint, sinks the site a little below the middle height, and skips places that are too
 * steep, touch water, or reach out of the structure's biomes (checked over the footprint and the ring around it).
 * After placing, it fills the ground in under the template and slopes the terrain around it to meet its edge.
 *
 * @param template  the structure template
 * @param ground    template y of the ground layer (the layer that sits at terrain height)
 * @param maxSpread largest difference in ground height across the footprint; steeper places get no site
 * @param cover     top block of banked-up ground (sand, red sand and gravel are kept where they already are)
 * @param fill      block under the cover and the first blocks filled in under the template
 * @param deep      block filled in deeper under the template
 * @param blend     0 for the flat, banked site above; otherwise the width of the band over which the terrain is eased
 *                  back from the site's ground height to its own (see {@link SiteBlend}): the ground stays only under
 *                  buildings and loose ground decoration follows the terrain
 * @param scatter   with blend, loose rocks strewn over the band, thinning out away from the site
 */
public class SiteStructure extends Structure {
    public static final MapCodec<SiteStructure> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            settingsCodec(i),
            ResourceLocation.CODEC.fieldOf("template").forGetter(s -> s.template),
            Codec.intRange(0, 64).optionalFieldOf("ground", 0).forGetter(s -> s.ground),
            Codec.intRange(1, 128).optionalFieldOf("max_spread", 16).forGetter(s -> s.maxSpread),
            BlockState.CODEC.optionalFieldOf("cover", Blocks.GRASS_BLOCK.defaultBlockState()).forGetter(s -> s.cover),
            BlockState.CODEC.optionalFieldOf("fill", Blocks.DIRT.defaultBlockState()).forGetter(s -> s.fill),
            BlockState.CODEC.optionalFieldOf("deep", Blocks.STONE.defaultBlockState()).forGetter(s -> s.deep),
            Codec.intRange(0, 32).optionalFieldOf("blend", 0).forGetter(s -> s.blend),
            BlockState.CODEC.listOf().optionalFieldOf("scatter", List.of()).forGetter(s -> s.scatter)
    ).apply(i, SiteStructure::new));

    private static final DeferredRegister<StructureType<?>> TYPES =
            DeferredRegister.create(Registries.STRUCTURE_TYPE, CtcDungeons.MOD_ID);
    private static final DeferredRegister<StructurePieceType> PIECES =
            DeferredRegister.create(Registries.STRUCTURE_PIECE, CtcDungeons.MOD_ID);
    public static final DeferredHolder<StructureType<?>, StructureType<SiteStructure>> TYPE =
            TYPES.register("site", () -> () -> CODEC);
    public static final DeferredHolder<StructurePieceType, StructurePieceType> PIECE =
            PIECES.register("site", () -> (StructurePieceType.StructureTemplateType) Piece::new);

    /** How far above sea level the lowest ground under the site must be. */
    private static final int ABOVE_SEA = 0;
    /** Water this shallow next to a placed site is groundwater its reshaping let in, and gets filled. */
    private static final int SHALLOW = 3;
    /** Distance between the spots tried around a cell's chunk. */
    private static final int SPOT_STEP = 48;
    /** Samples per side of the footprint, for the ground height. */
    private static final int SAMPLES = 7;
    /** Samples per side of the footprint and the ring around it, for biome and water. */
    private static final int RING_SAMPLES = 9;
    /** How far around the footprint biome and water are checked. */
    private static final int RING = 6;
    /** Ring points that may lie outside the structure's biomes. */
    private static final int MAX_STRAYS = 6;
    /** Which of the sorted heights the site's ground goes to: a little below the middle, so it sinks in. */
    private static final double HEIGHT_RANK = 0.4;
    /** How far the ground is filled down under the template, or banked up around it, at most. */
    private static final int MAX_FILL = 24;
    /** How far out from the site the terrain is banked up to meet its edge. Within the 12 blocks of beard_box. */
    private static final int BANK = 10;

    private final ResourceLocation template;
    private final int ground;
    private final int maxSpread;
    private final BlockState cover;
    private final BlockState fill;
    private final BlockState deep;
    private final int blend;
    private final List<BlockState> scatter;

    public SiteStructure(StructureSettings settings, ResourceLocation template, int ground, int maxSpread,
                         BlockState cover, BlockState fill, BlockState deep, int blend, List<BlockState> scatter) {
        super(settings);
        this.template = template;
        this.ground = ground;
        this.maxSpread = maxSpread;
        this.cover = cover;
        this.fill = fill;
        this.deep = deep;
        this.blend = blend;
        this.scatter = scatter;
    }

    public static void register(IEventBus modBus) {
        TYPES.register(modBus);
        PIECES.register(modBus);
        SiteBlend.register(modBus);
    }

    @Override
    public StructureType<?> type() {
        return TYPE.get();
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
        Rotation rotation = Rotation.getRandom(context.random());
        StructureTemplate structure = context.structureTemplateManager().getOrCreate(template);
        ChunkPos chunk = context.chunkPos();
        // Good open grassland is patchy: try a few spots around the cell's chunk and take the first that fits
        List<BlockPos> spots = new ArrayList<>();
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                spots.add(new BlockPos(chunk.getMinBlockX() + dx * SPOT_STEP, 0, chunk.getMinBlockZ() + dz * SPOT_STEP));
            }
        }
        Util.shuffle(spots, context.random());
        for (BlockPos corner : spots) {
            Optional<GenerationStub> stub = tryAt(context, structure, rotation, corner);
            if (stub.isPresent()) {
                return stub;
            }
        }
        return Optional.empty();
    }

    private Optional<GenerationStub> tryAt(GenerationContext context, StructureTemplate structure, Rotation rotation,
                                           BlockPos corner) {
        BoundingBox box = structure.getBoundingBox(settings(rotation), corner);

        ChunkGenerator generator = context.chunkGenerator();
        LevelHeightAccessor heights = context.heightAccessor();
        RandomState random = context.randomState();
        // The whole site and the ring of slopes around it must lie in the structure's biomes (open grassland) and
        // stay dry: a site across a biome border, on a shore or over a river looks torn out of the landscape.
        int reach = RING;
        int strays = 0;
        for (int a = 0; a < RING_SAMPLES; a++) {
            for (int b = 0; b < RING_SAMPLES; b++) {
                int x = box.minX() - reach + (box.getXSpan() - 1 + 2 * reach) * a / (RING_SAMPLES - 1);
                int z = box.minZ() - reach + (box.getZSpan() - 1 + 2 * reach) * b / (RING_SAMPLES - 1);
                int top = generator.getBaseHeight(x, z, Heightmap.Types.WORLD_SURFACE_WG, heights, random);
                int floor = generator.getBaseHeight(x, z, Heightmap.Types.OCEAN_FLOOR_WG, heights, random);
                if (top != floor) {
                    return Optional.empty();
                }
                if (!biomes().contains(context.biomeSource().getNoiseBiome(QuartPos.fromBlock(x),
                        QuartPos.fromBlock(top), QuartPos.fromBlock(z), random.sampler()))) {
                    // The footprint must be all grassland; a few points of the ring may reach just past it
                    boolean edge = a == 0 || b == 0 || a == RING_SAMPLES - 1 || b == RING_SAMPLES - 1;
                    if (!edge || ++strays > MAX_STRAYS) {
                        return Optional.empty();
                    }
                }
            }
        }
        int[] surface = new int[SAMPLES * SAMPLES];
        int n = 0;
        for (int a = 0; a < SAMPLES; a++) {
            for (int b = 0; b < SAMPLES; b++) {
                int x = box.minX() + (box.getXSpan() - 1) * a / (SAMPLES - 1);
                int z = box.minZ() + (box.getZSpan() - 1) * b / (SAMPLES - 1);
                int top = generator.getBaseHeight(x, z, Heightmap.Types.WORLD_SURFACE_WG, heights, random);
                int floor = generator.getBaseHeight(x, z, Heightmap.Types.OCEAN_FLOOR_WG, heights, random);
                if (top != floor) {
                    return Optional.empty();
                }
                surface[n++] = floor;
            }
        }
        Arrays.sort(surface);
        int low = surface[surface.length / 10];
        int high = surface[surface.length - 1 - surface.length / 10];
        if (high - low > maxSpread) {
            return Optional.empty();
        }
        int groundY = surface[(int) (surface.length * HEIGHT_RANK)];
        // Ground below sea level: the reshaped edge would fill with groundwater
        if (surface[0] < generator.getSeaLevel() + ABOVE_SEA) {
            return Optional.empty();
        }
        BlockPos origin = corner.atY(groundY - ground);
        // The game checks the biome once more at the stub's position: give it the middle of the site at ground level
        BlockPos middle = new BlockPos(box.getCenter().getX(), groundY, box.getCenter().getZ());
        return Optional.of(new GenerationStub(middle,
                builder -> builder.addPiece(new Piece(context.structureTemplateManager(), template, origin, rotation,
                        blend > 0 ? ground : -1))));
    }

    /**
     * Fills the ground down under the template's bottom layer where the terrain falls away below it, and banks the
     * terrain up around the site so its edge meets the ground in a slope instead of a wall.
     */
    @Override
    public void afterPlace(WorldGenLevel level, StructureManager structures, ChunkGenerator generator,
                           RandomSource random, BoundingBox chunkBox, ChunkPos chunkPos, PiecesContainer pieces) {
        BoundingBox box = pieces.calculateBoundingBox();
        if (blend > 0 && pieces.pieces().getFirst() instanceof Piece piece && piece.shape != null) {
            SiteBlend.apply(level, chunkBox, box, piece.shape, piece.origin(), piece.placement(),
                    piece.origin().getY() + ground - 1, blend, scatter, fill, deep);
            return;
        }
        int bottom = box.minY();
        int groundY = bottom + ground;
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        int minX = Math.max(chunkBox.minX(), box.minX() - BANK);
        int maxX = Math.min(chunkBox.maxX(), box.maxX() + BANK);
        int minZ = Math.max(chunkBox.minZ(), box.minZ() - BANK);
        int maxZ = Math.min(chunkBox.maxZ(), box.maxZ() + BANK);
        for (int x = minX; x <= maxX; x++) {
            for (int z = minZ; z <= maxZ; z++) {
                int dx = Math.max(0, Math.max(box.minX() - x, x - box.maxX()));
                int dz = Math.max(0, Math.max(box.minZ() - z, z - box.maxZ()));
                if (dx == 0 && dz == 0) {
                    pos.set(x, bottom, z);
                    if (!level.isEmptyBlock(pos) && level.getFluidState(pos).isEmpty()) {
                        fillDown(level, pos, x, z, bottom);
                    } else {
                        // A cut-off corner of the template: bring the ground up to just under the site
                        bank(level, pos, x, z, groundY - 1);
                    }
                    continue;
                }
                double distance = Math.sqrt(dx * dx + dz * dz);
                if (distance > BANK) {
                    continue;
                }
                // A slope of about one block per block, roughened a little so the edge looks natural
                double rough = (Math.floorMod((x * 73856093) ^ (z * 19349663), 100)) / 100.0;
                int step = (int) Math.floor(distance * 0.9 + rough * 0.8);
                bank(level, pos, x, z, groundY - step);
                cut(level, pos, x, z, groundY + 1 + step);
            }
        }
    }

    private void fillDown(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int bottom) {
        for (int depth = 1; depth <= MAX_FILL; depth++) {
            pos.set(x, bottom - depth, z);
            if (pos.getY() <= level.getMinBuildHeight()) {
                return;
            }
            BlockState state = level.getBlockState(pos);
            if (!state.isAir() && state.getFluidState().isEmpty() && !state.canBeReplaced()) {
                return;
            }
            level.setBlock(pos, depth < 3 ? fill : deep, 2);
        }
    }

    /** Lowers the column to {@code target} where a hill stands above the site, so it slopes down to the edge. */
    private void cut(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int target) {
        int top = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1;
        if (top <= target || top - target > MAX_FILL) {
            return;
        }
        pos.set(x, target, z);
        BlockState below = level.getBlockState(pos);
        BlockState surface = cover;
        for (int y = top; y > target; y--) {
            pos.set(x, y, z);
            BlockState here = level.getBlockState(pos);
            if (here.hasBlockEntity()) {
                return;
            }
            if (y == top || !here.isAir()) {
                if (here.is(Blocks.SAND) || here.is(Blocks.RED_SAND)) {
                    surface = here;
                }
                level.setBlock(pos, Blocks.AIR.defaultBlockState(), 2);
            }
        }
        pos.set(x, target, z);
        if (below.is(fill.getBlock()) || below.is(deep.getBlock()) || below.is(Blocks.DIRT) || below.is(Blocks.STONE)
                || below.is(Blocks.SAND) || below.is(Blocks.RED_SAND)) {
            level.setBlock(pos, surface, 2);
        }
    }

    /** Raises the column to {@code target} with the material already on top (grass over dirt, sand, ...). */
    private void bank(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int target) {
        int top = level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z) - 1;
        if (top >= target || target - top > MAX_FILL) {
            return;
        }
        int water = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1 - top;
        if (water > SHALLOW) {
            return;  // a real river or lake: leave it
        }
        pos.set(x, top, z);
        BlockState surface = level.getBlockState(pos);
        boolean kept = surface.is(Blocks.SAND) || surface.is(Blocks.RED_SAND) || surface.is(Blocks.GRAVEL);
        BlockState onTop = kept ? surface : cover;
        BlockState under = kept ? surface : fill;
        if (surface.is(cover.getBlock()) && !kept) {
            level.setBlock(pos, fill, 2);
        }
        for (int y = top + 1; y <= target; y++) {
            pos.set(x, y, z);
            BlockState here = level.getBlockState(pos);
            if (!here.isAir() && !here.canBeReplaced() && here.getFluidState().isEmpty()) {
                return;  // a tree trunk, a rock: leave it
            }
            level.setBlock(pos, y == target ? onTop : under, 2);
        }
    }

    private static StructurePlaceSettings settings(Rotation rotation, @Nullable SiteBlend.Shape shape) {
        StructurePlaceSettings settings = new StructurePlaceSettings().setRotation(rotation).setMirror(Mirror.NONE)
                .addProcessor(BlockIgnoreProcessor.STRUCTURE_BLOCK);
        if (shape != null) {
            settings.addProcessor(new SiteBlend.FootprintOnly(shape));
        }
        return settings;
    }

    private static StructurePlaceSettings settings(Rotation rotation) {
        return settings(rotation, null);
    }

    /** The template, turned. */
    public static class Piece extends TemplateStructurePiece {
        /** Template y of the ground layer when the site is blended into the terrain, else -1. */
        private final int blendGround;
        @Nullable
        private final SiteBlend.Shape shape;

        public Piece(StructureTemplateManager manager, ResourceLocation template, BlockPos origin, Rotation rotation,
                     int blendGround) {
            super(PIECE.get(), 0, manager, template, template.toString(),
                    settings(rotation, shapeOf(manager, template, blendGround)), origin);
            this.blendGround = blendGround;
            this.shape = shapeOf(manager, template, blendGround);
        }

        public Piece(StructureTemplateManager manager, CompoundTag tag) {
            super(PIECE.get(), tag, manager, location -> settings(Rotation.valueOf(tag.getString("Rot")),
                    shapeOf(manager, location, tag.contains("BlendGround") ? tag.getInt("BlendGround") : -1)));
            this.blendGround = tag.contains("BlendGround") ? tag.getInt("BlendGround") : -1;
            this.shape = shapeOf(manager, ResourceLocation.parse(tag.getString("Template")), blendGround);
        }

        @Nullable
        private static SiteBlend.Shape shapeOf(StructureTemplateManager manager, ResourceLocation template, int ground) {
            return ground < 0 ? null : SiteBlend.shape(manager, template, ground);
        }

        BlockPos origin() {
            return templatePosition;
        }

        StructurePlaceSettings placement() {
            return placeSettings;
        }

        @Override
        protected void addAdditionalSaveData(StructurePieceSerializationContext context, CompoundTag tag) {
            super.addAdditionalSaveData(context, tag);
            tag.putString("Rot", placeSettings.getRotation().name());
            if (blendGround >= 0) {
                tag.putInt("BlendGround", blendGround);
            }
        }

        @Override
        protected void handleDataMarker(String name, BlockPos pos, ServerLevelAccessor level, RandomSource random,
                                        BoundingBox box) {
        }
    }
}
