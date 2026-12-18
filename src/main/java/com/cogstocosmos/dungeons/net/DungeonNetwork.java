package com.cogstocosmos.dungeons.net;

import com.cogstocosmos.dungeons.run.PartyInvites;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.handling.IPayloadContext;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/** The packets of the entry screen. */
public final class DungeonNetwork {
    private DungeonNetwork() {
    }

    public static void register(IEventBus modBus) {
        modBus.addListener(DungeonNetwork::onRegister);
    }

    private static void onRegister(RegisterPayloadHandlersEvent event) {
        PayloadRegistrar registrar = event.registrar("1");
        registrar.playToClient(ShowBriefingPayload.TYPE, ShowBriefingPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientCalls.showBriefing(payload)));
        registrar.playToServer(StartRunPayload.TYPE, StartRunPayload.STREAM_CODEC, DungeonNetwork::onStart);
        registrar.playToServer(AnswerInvitePayload.TYPE, AnswerInvitePayload.STREAM_CODEC, DungeonNetwork::onAnswer);
    }

    private static void onStart(StartRunPayload payload, IPayloadContext context) {
        context.enqueueWork(() -> {
            if (context.player() instanceof ServerPlayer player) {
                PartyInvites.start(player, payload.gate());
            }
        });
    }

    private static void onAnswer(AnswerInvitePayload payload, IPayloadContext context) {
        context.enqueueWork(() -> {
            if (context.player() instanceof ServerPlayer player) {
                PartyInvites.answer(player, payload.invite(), payload.accept());
            }
        });
    }
}
