package com.cogstocosmos.dungeons.data;

import com.mojang.serialization.Codec;
import net.minecraft.util.StringRepresentable;

/** What a room is for. Decides which template pool it is drawn from and what happens when players enter. */
public enum RoomType implements StringRepresentable {
    START("start"),
    COMBAT("combat"),
    ORE("ore"),
    TREASURE("treasure"),
    BOSS("boss");

    public static final Codec<RoomType> CODEC = StringRepresentable.fromEnum(RoomType::values);

    private final String name;

    RoomType(String name) {
        this.name = name;
    }

    @Override
    public String getSerializedName() {
        return name;
    }

    public static RoomType byName(String name) {
        for (RoomType type : values()) {
            if (type.name.equals(name)) {
                return type;
            }
        }
        return COMBAT;
    }
}
