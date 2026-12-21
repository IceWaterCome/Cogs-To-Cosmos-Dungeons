package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.mojang.serialization.MapCodec;
import java.util.ArrayList;
import java.util.BitSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Sets a {@link SiteStructure} into the terrain without a flat pad around it.
 *
 * <p>The template is split in two. Columns with buildings in them (the footprint) are placed as they are, on their
 * own ground layer, at the site's ground height. Every other column holds only loose ground decoration (sand, rock,
 * a dug trench, scattered heaps): it is not placed with the template but afterwards, shifted up or down so it sits
 * on the real terrain there. Between the two, the terrain is eased from the site's ground height back to its own
 * height over a band whose width wanders with noise, using the materials already on the surface, and a few loose
 * rocks are scattered on it.
 */
final class SiteBlend {
    /** Ground materials: blocks of these alone do not make a column part of the footprint. */
    private static final Set<String> LOOSE = Set.of(
            "minecraft:air", "minecraft:cave_air", "minecraft:sand", "minecraft:red_sand", "minecraft:gravel",
            "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:grass_block", "minecraft:stone",
            "minecraft:cobblestone", "minecraft:smooth_basalt",
            "ad_astra:moon_sand", "ad_astra:moon_stone", "ad_astra:moon_cobblestone", "ad_astra:moon_deepslate");
    /** Building blocks a column needs (at or above ground level) to count as footprint; fewer is debris. */
    private static final int SOLID = 2;
    /** Gaps up to twice this wide between footprint columns are closed. */
    private static final int CLOSE = 2;
    /** How much the band's width wanders, in blocks. */
    static final int WANDER = 5;
    /** Highest chance of a scattered rock, right at the footprint's edge. */
    private static final double SCATTER = 0.14;
    private static final int MAX_FILL = 24;

    private static final DeferredRegister<StructureProcessorType<?>> PROCESSORS =
            DeferredRegister.create(Registries.STRUCTURE_PROCESSOR, CtcDungeons.MOD_ID);
    static final DeferredHolder<StructureProcessorType<?>, StructureProcessorType<FootprintOnly>> FOOTPRINT_ONLY =
            PROCESSORS.register("site_footprint", () -> () -> FootprintOnly.CODEC);

    private static final Map<ResourceLocation, Shape> SHAPES = new ConcurrentHashMap<>();

    private SiteBlend() {
    }

    static void register(net.neoforged.bus.api.IEventBus modBus) {
        PROCESSORS.register(modBus);
    }

    static Shape shape(StructureTemplateManager manager, ResourceLocation id, int ground) {
        return SHAPES.computeIfAbsent(id, key -> Shape.of(manager.getOrCreate(key), ground));
    }

    /** What the template holds, per column. */
    record Shape(int sx, int sz, boolean[] footprint, BitSet[] occupied, List<Loose> loose) {
        boolean footprint(int x, int z) {
            return x >= 0 && z >= 0 && x < sx && z < sz && footprint[x * sz + z];
        }

        static Shape of(StructureTemplate template, int ground) {
            CompoundTag tag = template.save(new CompoundTag());
            ListTag size = tag.getList("size", Tag.TAG_INT);
            int sx = size.getInt(0);
            int sz = size.getInt(2);
            ListTag paletteTag = tag.contains("palette")
                    ? tag.getList("palette", Tag.TAG_COMPOUND)
                    : tag.getList("palettes", Tag.TAG_LIST).getList(0);
            List<BlockState> palette = new ArrayList<>();
            for (int i = 0; i < paletteTag.size(); i++) {
                palette.add(NbtUtils.readBlockState(BuiltInRegistries.BLOCK.asLookup(), paletteTag.getCompound(i)));
            }
            int[] solid = new int[sx * sz];
            BitSet[] occupied = new BitSet[sx * sz];
            List<Loose> all = new ArrayList<>();
            ListTag blocks = tag.getList("blocks", Tag.TAG_COMPOUND);
            for (int i = 0; i < blocks.size(); i++) {
                CompoundTag block = blocks.getCompound(i);
                ListTag p = block.getList("pos", Tag.TAG_INT);
                int x = p.getInt(0);
                int y = p.getInt(1);
                int z = p.getInt(2);
                BlockState state = palette.get(block.getInt("state"));
                if (state.is(Blocks.STRUCTURE_VOID)) {
                    continue;
                }
                int column = x * sz + z;
                if (occupied[column] == null) {
                    occupied[column] = new BitSet();
                }
                occupied[column].set(y);
                boolean looseBlock = LOOSE.contains(BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString());
                if (block.contains("nbt") || (!looseBlock && y >= ground)) {
                    solid[column] += block.contains("nbt") ? SOLID : 1;
                }
                all.add(new Loose(new BlockPos(x, y, z), state));
            }
            boolean[] raw = new boolean[sx * sz];
            for (int i = 0; i < raw.length; i++) {
                raw[i] = solid[i] >= SOLID;
            }
            boolean[] footprint = erode(dilate(raw, sx, sz, CLOSE), sx, sz, CLOSE);
            for (int i = 0; i < raw.length; i++) {
                footprint[i] |= raw[i];
            }
            List<Loose> loose = new ArrayList<>();
            for (Loose block : all) {
                if (!footprint[block.pos().getX() * sz + block.pos().getZ()]) {
                    loose.add(block);
                }
            }
            return new Shape(sx, sz, footprint, occupied, loose);
        }

        private static boolean[] dilate(boolean[] in, int sx, int sz, int r) {
            boolean[] out = new boolean[in.length];
            for (int x = 0; x < sx; x++) {
                for (int z = 0; z < sz; z++) {
                    if (!in[x * sz + z]) {
                        continue;
                    }
                    for (int dx = -r; dx <= r; dx++) {
                        for (int dz = -r; dz <= r; dz++) {
                            int a = x + dx;
                            int b = z + dz;
                            if (a >= 0 && b >= 0 && a < sx && b < sz) {
                                out[a * sz + b] = true;
                            }
                        }
                    }
                }
            }
            return out;
        }

        private static boolean[] erode(boolean[] in, int sx, int sz, int r) {
            boolean[] out = new boolean[in.length];
            for (int x = 0; x < sx; x++) {
                for (int z = 0; z < sz; z++) {
                    boolean all = true;
                    for (int dx = -r; dx <= r && all; dx++) {
                        for (int dz = -r; dz <= r && all; dz++) {
                            int a = x + dx;
                            int b = z + dz;
                            // Outside the template counts as set, so footprint at the template's edge survives
                            all = a < 0 || b < 0 || a >= sx || b >= sz || in[a * sz + b];
                        }
                    }
                    out[x * sz + z] = all;
                }
            }
            return out;
        }
    }

    /** A template block outside the footprint, in template coordinates. */
    record Loose(BlockPos pos, BlockState state) {
    }

    /** Places only the footprint columns of the template; the loose rest is placed by {@link #shape}. */
    static final class FootprintOnly extends StructureProcessor {
        static final MapCodec<FootprintOnly> CODEC = MapCodec.unit(() -> new FootprintOnly(null));
        @Nullable
        private final Shape shape;

        FootprintOnly(@Nullable Shape shape) {
            this.shape = shape;
        }

        @Override
        @SuppressWarnings("deprecation")
        public StructureTemplate.StructureBlockInfo processBlock(LevelReader level, BlockPos offset, BlockPos pos,
                StructureTemplate.StructureBlockInfo original, StructureTemplate.StructureBlockInfo placed,
                StructurePlaceSettings settings) {
            if (shape == null || shape.footprint(original.pos().getX(), original.pos().getZ())) {
                return placed;
            }
            return null;
        }

        @Override
        protected StructureProcessorType<?> getType() {
            return FOOTPRINT_ONLY.get();
        }
    }

    /**
     * Shapes the ground of one chunk around a placed site.
     *
     * @param origin   the template's placed corner
     * @param settings the template's place settings (its rotation)
     * @param surface  the y of the site's top ground block
     */
    static void apply(WorldGenLevel level, BoundingBox chunkBox, BoundingBox box, Shape shape, BlockPos origin,
                      StructurePlaceSettings settings, int surface, int width, List<BlockState> scatter,
                      BlockState fill, BlockState deep) {
        int margin = width + WANDER + 1;
        int gx = box.minX() - margin;
        int gz = box.minZ() - margin;
        int w = box.getXSpan() + 2 * margin;
        int h = box.getZSpan() + 2 * margin;
        int[] local = new int[w * h];
        java.util.Arrays.fill(local, -1);
        float[] distance = new float[w * h];
        java.util.Arrays.fill(distance, Float.MAX_VALUE);
        for (int x = 0; x < shape.sx(); x++) {
            for (int z = 0; z < shape.sz(); z++) {
                BlockPos world = StructureTemplate.calculateRelativePosition(settings, new BlockPos(x, 0, z)).offset(origin);
                int i = (world.getX() - gx) * h + (world.getZ() - gz);
                local[i] = x * shape.sz() + z;
                if (shape.footprint(x, z)) {
                    distance[i] = 0;
                }
            }
        }
        chamfer(distance, w, h);

        // The loose blocks of this chunk, by world column
        Map<Long, List<Loose>> looseHere = new java.util.HashMap<>();
        for (Loose block : shape.loose()) {
            BlockPos world = StructureTemplate.calculateRelativePosition(settings, block.pos()).offset(origin);
            if (world.getX() >= chunkBox.minX() && world.getX() <= chunkBox.maxX()
                    && world.getZ() >= chunkBox.minZ() && world.getZ() <= chunkBox.maxZ()) {
                looseHere.computeIfAbsent(BlockPos.asLong(world.getX(), 0, world.getZ()), k -> new ArrayList<>())
                        .add(new Loose(world, block.state().rotate(settings.getRotation())));
            }
        }

        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        int minX = Math.max(chunkBox.minX(), gx);
        int maxX = Math.min(chunkBox.maxX(), gx + w - 1);
        int minZ = Math.max(chunkBox.minZ(), gz);
        int maxZ = Math.min(chunkBox.maxZ(), gz + h - 1);
        for (int x = minX; x <= maxX; x++) {
            for (int z = minZ; z <= maxZ; z++) {
                int i = (x - gx) * h + (z - gz);
                float d = distance[i];
                if (d == 0) {
                    footprintColumn(level, pos, x, z, origin.getY(), surface, shape.occupied()[local[i]], fill, deep);
                    continue;
                }
                int natural = level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z) - 1;
                double band = width + WANDER * noise(x, z);
                int target = natural;
                if (d <= band) {
                    double t = Mth.smoothstep(d / band);
                    target = (int) Math.round(surface + (natural - surface) * t);
                    if (Math.abs(target - natural) <= MAX_FILL) {
                        if (target > natural) {
                            raise(level, pos, x, z, natural, target);
                        } else if (target < natural) {
                            lower(level, pos, x, z, natural, target);
                        }
                    } else {
                        target = natural;
                    }
                    if (!scatter.isEmpty()) {
                        RandomSource random = RandomSource.create(BlockPos.asLong(x, 7, z));
                        if (random.nextDouble() < SCATTER * (1 - d / band)) {
                            pos.set(x, target, z);
                            if (!level.getBlockState(pos).hasBlockEntity()) {
                                level.setBlock(pos, scatter.get(random.nextInt(scatter.size())), 2);
                            }
                        }
                    }
                }
                List<Loose> blocks = looseHere.get(BlockPos.asLong(x, 0, z));
                if (blocks != null) {
                    int shift = target - surface;
                    for (Loose block : blocks) {
                        pos.set(x, block.pos().getY() + shift, z);
                        if (!level.isOutsideBuildHeight(pos) && !level.getBlockState(pos).hasBlockEntity()) {
                            level.setBlock(pos, block.state(), 2);
                        }
                    }
                }
            }
        }
    }

    /** Under a building: fill the ground down to the terrain, and clear terrain poking up where the template has nothing. */
    private static void footprintColumn(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int bottom,
                                        int surface, @Nullable BitSet occupied, BlockState fill, BlockState deep) {
        for (int depth = 1; depth <= MAX_FILL; depth++) {
            pos.set(x, bottom - depth, z);
            if (pos.getY() <= level.getMinBuildHeight()) {
                break;
            }
            BlockState state = level.getBlockState(pos);
            if (!state.isAir() && state.getFluidState().isEmpty() && !state.canBeReplaced()) {
                break;
            }
            level.setBlock(pos, depth < 3 ? fill : deep, 2);
        }
        if (occupied == null || !occupied.get(0)) {
            // No ground layer in the template here: bring the terrain up to the site's ground
            int natural = level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z) - 1;
            if (natural < surface && surface - natural <= MAX_FILL) {
                raise(level, pos, x, z, natural, surface);
            }
        }
        int top = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1;
        for (int y = surface + 1; y <= Math.min(top, surface + MAX_FILL); y++) {
            if (occupied != null && occupied.get(y - bottom)) {
                continue;
            }
            pos.set(x, y, z);
            BlockState state = level.getBlockState(pos);
            if (!state.isAir() && LOOSE.contains(BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString())) {
                level.setBlock(pos, Blocks.AIR.defaultBlockState(), 2);
            }
        }
    }

    /** Builds the column up from {@code natural} to {@code target} with the blocks already on its surface. */
    private static void raise(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int natural, int target) {
        pos.set(x, natural, z);
        BlockState top = level.getBlockState(pos);
        pos.set(x, natural - 1, z);
        BlockState under = level.getBlockState(pos);
        if (top.isAir() || top.hasBlockEntity() || !top.getFluidState().isEmpty()) {
            return;
        }
        if (under.isAir() || under.hasBlockEntity() || !under.getFluidState().isEmpty()) {
            under = top;
        }
        pos.set(x, natural, z);
        level.setBlock(pos, under, 2);
        for (int y = natural + 1; y <= target; y++) {
            pos.set(x, y, z);
            BlockState here = level.getBlockState(pos);
            if (!here.isAir() && !here.canBeReplaced()) {
                return;
            }
            level.setBlock(pos, y == target ? top : under, 2);
        }
    }

    /** Cuts the column down from {@code natural} to {@code target}, keeping its surface block on top. */
    private static void lower(WorldGenLevel level, BlockPos.MutableBlockPos pos, int x, int z, int natural, int target) {
        pos.set(x, natural, z);
        BlockState top = level.getBlockState(pos);
        if (top.hasBlockEntity()) {
            return;
        }
        int ceiling = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1;
        for (int y = ceiling; y > target; y--) {
            pos.set(x, y, z);
            if (level.getBlockState(pos).hasBlockEntity()) {
                return;
            }
            level.setBlock(pos, Blocks.AIR.defaultBlockState(), 2);
        }
        pos.set(x, target, z);
        if (!level.getBlockState(pos).isAir()) {
            level.setBlock(pos, top, 2);
        }
    }

    /** Two-pass chamfer distance transform: each cell gets its distance to the nearest zero cell. */
    private static void chamfer(float[] d, int w, int h) {
        final float diagonal = 1.4142f;
        for (int x = 0; x < w; x++) {
            for (int z = 0; z < h; z++) {
                int i = x * h + z;
                if (x > 0) {
                    d[i] = Math.min(d[i], d[i - h] + 1);
                    if (z > 0) {
                        d[i] = Math.min(d[i], d[i - h - 1] + diagonal);
                    }
                    if (z < h - 1) {
                        d[i] = Math.min(d[i], d[i - h + 1] + diagonal);
                    }
                }
                if (z > 0) {
                    d[i] = Math.min(d[i], d[i - 1] + 1);
                }
            }
        }
        for (int x = w - 1; x >= 0; x--) {
            for (int z = h - 1; z >= 0; z--) {
                int i = x * h + z;
                if (x < w - 1) {
                    d[i] = Math.min(d[i], d[i + h] + 1);
                    if (z < h - 1) {
                        d[i] = Math.min(d[i], d[i + h + 1] + diagonal);
                    }
                    if (z > 0) {
                        d[i] = Math.min(d[i], d[i + h - 1] + diagonal);
                    }
                }
                if (z < h - 1) {
                    d[i] = Math.min(d[i], d[i + 1] + 1);
                }
            }
        }
    }

    /** Smooth value noise in [0, 1] with features about 9 blocks across. */
    private static double noise(int x, int z) {
        double fx = x / 9.0;
        double fz = z / 9.0;
        int x0 = Mth.floor(fx);
        int z0 = Mth.floor(fz);
        double tx = Mth.smoothstep(fx - x0);
        double tz = Mth.smoothstep(fz - z0);
        double a = Mth.lerp(tx, lattice(x0, z0), lattice(x0 + 1, z0));
        double b = Mth.lerp(tx, lattice(x0, z0 + 1), lattice(x0 + 1, z0 + 1));
        return Mth.lerp(tz, a, b);
    }

    private static double lattice(int x, int z) {
        long seed = x * 341873128712L + z * 132897987541L;
        seed = (seed ^ (seed >>> 31)) * 0x9E3779B97F4A7C15L;
        return ((seed >>> 11) & 0xFFFF) / 65535.0;
    }
}
