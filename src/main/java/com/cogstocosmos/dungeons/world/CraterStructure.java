package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.block.DungeonGateBlockEntity;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * A meteor crater cut into the terrain, with no template: a bowl of moon sand inside a raised rim, and the half-buried
 * sky stone meteorite in its middle. A tunnel leads into a chamber inside the meteorite, where a portal over a hidden
 * dungeon gate opens the dungeon. Everything is worked out per block from the crater's centre and seed, so the chunks
 * it spans agree whichever generates first.
 *
 * @param dungeon dungeon the gate opens
 * @param radius  radius of the bowl, without the rim
 */
public class CraterStructure extends Structure {
    public static final MapCodec<CraterStructure> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            settingsCodec(i),
            ResourceLocation.CODEC.fieldOf("dungeon").forGetter(s -> s.dungeon),
            Codec.intRange(16, 48).optionalFieldOf("radius", 30).forGetter(s -> s.radius)
    ).apply(i, CraterStructure::new));

    private static final DeferredRegister<StructureType<?>> TYPES =
            DeferredRegister.create(Registries.STRUCTURE_TYPE, CtcDungeons.MOD_ID);
    private static final DeferredRegister<StructurePieceType> PIECES =
            DeferredRegister.create(Registries.STRUCTURE_PIECE, CtcDungeons.MOD_ID);
    public static final DeferredHolder<StructureType<?>, StructureType<CraterStructure>> TYPE =
            TYPES.register("crater", () -> () -> CODEC);
    public static final DeferredHolder<StructurePieceType, StructurePieceType> PIECE =
            PIECES.register("crater", () -> (StructurePieceType.ContextlessType) Piece::new);

    /** Width of the rim outside the bowl. */
    static final int RIM = 7;
    /** Largest difference in ground height across the crater; rougher places get none. */
    private static final int MAX_SPREAD = 14;

    private final ResourceLocation dungeon;
    private final int radius;

    public CraterStructure(StructureSettings settings, ResourceLocation dungeon, int radius) {
        super(settings);
        this.dungeon = dungeon;
        this.radius = radius;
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
        ChunkPos chunk = context.chunkPos();
        int cx = chunk.getMiddleBlockX();
        int cz = chunk.getMiddleBlockZ();
        ChunkGenerator generator = context.chunkGenerator();
        int low = Integer.MAX_VALUE;
        int high = Integer.MIN_VALUE;
        int reach = radius + RIM;
        for (int a = -2; a <= 2; a++) {
            for (int b = -2; b <= 2; b++) {
                int y = generator.getBaseHeight(cx + a * reach / 2, cz + b * reach / 2,
                        Heightmap.Types.WORLD_SURFACE_WG, context.heightAccessor(), context.randomState());
                low = Math.min(low, y);
                high = Math.max(high, y);
            }
        }
        if (high - low > MAX_SPREAD) {
            return Optional.empty();
        }
        int ground = generator.getBaseHeight(cx, cz, Heightmap.Types.WORLD_SURFACE_WG, context.heightAccessor(),
                context.randomState()) - 1;
        // The bowl is up to radius / 3 deep and the meteorite sinks a few blocks further
        if (ground - radius / 3 - 12 <= context.heightAccessor().getMinBuildHeight()) {
            return Optional.empty();
        }
        BlockPos centre = new BlockPos(cx, ground, cz);
        long seed = context.random().nextLong();
        return Optional.of(new GenerationStub(centre, builder -> builder.addPiece(new Piece(centre, radius, dungeon, seed))));
    }

    /** The whole crater as one piece. */
    public static class Piece extends StructurePiece {
        private final BlockPos centre;
        private final int radius;
        private final ResourceLocation dungeon;
        private final long seed;

        Piece(BlockPos centre, int radius, ResourceLocation dungeon, long seed) {
            super(PIECE.get(), 0, box(centre, radius));
            this.centre = centre;
            this.radius = radius;
            this.dungeon = dungeon;
            this.seed = seed;
        }

        public Piece(CompoundTag tag) {
            super(PIECE.get(), tag);
            centre = new BlockPos(tag.getInt("CX"), tag.getInt("CY"), tag.getInt("CZ"));
            radius = tag.getInt("Radius");
            dungeon = ResourceLocation.parse(tag.getString("Dungeon"));
            seed = tag.getLong("Seed");
        }

        private static BoundingBox box(BlockPos centre, int radius) {
            int reach = radius + RIM + 1;
            return new BoundingBox(centre.getX() - reach, centre.getY() - radius / 3 - 14, centre.getZ() - reach,
                    centre.getX() + reach, centre.getY() + 24, centre.getZ() + reach);
        }

        @Override
        protected void addAdditionalSaveData(StructurePieceSerializationContext context, CompoundTag tag) {
            tag.putInt("CX", centre.getX());
            tag.putInt("CY", centre.getY());
            tag.putInt("CZ", centre.getZ());
            tag.putInt("Radius", radius);
            tag.putString("Dungeon", dungeon.toString());
            tag.putLong("Seed", seed);
        }

        // -------------------------------------------------------------- shape

        /** Deterministic noise in [0, 1) for a block position. */
        private double noise(int x, int y, int z) {
            long h = seed ^ (x * 0x9E3779B97F4A7C15L) ^ (y * 0xC2B2AE3D27D4EB4FL) ^ (z * 0x165667B19E3779F9L);
            h = (h ^ (h >>> 31)) * 0x94D049BB133111EBL;
            h ^= h >>> 29;
            return (h >>> 11) * 0x1.0p-53;
        }

        /** Smooth noise around the rim, by angle: the crater is not a perfect circle. */
        private double wobble(double angle) {
            double a = angle / (Math.PI * 2) * 12;
            int i = Mth.floor(a);
            double f = a - i;
            f = f * f * (3 - 2 * f);
            double n0 = noise(Math.floorMod(i, 12), 0, 0);
            double n1 = noise(Math.floorMod(i + 1, 12), 0, 0);
            return n0 + (n1 - n0) * f - .5;
        }

        /** Height of the rim above the ground, at a fraction of its width outwards (0 at the edge of the bowl). */
        private int rimLift(double angle, int x, int z, double t) {
            t = Math.clamp(t, 0, 1);
            return (int) Math.round((4 + 2 * wobble(angle + 1)) * (1 - t) * (1 - t) + noise(x, 4, z) * .8);
        }

        private int depth() {
            return radius / 3;
        }

        /** Height of the bowl floor at a distance from the centre (fraction of the radius). */
        private int floorAt(double t) {
            return centre.getY() - (int) Math.round(depth() * (1 - t * t));
        }

        /** Radius of the meteorite. */
        private int rock() {
            return Math.max(6, radius / 4);
        }

        private BlockPos rockCentre() {
            return centre.atY(floorAt(0) + 2);
        }

        /** The side the tunnel into the meteorite leaves from. */
        private Direction door() {
            return Direction.from2DDataValue((int) Math.floorMod(seed, 4));
        }

        private int chamberFloor() {
            return floorAt(0);
        }

        @Override
        public void postProcess(WorldGenLevel level, StructureManager structures, ChunkGenerator generator,
                                RandomSource random, BoundingBox chunkBox, ChunkPos chunkPos, BlockPos pivot) {
            BlockState sand = block("ad_astra:moon_sand", Blocks.ANDESITE);
            BlockState stone = block("ad_astra:moon_stone", Blocks.STONE);
            BlockState cobble = block("ad_astra:moon_cobblestone", Blocks.COBBLESTONE);
            BlockState scorch = Blocks.BLACKSTONE.defaultBlockState();
            BlockState basalt = Blocks.SMOOTH_BASALT.defaultBlockState();
            BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
            Direction entry = door();
            BlockState plate = block("ad_astra:steel_plating", Blocks.IRON_BLOCK);
            for (int x = chunkBox.minX(); x <= chunkBox.maxX(); x++) {
                for (int z = chunkBox.minZ(); z <= chunkBox.maxZ(); z++) {
                    int dx = x - centre.getX();
                    int dz = z - centre.getZ();
                    double angle = Math.atan2(dz, dx);
                    double r = radius * (1 + .12 * wobble(angle));
                    double d = Math.sqrt(dx * dx + dz * dz) + (noise(x, 0, z) - .5) * 1.4;
                    if (d > r + RIM && d > radius + RIM + 1) {
                        continue;
                    }
                    int top = level.getHeight(Heightmap.Types.WORLD_SURFACE_WG, x, z) - 1;
                    int forward = dx * entry.getStepX() + dz * entry.getStepZ();
                    int side = Math.abs(dx * entry.getStepZ() + dz * entry.getStepX());
                    // Cut a shallow breach through the lip. The first landing meets the airlock.
                    boolean path = forward >= rock() && forward <= radius + RIM && side <= 2;
                    if (!path && d > r + RIM) {
                        continue;
                    }
                    if (d < r || path) {
                        // The bowl: carve down to the floor, or fill up to it where the ground was lower. Near the
                        // edge the floor climbs to meet the top of the rim
                        int floor = Math.max(floorAt(d / r), centre.getY() + rimLift(angle, x, z, 0)
                                - (int) Math.round((r - d) * 1.1));
                        int run = forward - rock() - 2;
                        if (path) {
                            floor = chamberFloor() + Math.max(0, run) * depth() / (radius - rock() - 2);
                        }
                        if (path && forward > radius) {
                            double blend = (forward - radius) / (double) RIM;
                            floor = centre.getY() + (int) Math.round((top - centre.getY()) * blend);
                        }
                        for (int y = Math.max(top, floor + 1); y > floor; y--) {
                            set(level, chunkBox, pos.set(x, y, z), Blocks.AIR.defaultBlockState());
                        }
                        for (int y = top + 1; y < floor; y++) {
                            set(level, chunkBox, pos.set(x, y, z), stone);
                        }
                        // Broad ejecta fans break into exposed ledges near the rim.
                        double ray = Math.sin(angle * 9 + seed % 13 + d * .14 + 3 * wobble(angle));
                        double grain = noise(x, 2, z);
                        BlockState surface = sand;
                        if (d < r * .34 || ray > .55 + d / r * .45) {
                            surface = grain < .16 ? scorch : basalt;
                        } else if (d > r * .76 && ray < -.18) {
                            surface = grain < .22 ? cobble : stone;
                        }
                        if (path) {
                            surface = forward > radius ? sand : side == 2 ? (run % 5 == 0 ? Blocks.SEA_LANTERN.defaultBlockState() : plate)
                                    : run <= 1 ? plate : stone;
                        }
                        set(level, chunkBox, pos.set(x, floor, z), surface);
                        set(level, chunkBox, pos.set(x, floor - 1, z), noise(x, 3, z) < .3 ? cobble : stone);
                    } else {
                        // The rim: thrown-up ground, highest at the edge of the bowl
                        int target = Math.max(top, centre.getY()) + rimLift(angle, x, z, (d - r) / RIM);
                        if (top >= target) {
                            continue;
                        }
                        for (int y = top + 1; y <= target; y++) {
                            set(level, chunkBox, pos.set(x, y, z),
                                    y == target ? sand : noise(x, y, z) < .35 ? cobble : stone);
                        }
                        if (top >= 0) {
                            set(level, chunkBox, pos.set(x, top, z), stone);
                        }
                    }
                }
            }
            meteorite(level, chunkBox, pos);
            breach(level, chunkBox, pos, entry, plate, basalt);
        }

        /** The half-buried meteorite: a sky stone shell, hollow, a tunnel into it, the portal on the chamber floor. */
        private void meteorite(WorldGenLevel level, BoundingBox chunkBox, BlockPos.MutableBlockPos pos) {
            BlockState sky = block("ae2:sky_stone_block", Blocks.BLACKSTONE);
            BlockState smooth = block("ae2:smooth_sky_stone_block", Blocks.POLISHED_BLACKSTONE);
            BlockState glow = Blocks.PEARLESCENT_FROGLIGHT.defaultBlockState();
            BlockPos c = rockCentre();
            int m = rock();
            double inner = m - 2.5;
            Direction door = door();
            int floor = chamberFloor();
            for (int x = c.getX() - m - 1; x <= c.getX() + m + 1; x++) {
                for (int z = c.getZ() - m - 1; z <= c.getZ() + m + 1; z++) {
                    if (!chunkBox.isInside(x, chunkBox.minY(), z)) {
                        continue;
                    }
                    for (int y = c.getY() - m - 1; y <= c.getY() + m + 1; y++) {
                        double dx = x - c.getX(), dy = (y - c.getY()) * 1.15, dz = z - c.getZ();
                        double d = Math.sqrt(dx * dx + dy * dy + dz * dz) + (noise(x, y, z) - .5) * .9;
                        if (d > m) {
                            continue;
                        }
                        pos.set(x, y, z);
                        // Along the door direction from the centre, inside a 3 wide, 4 high cut
                        int along = dx * door.getStepX() + dz * door.getStepZ() > 0
                                ? (int) Math.round(Math.abs(dx * door.getStepX() + dz * door.getStepZ())) : -1;
                        int side = (int) Math.round(Math.abs(dx * door.getStepZ() + dz * door.getStepX()));
                        boolean tunnel = along >= 0 && side <= 1 && y > floor && y <= floor + 4;
                        if (d < inner && y > floor || tunnel) {
                            set(level, chunkBox, pos, Blocks.AIR.defaultBlockState());
                        } else if (y <= floor && d < inner) {
                            set(level, chunkBox, pos, y == floor ? smooth : sky);
                        } else {
                            boolean lamp = d < inner + 1.2 && (y == c.getY() + 1 || y == floor + 1)
                                    && Math.floorMod(x * 3 + z * 7, 4) == 0;
                            set(level, chunkBox, pos, lamp ? glow : noise(x, y, z) < .8 ? sky : smooth);
                        }
                    }
                }
            }
            // The tunnel runs on past the shell to the bowl floor
            for (int i = m - 1; i <= m + 2; i++) {
                for (int s = -1; s <= 1; s++) {
                    int x = c.getX() + door.getStepX() * i + door.getStepZ() * s;
                    int z = c.getZ() + door.getStepZ() * i + door.getStepX() * s;
                    for (int y = floor + 1; y <= floor + 4; y++) {
                        set(level, chunkBox, pos.set(x, y, z), Blocks.AIR.defaultBlockState());
                    }
                    set(level, chunkBox, pos.set(x, floor, z), smooth);
                }
            }
            // A 3 x 3 portal on the chamber floor over the hidden gate; tile ids as in DungeonPortalBlock (side 3)
            Block portal = CtcDungeons.DUNGEON_PORTAL.get();
            IntegerProperty tile = (IntegerProperty) portal.getStateDefinition().getProperty("tile");
            for (int i = -1; i <= 1; i++) {
                for (int k = -1; k <= 1; k++) {
                    BlockState state = portal.defaultBlockState();
                    if (tile != null) {
                        state = state.setValue(tile, 5 + (k + 1) * 3 + (i + 1));
                    }
                    set(level, chunkBox, pos.set(c.getX() + i, floor, c.getZ() + k), state);
                }
            }
            for (int i = -2; i <= 2; i += 4) {
                for (int k = -2; k <= 2; k += 4) {
                    set(level, chunkBox, pos.set(c.getX() + i, floor, c.getZ() + k), glow);
                }
            }
            pos.set(c.getX(), floor - 1, c.getZ());
            if (chunkBox.isInside(pos)) {
                level.setBlock(pos, CtcDungeons.DUNGEON_GATE.get().defaultBlockState(), 2);
                if (level.getBlockEntity(pos) instanceof DungeonGateBlockEntity gate) {
                    gate.setDungeon(dungeon);
                    gate.setUses(DungeonGateBlockEntity.Uses.UNLIMITED);
                    gate.setCooldownSeconds(30);
                }
            }
        }

        /** Tilted plates of fractured crust framing a recessed survey airlock. */
        private void breach(WorldGenLevel level, BoundingBox box, BlockPos.MutableBlockPos pos,
                            Direction entry, BlockState plate, BlockState basalt) {
            BlockState sky = block("ae2:sky_stone_block", Blocks.BLACKSTONE);
            BlockState light = Blocks.SEA_LANTERN.defaultBlockState();
            BlockState stripe = Blocks.ORANGE_TERRACOTTA.defaultBlockState();
            int m = rock();
            for (int sign : new int[]{-1, 1}) {
                for (int ridge = 0; ridge < 3; ridge++) {
                    int height = m + (sign < 0 ? 9 : 5) - ridge * 4;
                    for (int h = 0; h < height; h++) {
                        int width = 1 + (height - h) / 6;
                        for (int u = -width; u <= width; u++) {
                            for (int v = -1; v <= 1; v++) {
                                if (Math.abs(u) + Math.abs(v) > width || h + Math.abs(u) >= height) {
                                    continue;
                                }
                                int along = 3 - ridge * 4 - h / 3 + u;
                                int side = sign * (m - 2 + ridge * 2 + h / 5 + v);
                                BlockState rock = v == -1 && u == 0 && h % 6 == 4 ? light
                                        : v == 1 || h == height - 2 ? basalt : sky;
                                local(level, box, pos, entry, along, side, h, rock);
                            }
                        }
                    }
                }
            }
            for (int along = m - 1; along <= m + 1; along++) {
                for (int side = -3; side <= 3; side++) {
                    for (int h = 0; h <= 6; h++) {
                        int edge = Math.abs(side);
                        if (h == 6 && edge == 3) continue;
                        BlockState state = plate;
                        if (h > 0 && h <= 4 && edge < 2) {
                            state = Blocks.AIR.defaultBlockState();
                        } else if (along == m + 1) {
                            if (edge == 2 && h >= 2 && h <= 4 || h == 5 && edge <= 1) {
                                state = light;
                            } else if (edge == 3 && h == 1 || h == 6 && edge <= 1) {
                                state = stripe;
                            }
                        }
                        local(level, box, pos, entry, along, side, h, state);
                    }
                }
            }
        }

        private void local(WorldGenLevel level, BoundingBox box, BlockPos.MutableBlockPos pos,
                           Direction entry, int along, int side, int height, BlockState state) {
            int x = centre.getX() + entry.getStepX() * along + entry.getStepZ() * side;
            int z = centre.getZ() + entry.getStepZ() * along + entry.getStepX() * side;
            set(level, box, pos.set(x, chamberFloor() + height, z), state);
        }

        private static void set(WorldGenLevel level, BoundingBox chunkBox, BlockPos pos, BlockState state) {
            if (chunkBox.isInside(pos)) {
                level.setBlock(pos, state, 2);
            }
        }

        private static BlockState block(String id, Block fallback) {
            Block block = BuiltInRegistries.BLOCK.getOptional(ResourceLocation.parse(id)).orElse(fallback);
            return block.defaultBlockState();
        }
    }
}
