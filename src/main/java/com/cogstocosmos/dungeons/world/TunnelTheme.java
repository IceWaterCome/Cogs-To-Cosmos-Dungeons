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
    COOLING, ASSEMBLY, IGNITION,
    /** The Selene Nuclear Plant zones: concrete service ducts with hazard stripes, hotter towards the reactor. */
    TURBINE, FUEL, REACTOR,
    /** The crash site zones: ship corridors of iron plating between ribs, lit in the zone's colour. */
    HOLD, CREW, ENGINE,
    /** The meteor crater zones: rough moon rock, then certus geode, then sky stone veined with fluix. */
    CRATER_FRACTURE, CRATER_GEODE, CRATER_CORE;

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
            case TURBINE, FUEL, REACTOR -> {
                if (floor) {
                    yield middle ? block(this == REACTOR ? "minecraft:polished_basalt" : "createdeco:industrial_iron_sheet_metal")
                            : block("minecraft:gray_concrete");
                }
                if (rib && ceiling && middle) {
                    yield block(this == TURBINE ? "minecraft:sea_lantern"
                            : this == FUEL ? "minecraft:verdant_froglight" : "minecraft:ochre_froglight");
                }
                if (rib) {
                    yield block("createdeco:industrial_iron_sheet_metal");
                }
                if (height == 1) {
                    yield block(this == TURBINE ? "minecraft:cyan_concrete"
                            : this == FUEL ? "minecraft:green_concrete" : "minecraft:orange_concrete");
                }
                if (ceiling) {
                    yield block("minecraft:polished_deepslate");
                }
                yield block(this == TURBINE ? "minecraft:deepslate_tiles"
                        : this == FUEL ? "minecraft:polished_deepslate" : "minecraft:polished_blackstone_bricks");
            }
            case HOLD, CREW, ENGINE -> {
                if (floor) {
                    yield middle ? block("createdeco:industrial_iron_sheet_metal") : block("ad_astra:iron_plateblock");
                }
                if (rib && ceiling && middle) {
                    yield block(this == HOLD ? "minecraft:ochre_froglight"
                            : this == CREW ? "ad_astra:glowing_iron_pillar" : "minecraft:shroomlight");
                }
                if (rib) {
                    yield block("ad_astra:iron_pillar");
                }
                if (ceiling) {
                    yield block("ad_astra:iron_plateblock");
                }
                if (height == 1 && this == HOLD) {
                    yield block(Math.floorMod(along, 2) == 0 ? "minecraft:yellow_concrete" : "minecraft:black_concrete");
                }
                if (height == 2) {
                    yield block(this == HOLD ? "minecraft:yellow_concrete"
                            : this == CREW ? "minecraft:light_blue_concrete" : "minecraft:red_concrete");
                }
                yield block(this == CREW ? "minecraft:light_gray_concrete"
                        : this == ENGINE ? "ad_astra:steel_plating" : "ad_astra:iron_plating");
            }
            case CRATER_FRACTURE, CRATER_GEODE, CRATER_CORE -> crater(along, across, height, rib, middle, random);
        };
    }

    /** A crater tunnel: a bored rock passage with a lit rib every few blocks. */
    private BlockState crater(int along, int across, int height, boolean rib, boolean middle, RandomSource random) {
        boolean floor = height == 0;
        boolean ceiling = height == Slots.TUNNEL_HEIGHT - 1;
        if (rib && ceiling && middle) {
            return block(this == CRATER_FRACTURE ? "minecraft:sea_lantern" : "ae2:quartz_vibrant_glass");
        }
        return switch (this) {
            case CRATER_FRACTURE -> floor ? block(middle ? "ad_astra:steel_plating" : "ad_astra:moon_stone")
                    : rib ? block(height == 1 ? "minecraft:orange_terracotta" : "ad_astra:steel_pillar")
                    : block(random.nextInt(4) == 0 ? "ad_astra:moon_cobblestone" : "ad_astra:moon_stone");
            case CRATER_GEODE -> floor ? block(middle ? "ae2:smooth_quartz_block" : "minecraft:calcite")
                    : rib ? block("ae2:quartz_pillar")
                    : block(random.nextInt(5) == 0 ? "minecraft:calcite" : "minecraft:smooth_basalt");
            default -> floor ? block(middle ? "ae2:fluix_block" : "ae2:smooth_sky_stone_block")
                    : rib ? block("ae2:sky_stone_brick")
                    : block(random.nextInt(4) == 0 ? "ae2:smooth_sky_stone_block" : "ae2:sky_stone_block");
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
            case CRATER_FRACTURE, CRATER_GEODE, CRATER_CORE -> "minecraft:iron_bars";
            case COOLING, ASSEMBLY, IGNITION, TURBINE, FUEL, REACTOR, HOLD, CREW, ENGINE -> "createdeco:industrial_iron_bars";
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
