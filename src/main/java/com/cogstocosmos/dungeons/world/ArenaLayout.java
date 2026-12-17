package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.data.ArenaDef;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.levelgen.synth.ImprovedNoise;

/**
 * The fixed plan of one arena run: its box, the spawn platform, the combat zones and the boss zone.
 *
 * <p>Immutable, so the chunk generator can read it from world generation threads; the noise that shapes asteroids is
 * built here, on the server thread, and only read afterwards. The arena settings are a copy taken when the run
 * started, so a datapack reload cannot change asteroids that are half generated.
 */
public final class ArenaLayout {
    /**
     * A zone: an asteroid cut flat at the top, so that mobs and players can stand on it.
     *
     * @param center centre of the sphere
     * @param radius radius of the sphere
     */
    public record Zone(BlockPos center, int radius) {
        /** Y of the flat top layer. */
        public int topY() {
            return center.getY() + radius / 2;
        }

        /** Where things stand on the plateau: one block above its centre. */
        public BlockPos top() {
            return new BlockPos(center.getX(), topY() + 1, center.getZ());
        }

        /** Radius of the flat top. */
        public int plateauRadius() {
            return (int) Math.sqrt(radius * radius - (radius / 2) * (radius / 2));
        }
    }

    /** Asteroids do not grow this close to the spawn point, the zones and the boss zone. */
    public static final int CLEARANCE = 12;

    private final ArenaDef def;
    private final int minX;
    private final int minY;
    private final int minZ;
    private final int maxX;
    private final int maxY;
    private final int maxZ;
    private final BlockPos spawn;
    private final List<Zone> zones;
    private final Zone boss;
    private final ImprovedNoise noise;

    public ArenaLayout(ArenaDef def, int minX, int minY, int minZ, int maxX, int maxY, int maxZ, BlockPos spawn,
                       List<Zone> zones, Zone boss, long seed) {
        this.def = def;
        this.minX = minX;
        this.minY = minY;
        this.minZ = minZ;
        this.maxX = maxX;
        this.maxY = maxY;
        this.maxZ = maxZ;
        this.spawn = spawn.immutable();
        this.zones = Collections.unmodifiableList(new ArrayList<>(zones));
        this.boss = boss;
        this.noise = new ImprovedNoise(RandomSource.create(seed ^ 0x5DEECE66DL));
    }

    public ArenaDef def() {
        return def;
    }

    public int minX() {
        return minX;
    }

    public int minY() {
        return minY;
    }

    public int minZ() {
        return minZ;
    }

    public int maxX() {
        return maxX;
    }

    public int maxY() {
        return maxY;
    }

    public int maxZ() {
        return maxZ;
    }

    /** Where players arrive: on the spawn platform. */
    public BlockPos spawn() {
        return spawn;
    }

    /** Where the exit back home stands on the spawn platform. */
    public BlockPos spawnExit() {
        return spawn.offset(-3, 0, 0);
    }

    public List<Zone> zones() {
        return zones;
    }

    public Zone boss() {
        return boss;
    }

    /** Zone by index; the boss zone has index {@code zones().size()}. */
    public Zone zone(int index) {
        return index == zones.size() ? boss : zones.get(index);
    }

    public int bossIndex() {
        return zones.size();
    }

    /** Zones the party must clear before the boss zone opens. */
    public int zonesToUnlockBoss() {
        return Math.min(def.bossUnlock(), zones.size());
    }

    public boolean contains(double x, double y, double z) {
        return x >= minX && x < maxX + 1 && y >= minY && y < maxY + 1 && z >= minZ && z < maxZ + 1;
    }

    /** How far a point lies outside the box; 0 inside. */
    public double distanceOutside(double x, double y, double z) {
        double dx = Math.max(0, Math.max(minX - x, x - (maxX + 1)));
        double dy = Math.max(0, Math.max(minY - y, y - (maxY + 1)));
        double dz = Math.max(0, Math.max(minZ - z, z - (maxZ + 1)));
        return Math.sqrt(dx * dx + dy * dy + dz * dz);
    }

    public BlockPos center() {
        return new BlockPos((minX + maxX) / 2, (minY + maxY) / 2, (minZ + maxZ) / 2);
    }

    /** Surface roughness of asteroids at a block, about -1 to 1. Thread safe. */
    public double roughness(double x, double y, double z) {
        return noise.noise(x * 0.08, y * 0.08, z * 0.08);
    }

    // ------------------------------------------------------------------ saving

    public CompoundTag save() {
        CompoundTag tag = new CompoundTag();
        tag.put("def", ArenaDef.CODEC.encodeStart(NbtOps.INSTANCE, def).getOrThrow());
        tag.putIntArray("box", new int[] {minX, minY, minZ, maxX, maxY, maxZ});
        tag.put("spawn", NbtUtils.writeBlockPos(spawn));
        ListTag list = new ListTag();
        for (Zone zone : zones) {
            list.add(saveZone(zone));
        }
        tag.put("zones", list);
        tag.put("boss", saveZone(boss));
        return tag;
    }

    private static CompoundTag saveZone(Zone zone) {
        CompoundTag tag = new CompoundTag();
        tag.put("center", NbtUtils.writeBlockPos(zone.center()));
        tag.putInt("radius", zone.radius());
        return tag;
    }

    private static Zone loadZone(CompoundTag tag) {
        return new Zone(NbtUtils.readBlockPos(tag, "center").orElse(BlockPos.ZERO), tag.getInt("radius"));
    }

    /** Null when the saved data cannot be read. */
    public static ArenaLayout load(CompoundTag tag, long seed) {
        ArenaDef def = ArenaDef.CODEC.parse(NbtOps.INSTANCE, tag.get("def")).result().orElse(null);
        int[] box = tag.getIntArray("box");
        if (def == null || box.length != 6) {
            return null;
        }
        List<Zone> zones = new ArrayList<>();
        for (Tag element : tag.getList("zones", Tag.TAG_COMPOUND)) {
            zones.add(loadZone((CompoundTag) element));
        }
        return new ArenaLayout(def, box[0], box[1], box[2], box[3], box[4], box[5],
                NbtUtils.readBlockPos(tag, "spawn").orElse(BlockPos.ZERO), zones,
                loadZone(tag.getCompound("boss")), seed);
    }

    /** Distance check used by the builder: keeps two spheres apart by a gap. */
    static boolean apart(BlockPos a, int radiusA, BlockPos b, int radiusB, int gap) {
        return a.distSqr(b) > Mth.square((double) radiusA + radiusB + gap);
    }
}
