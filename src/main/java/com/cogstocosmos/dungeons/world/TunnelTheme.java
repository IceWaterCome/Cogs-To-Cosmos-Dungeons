package com.cogstocosmos.dungeons.world;

import com.cogstocosmos.dungeons.CtcDungeons;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Looks of the tunnels between rooms, one per dungeon zone. Only the shell changes: the passage is always 4 x 4.
 *
 * <p>Themed shells can be broken, unlike dungeon stone, but the generator wraps them in a layer of dungeon stone, as
 * it does the rooms: nobody digs out of a tunnel. Blocks of mods that are missing fall back to dungeon stone.
 */
public enum TunnelTheme {
    STONE,
    /** The test complex zones: iron ribs and floor plates, walls in the zone's own brick and stripe. */
    COOLING, ASSEMBLY, IGNITION;

    /** Blocks between two ribs along the tunnel. */
    public static final int RIB_SPACING = 6;

    public static TunnelTheme byName(String name) {
        for (TunnelTheme theme : values()) {
            if (theme.name().equalsIgnoreCase(name)) {
                return theme;
            }
        }
        return STONE;
    }

    /**
     * The shell block at one position.
     *
     * @param along   position along the tunnel
     * @param across  0 to {@link Slots#TUNNEL_WIDTH} - 1 across it; 0 and the last are the side walls
     * @param height  0 (floor) to {@link Slots#TUNNEL_HEIGHT} - 1 (ceiling)
     */
    public BlockState shell(int along, int across, int height, RandomSource random) {
        int top = Slots.TUNNEL_HEIGHT - 1;
        boolean floor = height == 0;
        boolean ceiling = height == top;
        boolean rib = Math.floorMod(along, RIB_SPACING) == 0;
        boolean middle = across == 2 || across == 3;
        return switch (this) {
            case STONE -> ceiling && across == 2 && rib ? lamp() : stone();
            case COOLING, ASSEMBLY, IGNITION -> {
                if (floor) {
                    yield middle ? block("minecraft:polished_andesite") : block("minecraft:deepslate_tiles");
                }
                if (rib && ceiling && middle) {
                    yield this == COOLING ? block("minecraft:sea_lantern") : lamp();
                }
                if (rib || height == 1 || ceiling) {
                    yield block("createdeco:industrial_iron_sheet_metal");
                }
                if (height == 3) {
                    yield block(this == COOLING ? "minecraft:weathered_cut_copper"
                            : this == ASSEMBLY ? "createdeco:copper_sheet_metal" : "minecraft:red_terracotta");
                }
                yield block(this == COOLING ? "minecraft:tuff_bricks"
                        : this == ASSEMBLY ? "minecraft:bricks" : "minecraft:deepslate_bricks");
            }
        };
    }

    /** What goes inside the passage, on top of the floor or under the ceiling; air for most blocks. */
    public BlockState inside(int along, int across, int height) {
        return Blocks.AIR.defaultBlockState();
    }

    /** The bars that close the doorways of a room while its mobs live. */
    public BlockState door() {
        Block block = BuiltInRegistries.BLOCK.getOptional(ResourceLocation.parse(switch (this) {
            case STONE -> "minecraft:iron_bars";
            case COOLING, ASSEMBLY, IGNITION -> "createdeco:industrial_iron_bars";
        })).orElse(Blocks.AIR);
        return (block == Blocks.AIR ? Blocks.IRON_BARS : block).defaultBlockState();
    }

    private static BlockState stone() {
        return CtcDungeons.DUNGEON_STONE.get().defaultBlockState();
    }

    private static BlockState lamp() {
        return CtcDungeons.DUNGEON_LAMP.get().defaultBlockState();
    }

    private static BlockState block(String id) {
        Block block = BuiltInRegistries.BLOCK.getOptional(ResourceLocation.parse(id)).orElse(Blocks.AIR);
        return block == Blocks.AIR ? stone() : block.defaultBlockState();
    }
}
