package com.cogstocosmos.dungeons.data;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.mojang.datafixers.util.Pair;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;

/**
 * One dungeon, from {@code data/<namespace>/ctcdungeons/tier/<name>.json}. The file's id ({@code <namespace>:<name>})
 * names the dungeon: commands and dungeon gates start it by that id.
 *
 * @param tier             difficulty number: the dungeon key of that number starts the first dungeon (by id) of this
 *                         tier, and rooms with a higher {@code min_tier} stay out
 * @param rooms            number of rooms, start and boss room included
 * @param timeSeconds      time limit of a run
 * @param mobsPerRoom      mobs a combat room spawns (other rooms spawn half)
 * @param healthMultiplier multiplier on the max health of normal mobs
 * @param damageMultiplier multiplier on the attack damage of normal mobs
 * @param mobs             normal mob pool
 * @param bosses           boss pool
 * @param ores             blocks an ore marker turns into; unknown ids (missing mods) are skipped
 * @param commonLoot       loot table of chest markers
 * @param treasureLoot     loot table of treasure markers
 * @param bossLoot         loot the boss drops
 * @param combatWeight     relative share of combat rooms
 * @param oreWeight        relative share of ore rooms
 * @param treasureWeight   relative share of treasure rooms
 * @param dimension        dungeon dimension the runs of this tier take place in; its gravity, air and sky apply
 * @param arena            open-space layout; when absent, the tier builds rooms and tunnels
 * @param name             name shown to players (text or {@code {"translate": ...}}); default "Dungeon Tier N"
 * @param advancement      advancement every member gets when the boss dies, for quests to check
 * @param briefing         what the entry screen shows: description, extra objectives, rewards
 */
public record TierDef(int tier, int rooms, int timeSeconds, int mobsPerRoom, float healthMultiplier,
                      float damageMultiplier, List<WeightedId> mobs, List<BossDef> bosses, List<WeightedId> ores,
                      ResourceLocation commonLoot, ResourceLocation treasureLoot, ResourceLocation bossLoot,
                      int combatWeight, int oreWeight, int treasureWeight, ResourceLocation dimension,
                      Optional<ArenaDef> arena, Optional<Component> name, Optional<ResourceLocation> advancement,
                      Optional<BriefingDef> briefing) {

    /** The name shown in titles, the timer bar and messages. */
    public Component displayName() {
        return name.orElseGet(() -> Component.translatable("dungeon.ctcdungeons.tier", tier));
    }

    /** The 15 original fields: a record codec takes at most 16. */
    private record Base(int tier, int rooms, int timeSeconds, int mobsPerRoom, float healthMultiplier,
                        float damageMultiplier, List<WeightedId> mobs, List<BossDef> bosses, List<WeightedId> ores,
                        ResourceLocation commonLoot, ResourceLocation treasureLoot, ResourceLocation bossLoot,
                        int combatWeight, int oreWeight, int treasureWeight) {
    }

    private record Place(ResourceLocation dimension, Optional<ArenaDef> arena, Optional<Component> name,
                         Optional<ResourceLocation> advancement, Optional<BriefingDef> briefing) {
    }

    private static final MapCodec<Base> BASE_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            Codec.intRange(1, 100).fieldOf("tier").forGetter(Base::tier),
            Codec.intRange(2, 40).optionalFieldOf("rooms", 8).forGetter(Base::rooms),
            Codec.intRange(30, 36000).fieldOf("time_seconds").forGetter(Base::timeSeconds),
            Codec.intRange(0, 32).fieldOf("mobs_per_room").forGetter(Base::mobsPerRoom),
            Codec.floatRange(0.1F, 100F).optionalFieldOf("health_multiplier", 1F).forGetter(Base::healthMultiplier),
            Codec.floatRange(0.1F, 100F).optionalFieldOf("damage_multiplier", 1F).forGetter(Base::damageMultiplier),
            WeightedId.CODEC.listOf().fieldOf("mobs").forGetter(Base::mobs),
            BossDef.CODEC.listOf().fieldOf("bosses").forGetter(Base::bosses),
            WeightedId.CODEC.listOf().fieldOf("ores").forGetter(Base::ores),
            ResourceLocation.CODEC.fieldOf("common_loot").forGetter(Base::commonLoot),
            ResourceLocation.CODEC.fieldOf("treasure_loot").forGetter(Base::treasureLoot),
            ResourceLocation.CODEC.fieldOf("boss_loot").forGetter(Base::bossLoot),
            Codec.intRange(0, 1000).optionalFieldOf("combat_weight", 6).forGetter(Base::combatWeight),
            Codec.intRange(0, 1000).optionalFieldOf("ore_weight", 2).forGetter(Base::oreWeight),
            Codec.intRange(0, 1000).optionalFieldOf("treasure_weight", 2).forGetter(Base::treasureWeight)
    ).apply(i, Base::new));

    private static final MapCodec<Place> PLACE_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            ResourceLocation.CODEC.optionalFieldOf("dimension", CtcDungeons.DUNGEON_LEVEL.location())
                    .forGetter(Place::dimension),
            ArenaDef.CODEC.optionalFieldOf("arena").forGetter(Place::arena),
            ComponentSerialization.CODEC.optionalFieldOf("name").forGetter(Place::name),
            ResourceLocation.CODEC.optionalFieldOf("advancement").forGetter(Place::advancement),
            BriefingDef.CODEC.optionalFieldOf("briefing").forGetter(Place::briefing)
    ).apply(i, Place::new));

    public static final Codec<TierDef> CODEC = Codec.mapPair(BASE_CODEC, PLACE_CODEC).xmap(
            pair -> {
                Base b = pair.getFirst();
                return new TierDef(b.tier(), b.rooms(), b.timeSeconds(), b.mobsPerRoom(), b.healthMultiplier(),
                        b.damageMultiplier(), b.mobs(), b.bosses(), b.ores(), b.commonLoot(), b.treasureLoot(),
                        b.bossLoot(), b.combatWeight(), b.oreWeight(), b.treasureWeight(),
                        pair.getSecond().dimension(), pair.getSecond().arena(), pair.getSecond().name(),
                        pair.getSecond().advancement(), pair.getSecond().briefing());
            },
            tier -> Pair.of(new Base(tier.tier(), tier.rooms(), tier.timeSeconds(), tier.mobsPerRoom(),
                    tier.healthMultiplier(), tier.damageMultiplier(), tier.mobs(), tier.bosses(), tier.ores(),
                    tier.commonLoot(), tier.treasureLoot(), tier.bossLoot(), tier.combatWeight(), tier.oreWeight(),
                    tier.treasureWeight()), new Place(tier.dimension(), tier.arena(), tier.name(), tier.advancement(),
                    tier.briefing()))).codec();

    /** An id with a relative chance. */
    public record WeightedId(ResourceLocation id, int weight) {
        public static final Codec<WeightedId> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("id").forGetter(WeightedId::id),
                Codec.intRange(1, 10000).optionalFieldOf("weight", 10).forGetter(WeightedId::weight)
        ).apply(i, WeightedId::new));
    }

    /**
     * A boss: a normal entity type with fixed health and stronger attacks.
     *
     * @param entity           entity type id
     * @param health           max health in half hearts
     * @param damageMultiplier multiplier on its attack damage
     * @param weight           relative chance
     * @param scale            size multiplier (the scale attribute); a ghast at 3 makes a big flying boss
     */
    public record BossDef(ResourceLocation entity, float health, float damageMultiplier, int weight, float scale) {
        public static final Codec<BossDef> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("entity").forGetter(BossDef::entity),
                Codec.floatRange(1F, 100000F).fieldOf("health").forGetter(BossDef::health),
                Codec.floatRange(0.1F, 100F).optionalFieldOf("damage_multiplier", 1F).forGetter(BossDef::damageMultiplier),
                Codec.intRange(1, 10000).optionalFieldOf("weight", 10).forGetter(BossDef::weight),
                Codec.floatRange(0.0625F, 16F).optionalFieldOf("scale", 1F).forGetter(BossDef::scale)
        ).apply(i, BossDef::new));
    }

    /** Picks one entry by weight, or null when the list is empty. */
    public static WeightedId pick(List<WeightedId> list, RandomSource random) {
        int total = 0;
        for (WeightedId entry : list) {
            total += entry.weight();
        }
        if (total <= 0) {
            return null;
        }
        int roll = random.nextInt(total);
        for (WeightedId entry : list) {
            roll -= entry.weight();
            if (roll < 0) {
                return entry;
            }
        }
        return null;
    }

    public BossDef pickBoss(RandomSource random) {
        int total = 0;
        for (BossDef boss : bosses) {
            total += boss.weight();
        }
        if (total <= 0) {
            return null;
        }
        int roll = random.nextInt(total);
        for (BossDef boss : bosses) {
            roll -= boss.weight();
            if (roll < 0) {
                return boss;
            }
        }
        return null;
    }
}
