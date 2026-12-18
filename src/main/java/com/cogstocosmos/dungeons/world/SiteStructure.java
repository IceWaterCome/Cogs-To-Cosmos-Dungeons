package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Arrays;
import java.util.Optional;
import net.minecraft.core.BlockPos;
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
 * ground over the whole footprint, sinks the site a little below the middle height, skips places that are too steep
 * or under water, and fills the ground down under the parts that still hang over a dip.
 *
 * @param template  the structure template
 * @param ground    template y of the ground layer (the layer that sits at terrain height)
 * @param maxSpread largest difference in ground height across the footprint; steeper places get no site
 */
public class SiteStructure extends Structure {
    public static final MapCodec<SiteStructure> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            settingsCodec(i),
            ResourceLocation.CODEC.fieldOf("template").forGetter(s -> s.template),
            Codec.intRange(0, 64).optionalFieldOf("ground", 0).forGetter(s -> s.ground),
            Codec.intRange(1, 128).optionalFieldOf("max_spread", 16).forGetter(s -> s.maxSpread)
    ).apply(i, SiteStructure::new));

    private static final DeferredRegister<StructureType<?>> TYPES =
            DeferredRegister.create(Registries.STRUCTURE_TYPE, CtcDungeons.MOD_ID);
    private static final DeferredRegister<StructurePieceType> PIECES =
            DeferredRegister.create(Registries.STRUCTURE_PIECE, CtcDungeons.MOD_ID);
    public static final DeferredHolder<StructureType<?>, StructureType<SiteStructure>> TYPE =
            TYPES.register("site", () -> () -> CODEC);
    public static final DeferredHolder<StructurePieceType, StructurePieceType> PIECE =
            PIECES.register("site", () -> (StructurePieceType.StructureTemplateType) Piece::new);

    /** Samples per side of the footprint. */
    private static final int SAMPLES = 7;
    /** Which of the sorted heights the site's ground goes to: a little below the middle, so it sinks in. */
    private static final double HEIGHT_RANK = 0.4;
    /** How far the ground is filled down under the template, or banked up around it, at most. */
    private static final int MAX_FILL = 24;
    /** How far out from the site the terrain is banked up to meet its edge. Within the 12 blocks of beard_box. */
    private static final int BANK = 10;

    private final ResourceLocation template;
    private final int ground;
    private final int maxSpread;

    public SiteStructure(StructureSettings settings, ResourceLocation template, int ground, int maxSpread) {
        super(settings);
        this.template = template;
        this.ground = ground;
        this.maxSpread = maxSpread;
    }

    public static void register(IEventBus modBus) {
        TYPES.register(modBus);
        PIECES.register(modBus);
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
        BlockPos corner = new BlockPos(chunk.getMinBlockX(), 0, chunk.getMinBlockZ());
        BoundingBox box = structure.getBoundingBox(settings(rotation), corner);

        ChunkGenerator generator = context.chunkGenerator();
        LevelHeightAccessor heights = context.heightAccessor();
        RandomState random = context.randomState();
        int[] surface = new int[SAMPLES * SAMPLES];
        int wet = 0;
        int n = 0;
        for (int a = 0; a < SAMPLES; a++) {
            for (int b = 0; b < SAMPLES; b++) {
                int x = box.minX() + (box.getXSpan() - 1) * a / (SAMPLES - 1);
                int z = box.minZ() + (box.getZSpan() - 1) * b / (SAMPLES - 1);
                int top = generator.getBaseHeight(x, z, Heightmap.Types.WORLD_SURFACE_WG, heights, random);
                int floor = generator.getBaseHeight(x, z, Heightmap.Types.OCEAN_FLOOR_WG, heights, random);
                if (top - floor > 1) {
                    wet++;
                }
                surface[n++] = floor;
            }
        }
        // Rivers, lakes and the sea: a few wet corners are fine, a flooded site is not
        if (wet > surface.length / 6) {
            return Optional.empty();
        }
        Arrays.sort(surface);
        int low = surface[surface.length / 10];
        int high = surface[surface.length - 1 - surface.length / 10];
        if (high - low > maxSpread) {
            return Optional.empty();
        }
        int groundY = surface[(int) (surface.length * HEIGHT_RANK)];
        BlockPos origin = corner.atY(groundY - ground);
        return Optional.of(new GenerationStub(origin,
                builder -> builder.addPiece(new Piece(context.structureTemplateManager(), template, origin, rotation))));
    }

    /**
     * Fills the ground down under the template's bottom layer where the terrain falls away below it, and banks the
     * terrain up around the site so its edge meets the ground in a slope instead of a wall.
     */
    @Override
    public void afterPlace(WorldGenLevel level, StructureManager structures, ChunkGenerator generator,
                           RandomSource random, BoundingBox chunkBox, ChunkPos chunkPos, PiecesContainer pieces) {
        BoundingBox box = pieces.calculateBoundingBox();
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
            level.setBlock(pos, depth < 3 ? Blocks.DIRT.defaultBlockState() : Blocks.STONE.defaultBlockState(), 2);
        }
    }

    /** Lowers the column to {@code target} where a hill stands above the site, so it slopes down to the edge. */
    private static void cut(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int target) {
        int top = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1;
        if (top <= target || top - target > MAX_FILL) {
            return;
        }
        pos.set(x, target, z);
        BlockState below = level.getBlockState(pos);
        BlockState surface = Blocks.GRASS_BLOCK.defaultBlockState();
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
        if (below.is(Blocks.DIRT) || below.is(Blocks.STONE) || below.is(Blocks.SAND) || below.is(Blocks.RED_SAND)) {
            level.setBlock(pos, surface, 2);
        }
    }

    /** Raises the column to {@code target} with the material already on top (grass over dirt, sand, ...). */
    private static void bank(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int target) {
        int top = level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z) - 1;
        if (top >= target || target - top > MAX_FILL) {
            return;
        }
        pos.set(x, top + 1, z);
        if (!level.getFluidState(pos).isEmpty()) {
            return;  // do not dam rivers or fill lakes
        }
        pos.set(x, top, z);
        BlockState surface = level.getBlockState(pos);
        BlockState cover = surface.is(Blocks.SAND) || surface.is(Blocks.RED_SAND) || surface.is(Blocks.GRAVEL)
                ? surface : Blocks.GRASS_BLOCK.defaultBlockState();
        BlockState fill = cover.is(Blocks.GRASS_BLOCK) ? Blocks.DIRT.defaultBlockState() : cover;
        if (surface.is(Blocks.GRASS_BLOCK)) {
            level.setBlock(pos, Blocks.DIRT.defaultBlockState(), 2);
        }
        for (int y = top + 1; y <= target; y++) {
            pos.set(x, y, z);
            BlockState here = level.getBlockState(pos);
            if (!here.isAir() && !here.canBeReplaced()) {
                return;  // a tree trunk, a rock: leave it
            }
            level.setBlock(pos, y == target ? cover : fill, 2);
        }
    }

    private static StructurePlaceSettings settings(Rotation rotation) {
        return new StructurePlaceSettings().setRotation(rotation).setMirror(Mirror.NONE)
                .addProcessor(BlockIgnoreProcessor.STRUCTURE_BLOCK);
    }

    /** The template, turned. */
    public static class Piece extends TemplateStructurePiece {
        public Piece(StructureTemplateManager manager, ResourceLocation template, BlockPos origin, Rotation rotation) {
            super(PIECE.get(), 0, manager, template, template.toString(), settings(rotation), origin);
        }

        public Piece(StructureTemplateManager manager, CompoundTag tag) {
            super(PIECE.get(), tag, manager, location -> settings(Rotation.valueOf(tag.getString("Rot"))));
        }

        @Override
        protected void addAdditionalSaveData(StructurePieceSerializationContext context, CompoundTag tag) {
            super.addAdditionalSaveData(context, tag);
            tag.putString("Rot", placeSettings.getRotation().name());
        }

        @Override
        protected void handleDataMarker(String name, BlockPos pos, ServerLevelAccessor level, RandomSource random,
                                        BoundingBox box) {
        }
    }
}
