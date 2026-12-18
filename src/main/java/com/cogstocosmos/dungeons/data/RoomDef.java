package com.cogstocosmos.dungeons.data;

import com.mojang.serialization.Codec;
import java.util.List;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.resources.ResourceLocation;

/**
 * One room of the room pool, from {@code data/<namespace>/ctcdungeons/room/<name>.json}.
 *
 * @param type     pool the room belongs to
 * @param template structure template id, e.g. {@code ctcdungeons:room/combat_1}
 * @param weight   relative chance inside its pool
 * @param minTier  lowest tier that may use the room
 * @param zones    names of the dungeon zones the room may appear in; empty for any
 */
public record RoomDef(RoomType type, ResourceLocation template, int weight, int minTier, List<String> zones) {
    public static final Codec<RoomDef> CODEC = RecordCodecBuilder.create(i -> i.group(
            RoomType.CODEC.fieldOf("type").forGetter(RoomDef::type),
            ResourceLocation.CODEC.fieldOf("template").forGetter(RoomDef::template),
            Codec.intRange(1, 10000).optionalFieldOf("weight", 10).forGetter(RoomDef::weight),
            Codec.intRange(1, 100).optionalFieldOf("min_tier", 1).forGetter(RoomDef::minTier),
            Codec.STRING.listOf().optionalFieldOf("zones", List.of()).forGetter(RoomDef::zones)
    ).apply(i, RoomDef::new));

    /** Whether the room may appear in that zone; a dungeon without zones passes null. */
    public boolean fits(String zone) {
        return zone == null || zones.isEmpty() || zones.contains(zone);
    }
}
