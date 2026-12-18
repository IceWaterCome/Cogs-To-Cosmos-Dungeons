package com.cogstocosmos.dungeons.net;

/**
 * Hands packets to client-only code. Only ever called on the client, so the screen classes never load on a
 * dedicated server.
 */
final class ClientCalls {
    private ClientCalls() {
    }

    static void showBriefing(ShowBriefingPayload payload) {
        com.cogstocosmos.dungeons.client.BriefingScreen.open(payload);
    }
}
