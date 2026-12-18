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
 * @param tier             difficulty number: rooms with a higher {@code min_tier} stay out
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
 * @param maxPlayers       most players in one run (the server's {@code maxPartySize} still applies); empty for that
 * @param partyScaling     how much stronger mobs get for each player past the first; empty for not at all
 * @param zones            depth zones of a room run, from the start outwards: each brings its own rooms, mobs, ores
 *                         and tunnels. Empty: one zone made of the dungeon's own mobs and ores
 * @param elite            the elite mob of every combat room; empty for none
 */
public record TierDef(int tier, int rooms, int timeSeconds, int mobsPerRoom, float healthMultiplier,
                      float damageMultiplier, List<WeightedId> mobs, List<BossDef> bosses, List<WeightedId> ores,
                      ResourceLocation commonLoot, ResourceLocation treasureLoot, ResourceLocation bossLoot,
                      int combatWeight, int oreWeight, int treasureWeight, ResourceLocation dimension,
                      Optional<ArenaDef> arena, Optional<Component> name, Optional<ResourceLocation> advancement,
                      Optional<BriefingDef> briefing, Optional<Integer> maxPlayers,
                      Optional<PartyScaling> partyScaling, List<ZoneDef> zones, Optional<EliteDef> elite) {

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

    private record Extra(Optional<Integer> maxPlayers, Optional<PartyScaling> partyScaling, List<ZoneDef> zones,
                         Optional<EliteDef> elite) {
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

    private static final MapCodec<Extra> EXTRA_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            Codec.intRange(1, 16).optionalFieldOf("max_players").forGetter(Extra::maxPlayers),
            PartyScaling.CODEC.optionalFieldOf("party_scaling").forGetter(Extra::partyScaling),
            ZoneDef.CODEC.listOf().optionalFieldOf("zones", List.of()).forGetter(Extra::zones),
            EliteDef.CODEC.optionalFieldOf("elite").forGetter(Extra::elite)
    ).apply(i, Extra::new));

    public static final Codec<TierDef> CODEC = Codec.mapPair(BASE_CODEC, Codec.mapPair(PLACE_CODEC, EXTRA_CODEC)).xmap(
            pair -> {
                Base b = pair.getFirst();
                Place p = pair.getSecond().getFirst();
                Extra e = pair.getSecond().getSecond();
                return new TierDef(b.tier(), b.rooms(), b.timeSeconds(), b.mobsPerRoom(), b.healthMultiplier(),
                        b.damageMultiplier(), b.mobs(), b.bosses(), b.ores(), b.commonLoot(), b.treasureLoot(),
                        b.bossLoot(), b.combatWeight(), b.oreWeight(), b.treasureWeight(), p.dimension(), p.arena(),
                        p.name(), p.advancement(), p.briefing(), e.maxPlayers(), e.partyScaling(), e.zones(), e.elite());
            },
            tier -> Pair.of(new Base(tier.tier(), tier.rooms(), tier.timeSeconds(), tier.mobsPerRoom(),
                    tier.healthMultiplier(), tier.damageMultiplier(), tier.mobs(), tier.bosses(), tier.ores(),
                    tier.commonLoot(), tier.treasureLoot(), tier.bossLoot(), tier.combatWeight(), tier.oreWeight(),
                    tier.treasureWeight()), Pair.of(new Place(tier.dimension(), tier.arena(), tier.name(),
                    tier.advancement(), tier.briefing()), new Extra(tier.maxPlayers(), tier.partyScaling(),
                    tier.zones(), tier.elite())))).codec();

    /** Most players in one run: the dungeon's own limit, but never more than the server's. */
    public int partyLimit(int serverLimit) {
        return Math.min(serverLimit, maxPlayers.orElse(serverLimit));
    }

    /** Number of zones of a room run: at least one. */
    public int zoneCount() {
        return Math.max(1, zones.size());
    }

    /** The zone of that index, or null for a dungeon without zones. */
    public ZoneDef zone(int index) {
        return zones.isEmpty() ? null : zones.get(Math.clamp(index, 0, zones.size() - 1));
    }

    /** Normal mobs of a zone. */
    public List<WeightedId> mobs(int zone) {
        ZoneDef def = zone(zone);
        return def != null && !def.mobs().isEmpty() ? def.mobs() : mobs;
    }

    /** Ores of a zone. */
    public List<WeightedId> ores(int zone) {
        ZoneDef def = zone(zone);
        return def != null && !def.ores().isEmpty() ? def.ores() : ores;
    }

    /** Mobs a combat room of a zone spawns. */
    public int mobsPerRoom(int zone) {
        ZoneDef def = zone(zone);
        return def != null && def.mobsPerRoom().isPresent() ? def.mobsPerRoom().get() : mobsPerRoom;
    }

    public ResourceLocation commonLoot(int zone) {
        ZoneDef def = zone(zone);
        return def != null && def.commonLoot().isPresent() ? def.commonLoot().get() : commonLoot;
    }

    public ResourceLocation treasureLoot(int zone) {
        ZoneDef def = zone(zone);
        return def != null && def.treasureLoot().isPresent() ? def.treasureLoot().get() : treasureLoot;
    }

    /**
     * How much stronger mobs get with more players, per player past the first.
     *
     * @param health     added to the health multiplier of normal and elite mobs
     * @param damage     added to their damage multiplier
     * @param bossHealth added to the boss's health multiplier
     * @param bossDamage added to the boss's damage multiplier
     */
    public record PartyScaling(float health, float damage, float bossHealth, float bossDamage) {
        public static final Codec<PartyScaling> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 10F).optionalFieldOf("health", 0F).forGetter(PartyScaling::health),
                Codec.floatRange(0F, 10F).optionalFieldOf("damage", 0F).forGetter(PartyScaling::damage),
                Codec.floatRange(0F, 10F).optionalFieldOf("boss_health", 0F).forGetter(PartyScaling::bossHealth),
                Codec.floatRange(0F, 10F).optionalFieldOf("boss_damage", 0F).forGetter(PartyScaling::bossDamage)
        ).apply(i, PartyScaling::new));
    }

    /**
     * One depth zone of a room run.
     *
     * @param name         id that rooms name in their {@code zones} list
     * @param mobsPerRoom  mobs a combat room spawns; empty for the dungeon's own
     * @param mobs         normal mobs; empty for the dungeon's own
     * @param ores         ores; empty for the dungeon's own
     * @param commonLoot   loot of chest markers; empty for the dungeon's own
     * @param treasureLoot loot of treasure markers; empty for the dungeon's own
     * @param tunnel       look of the tunnels: {@code stone}, {@code mine}, {@code foundry} or {@code lab}
     * @param label        name shown to players when they enter the zone; empty for none
     */
    public record ZoneDef(String name, Optional<Integer> mobsPerRoom, List<WeightedId> mobs, List<WeightedId> ores,
                          Optional<ResourceLocation> commonLoot, Optional<ResourceLocation> treasureLoot,
                          String tunnel, Optional<Component> label) {
        public static final Codec<ZoneDef> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("name").forGetter(ZoneDef::name),
                Codec.intRange(0, 32).optionalFieldOf("mobs_per_room").forGetter(ZoneDef::mobsPerRoom),
                WeightedId.CODEC.listOf().optionalFieldOf("mobs", List.of()).forGetter(ZoneDef::mobs),
                WeightedId.CODEC.listOf().optionalFieldOf("ores", List.of()).forGetter(ZoneDef::ores),
                ResourceLocation.CODEC.optionalFieldOf("common_loot").forGetter(ZoneDef::commonLoot),
                ResourceLocation.CODEC.optionalFieldOf("treasure_loot").forGetter(ZoneDef::treasureLoot),
                Codec.STRING.optionalFieldOf("tunnel", "stone").forGetter(ZoneDef::tunnel),
                ComponentSerialization.CODEC.optionalFieldOf("label").forGetter(ZoneDef::label)
        ).apply(i, ZoneDef::new));
    }

    /**
     * The elite of a combat room: one of its mobs, stronger, bigger, named and with its own loot.
     *
     * @param healthMultiplier on top of the normal mob health
     * @param damageMultiplier on top of the normal mob damage
     * @param scale            size multiplier
     * @param loot             loot table it drops; empty for its normal drops only
     */
    public record EliteDef(float healthMultiplier, float damageMultiplier, float scale,
                           Optional<ResourceLocation> loot) {
        public static final Codec<EliteDef> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0.1F, 100F).optionalFieldOf("health_multiplier", 3F).forGetter(EliteDef::healthMultiplier),
                Codec.floatRange(0.1F, 100F).optionalFieldOf("damage_multiplier", 1.5F).forGetter(EliteDef::damageMultiplier),
                Codec.floatRange(0.0625F, 16F).optionalFieldOf("scale", 1.2F).forGetter(EliteDef::scale),
                ResourceLocation.CODEC.optionalFieldOf("loot").forGetter(EliteDef::loot)
        ).apply(i, EliteDef::new));
    }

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
     * @param name             name shown over it and on the boss bar; empty for "Boss" and its type
     * @param minions          mobs it calls once, at half health (room runs); they come from its zone's mobs
     */
    public record BossDef(ResourceLocation entity, float health, float damageMultiplier, int weight, float scale,
                          Optional<Component> name, int minions) {
        public static final Codec<BossDef> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("entity").forGetter(BossDef::entity),
                Codec.floatRange(1F, 100000F).fieldOf("health").forGetter(BossDef::health),
                Codec.floatRange(0.1F, 100F).optionalFieldOf("damage_multiplier", 1F).forGetter(BossDef::damageMultiplier),
                Codec.intRange(1, 10000).optionalFieldOf("weight", 10).forGetter(BossDef::weight),
                Codec.floatRange(0.0625F, 16F).optionalFieldOf("scale", 1F).forGetter(BossDef::scale),
                ComponentSerialization.CODEC.optionalFieldOf("name").forGetter(BossDef::name),
                Codec.intRange(0, 16).optionalFieldOf("minions", 0).forGetter(BossDef::minions)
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
