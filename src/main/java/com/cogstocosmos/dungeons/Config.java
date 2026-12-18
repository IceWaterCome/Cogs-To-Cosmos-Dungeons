package com.cogstocosmos.dungeons;

import net.neoforged.neoforge.common.ModConfigSpec;

/** Server-wide limits. Per-dungeon balance lives in datapack files, see {@link com.cogstocosmos.dungeons.data.TierDef}. */
public final class Config {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.IntValue MAX_RUNS;
    public static final ModConfigSpec.IntValue MAX_PARTY_SIZE;
    public static final ModConfigSpec.IntValue PARTY_RADIUS;
    public static final ModConfigSpec.IntValue MAX_MOBS_PER_RUN;
    public static final ModConfigSpec.IntValue EXIT_DELAY_SECONDS;
    public static final ModConfigSpec.IntValue START_COOLDOWN_SECONDS;

    static {
        ModConfigSpec.Builder builder = new ModConfigSpec.Builder();
        MAX_RUNS = builder.comment("Maximum number of dungeon runs at the same time.")
                .defineInRange("maxRuns", 16, 1, 256);
        MAX_PARTY_SIZE = builder.comment("Maximum number of players in one run. A dungeon's max_players can lower it.")
                .defineInRange("maxPartySize", 4, 1, 16);
        PARTY_RADIUS = builder.comment("Players within this many blocks (plus 2) of a dungeon gate are invited to come along.")
                .defineInRange("partyRadius", 6, 1, 32);
        MAX_MOBS_PER_RUN = builder.comment("Rooms stop spawning mobs while a run has this many alive.")
                .defineInRange("maxMobsPerRun", 40, 1, 500);
        EXIT_DELAY_SECONDS = builder.comment("Seconds players may stay after the boss dies.")
                .defineInRange("exitDelaySeconds", 30, 5, 600);
        START_COOLDOWN_SECONDS = builder.comment("Seconds a player must wait between starting two runs at a gate.")
                .defineInRange("startCooldownSeconds", 30, 0, 3600);
        SPEC = builder.build();
    }

    private Config() {
    }
}
