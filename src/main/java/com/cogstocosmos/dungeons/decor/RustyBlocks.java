package com.cogstocosmos.dungeons.decor;

import com.cogstocosmos.dungeons.CtcDungeons;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.phys.shapes.Shapes;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Rusted, broken-down look-alikes of machine parts, for the ruins that lead into dungeons. They do nothing and drop
 * nothing when broken, so a ruin is not a free source of machines.
 */
public final class RustyBlocks {
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(CtcDungeons.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(CtcDungeons.MOD_ID);
    private static final List<DeferredItem<BlockItem>> ALL_ITEMS = new ArrayList<>();

    public static final DeferredBlock<RustyAxisBlock> SHAFT = register("rusty_shaft",
            p -> new RustyAxisBlock(p, Block.box(6, 0, 6, 10, 16, 10)), metal().noOcclusion());
    public static final DeferredBlock<RustyAxisBlock> COGWHEEL = register("rusty_cogwheel",
            p -> new RustyAxisBlock(p, Shapes.or(Block.box(0, 6, 0, 16, 10, 16), Block.box(6, 0, 6, 10, 16, 10))),
            metal().noOcclusion());
    public static final DeferredBlock<RustyAxisBlock> LARGE_COGWHEEL = register("rusty_large_cogwheel",
            p -> new RustyAxisBlock(p, Shapes.or(Block.box(0, 5, 0, 16, 11, 16), Block.box(6, 0, 6, 10, 16, 10))),
            metal().noOcclusion());
    public static final DeferredBlock<RustyAxisBlock> GEARBOX = register("rusty_gearbox",
            p -> new RustyAxisBlock(p, Shapes.block()), metal());
    public static final DeferredBlock<RustyFacingBlock> PUMP = register("rusty_pump",
            p -> new RustyFacingBlock(p, Shapes.or(Block.box(3, 3, 3, 13, 13, 13), Block.box(2, 0, 2, 14, 3, 14),
                    Block.box(2, 13, 2, 14, 16, 14))), metal().noOcclusion());
    public static final DeferredBlock<RustyPipeBlock> PIPE = register("rusty_pipe", RustyPipeBlock::new,
            metal().noOcclusion());
    public static final DeferredBlock<RustyTankBlock> TANK = register("rusty_tank", RustyTankBlock::new, metal());
    public static final DeferredBlock<RustyShapedBlock> PRESS = register("rusty_press",
            p -> new RustyShapedBlock(p, Shapes.or(Block.box(0, 10, 0, 16, 16, 16), Block.box(3, 2, 3, 13, 10, 13),
                    Block.box(2, 0, 2, 14, 2, 14))), metal().noOcclusion());
    public static final DeferredBlock<RustyShapedBlock> BASIN = register("rusty_basin",
            p -> new RustyShapedBlock(p, Shapes.join(Block.box(1, 0, 1, 15, 14, 15), Block.box(3, 2, 3, 13, 14, 13),
                    net.minecraft.world.phys.shapes.BooleanOp.ONLY_FIRST)), metal().noOcclusion());
    public static final DeferredBlock<RustyFacingBlock> STEAM_ENGINE = register("rusty_steam_engine",
            p -> new RustyFacingBlock(p, Shapes.or(Block.box(1, 0, 1, 15, 3, 15), Block.box(3, 3, 3, 13, 15, 13))),
            metal().noOcclusion());
    public static final DeferredBlock<RustyFacingBlock> BEARING = register("rusty_bearing",
            p -> new RustyFacingBlock(p, Shapes.block()), metal());
    public static final DeferredBlock<RustySailBlock> SAIL_FRAME = register("rusty_sail_frame",
            p -> new RustySailBlock(p, Block.box(0, 6, 0, 16, 9, 16), false), wood().noOcclusion());
    public static final DeferredBlock<RustySailBlock> TORN_SAIL = register("torn_sail",
            p -> new RustySailBlock(p, Block.box(0, 6, 0, 16, 9, 16), true),
            wood().noOcclusion().sound(SoundType.WOOL));
    public static final DeferredBlock<RustyFacingBlock> HAND_CRANK = register("rusty_hand_crank",
            p -> new RustyFacingBlock(p, Block.box(5, 0, 5, 11, 9, 11)), wood().noOcclusion());
    public static final DeferredBlock<RustyRailBlock> RAIL = register("rusty_rail", RustyRailBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.TERRACOTTA_BROWN).strength(0.7F).noCollission()
                    .noLootTable().sound(SoundType.METAL));

    private RustyBlocks() {
    }

    public static void register(IEventBus modBus) {
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
    }

    public static List<DeferredItem<BlockItem>> items() {
        return ALL_ITEMS;
    }

    private static <B extends Block> DeferredBlock<B> register(String name, Function<BlockBehaviour.Properties, B> factory,
            BlockBehaviour.Properties properties) {
        DeferredBlock<B> block = BLOCKS.registerBlock(name, factory, properties);
        ALL_ITEMS.add(ITEMS.registerItem(name, p -> new RustyBlockItem(block.get(), p), new Item.Properties()));
        return block;
    }

    private static BlockBehaviour.Properties metal() {
        return BlockBehaviour.Properties.of().mapColor(MapColor.TERRACOTTA_BROWN).strength(2.0F, 6.0F).noLootTable()
                .sound(SoundType.METAL);
    }

    private static BlockBehaviour.Properties wood() {
        return BlockBehaviour.Properties.of().mapColor(MapColor.WOOD).strength(1.0F).noLootTable()
                .sound(SoundType.WOOD);
    }
}
