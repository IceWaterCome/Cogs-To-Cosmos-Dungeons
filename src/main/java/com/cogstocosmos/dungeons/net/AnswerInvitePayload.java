package com.cogstocosmos.dungeons.net;

import com.cogstocosmos.dungeons.CtcDungeons;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Client to server: a player accepts or declines an invitation into a run. */
public record AnswerInvitePayload(int invite, boolean accept) implements CustomPacketPayload {
    public static final Type<AnswerInvitePayload> TYPE = new Type<>(CtcDungeons.id("answer_invite"));
    public static final StreamCodec<RegistryFriendlyByteBuf, AnswerInvitePayload> STREAM_CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_INT, AnswerInvitePayload::invite,
            ByteBufCodecs.BOOL, AnswerInvitePayload::accept,
            AnswerInvitePayload::new);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
