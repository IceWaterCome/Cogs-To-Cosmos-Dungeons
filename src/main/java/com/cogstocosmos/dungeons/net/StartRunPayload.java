package com.cogstocosmos.dungeons.net;

import com.cogstocosmos.dungeons.CtcDungeons;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Client to server: the player who used a gate asks the players around to come along and starts the run. */
public record StartRunPayload(BlockPos gate) implements CustomPacketPayload {
    public static final Type<StartRunPayload> TYPE = new Type<>(CtcDungeons.id("start_run"));
    public static final StreamCodec<RegistryFriendlyByteBuf, StartRunPayload> STREAM_CODEC = StreamCodec.composite(
            BlockPos.STREAM_CODEC, StartRunPayload::gate, StartRunPayload::new);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
