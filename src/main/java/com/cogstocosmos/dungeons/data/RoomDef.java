package com.cogstocosmos.dungeons.data;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.resources.ResourceLocation;

/**
 * One room of the room pool, from {@code data/<namespace>/ctcdungeons/room/<name>.json}.
 *
 * @param type     pool the room belongs to
 * @param template structure template id, e.g. {@code ctcdungeons:room/combat_1}
 * @param weight   relative chance inside its pool
 * @param minTier  lowest tier that may use the room
 */
public record RoomDef(RoomType type, ResourceLocation template, int weight, int minTier) {
    public static final Codec<RoomDef> CODEC = RecordCodecBuilder.create(i -> i.group(
            RoomType.CODEC.fieldOf("type").forGetter(RoomDef::type),
            ResourceLocation.CODEC.fieldOf("template").forGetter(RoomDef::template),
            Codec.intRange(1, 10000).optionalFieldOf("weight", 10).forGetter(RoomDef::weight),
            Codec.intRange(1, 100).optionalFieldOf("min_tier", 1).forGetter(RoomDef::minTier)
    ).apply(i, RoomDef::new));
}
