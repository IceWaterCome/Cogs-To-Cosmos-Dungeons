package com.cogstocosmos.dungeons.data;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.resources.ResourceLocation;

/**
 * The open-space layout of a tier ({@code "arena": {...}} in a tier file): instead of rooms and tunnels, one large
 * volume with floating asteroids, combat zones and a boss zone.
 *
 * <p>Every field is optional. Gravity, oxygen and sky come from the tier's dimension, not from here.
 *
 * @param asteroidDensity chance that a 32-block cell of space holds a small asteroid
 * @param minRadius       radius range of small asteroids
 * @param maxRadius       (at most 23)
 * @param bigChance       chance that a 128-block cell holds a big asteroid
 * @param bigMinRadius    radius range of big asteroids
 * @param bigMaxRadius    (at most 90)
 * @param oreChance       share of the inner blocks of an asteroid that are ore (from the tier's ore list)
 * @param shell           block of the outer layer of asteroids; unknown ids fall back to stone
 * @param core            block of the inside of asteroids
 * @param zones           number of combat zones; each is an asteroid with a flat top and a loot chest
 * @param zoneRadius      radius of a zone asteroid
 * @param zoneMobs        mobs per wave in a zone
 * @param waves           waves per zone; the next comes when most of the last one is dead
 * @param bossUnlock      zones to clear before the boss zone opens (capped at the number of zones)
 * @param bossRadius      radius of the boss asteroid
 */
public record ArenaDef(float asteroidDensity, int minRadius, int maxRadius, float bigChance, int bigMinRadius,
                       int bigMaxRadius, float oreChance, ResourceLocation shell, ResourceLocation core, int zones,
                       int zoneRadius, int zoneMobs, int waves, int bossUnlock, int bossRadius) {

    public static final int SMALL_CELL = 32;
    public static final int BIG_CELL = 128;

    public static final Codec<ArenaDef> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.floatRange(0F, 1F).optionalFieldOf("asteroid_density", 0.25F).forGetter(ArenaDef::asteroidDensity),
            Codec.intRange(2, 23).optionalFieldOf("min_radius", 3).forGetter(ArenaDef::minRadius),
            Codec.intRange(2, 23).optionalFieldOf("max_radius", 9).forGetter(ArenaDef::maxRadius),
            Codec.floatRange(0F, 1F).optionalFieldOf("big_chance", 0.35F).forGetter(ArenaDef::bigChance),
            Codec.intRange(4, 90).optionalFieldOf("big_min_radius", 14).forGetter(ArenaDef::bigMinRadius),
            Codec.intRange(4, 90).optionalFieldOf("big_max_radius", 26).forGetter(ArenaDef::bigMaxRadius),
            Codec.floatRange(0F, 1F).optionalFieldOf("ore_chance", 0.04F).forGetter(ArenaDef::oreChance),
            ResourceLocation.CODEC.optionalFieldOf("shell", ResourceLocation.withDefaultNamespace("stone"))
                    .forGetter(ArenaDef::shell),
            ResourceLocation.CODEC.optionalFieldOf("core", ResourceLocation.withDefaultNamespace("stone"))
                    .forGetter(ArenaDef::core),
            Codec.intRange(0, 16).optionalFieldOf("zones", 6).forGetter(ArenaDef::zones),
            Codec.intRange(5, 24).optionalFieldOf("zone_radius", 9).forGetter(ArenaDef::zoneRadius),
            Codec.intRange(0, 32).optionalFieldOf("zone_mobs", 5).forGetter(ArenaDef::zoneMobs),
            Codec.intRange(1, 10).optionalFieldOf("waves", 2).forGetter(ArenaDef::waves),
            Codec.intRange(0, 16).optionalFieldOf("boss_unlock", 4).forGetter(ArenaDef::bossUnlock),
            Codec.intRange(6, 32).optionalFieldOf("boss_radius", 14).forGetter(ArenaDef::bossRadius)
    ).apply(i, ArenaDef::new));
}
