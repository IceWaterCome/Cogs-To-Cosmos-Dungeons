package com.cogstocosmos.dungeons.net;

import com.cogstocosmos.dungeons.CtcDungeons;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/**
 * Server to client: open the entry screen of a dungeon.
 *
 * @param gate     the gate it opens; sent back when the player starts
 * @param briefing what to show
 * @param invite   0 for the player who used the gate (the screen offers to start), else the invitation to answer
 * @param from     who invites (empty for the player who used the gate)
 * @param seconds  time left to answer an invitation
 */
public record ShowBriefingPayload(BlockPos gate, Briefing briefing, int invite, String from, int seconds)
        implements CustomPacketPayload {
    public static final Type<ShowBriefingPayload> TYPE = new Type<>(CtcDungeons.id("show_briefing"));
    public static final StreamCodec<RegistryFriendlyByteBuf, ShowBriefingPayload> STREAM_CODEC = StreamCodec.composite(
            BlockPos.STREAM_CODEC, ShowBriefingPayload::gate,
            Briefing.STREAM_CODEC, ShowBriefingPayload::briefing,
            ByteBufCodecs.VAR_INT, ShowBriefingPayload::invite,
            ByteBufCodecs.STRING_UTF8, ShowBriefingPayload::from,
            ByteBufCodecs.VAR_INT, ShowBriefingPayload::seconds,
            ShowBriefingPayload::new);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
