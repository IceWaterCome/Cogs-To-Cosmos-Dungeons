package com.cogstocosmos.dungeons;

import com.cogstocosmos.dungeons.block.DungeonGateBlock;
import com.cogstocosmos.dungeons.block.DungeonGateBlockEntity;
import com.cogstocosmos.dungeons.block.DungeonPortalBlock;
import com.cogstocosmos.dungeons.net.DungeonNetwork;
import net.minecraft.world.level.block.entity.BlockEntityType;
import com.cogstocosmos.dungeons.block.DungeonAltarBlock;
import com.cogstocosmos.dungeons.block.DungeonExitBlock;
import com.cogstocosmos.dungeons.decor.RustyBlocks;
import com.cogstocosmos.dungeons.item.DungeonKeyItem;
import com.cogstocosmos.dungeons.run.DungeonEvents;
import com.cogstocosmos.dungeons.world.DungeonChunkGenerator;
import com.mojang.logging.LogUtils;
import com.mojang.serialization.MapCodec;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.slf4j.Logger;

/**
 * Dungeon instances for the Create: Cogs to Cosmos modpack.
 *
 * <p>Runs live in the dungeon dimensions: {@link #DUNGEON_LEVEL}, and the space dimensions (orbit, moon, mars), which
 * are Ad Astra planets hidden from travel. Every run owns a slot, a square of its dimension far away from the others
 * (see {@link com.cogstocosmos.dungeons.world.Slots}). Rooms are placed lazily while chunks
 * generate, from a layout that is fixed when the run starts. Everything ticks on the main server thread.
 */
@Mod(CtcDungeons.MOD_ID)
public final class CtcDungeons {
    public static final String MOD_ID = "ctcdungeons";
    public static final Logger LOGGER = LogUtils.getLogger();

    public static final ResourceKey<Level> DUNGEON_LEVEL = ResourceKey.create(Registries.DIMENSION, id("dungeon"));

    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    private static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, MOD_ID);
    private static final DeferredRegister<MapCodec<? extends ChunkGenerator>> CHUNK_GENERATORS =
            DeferredRegister.create(Registries.CHUNK_GENERATOR, MOD_ID);

    /** Wall, floor and ceiling of every room and tunnel. Cannot be broken, pushed or blown up. */
    public static final DeferredBlock<Block> DUNGEON_STONE = BLOCKS.registerSimpleBlock("dungeon_stone", unbreakable());
    /** Light source with the same protection as {@link #DUNGEON_STONE}. */
    public static final DeferredBlock<Block> DUNGEON_LAMP =
            BLOCKS.registerSimpleBlock("dungeon_lamp", unbreakable().lightLevel(state -> 15).sound(SoundType.GLASS));
    /** Way out of a run; placed by the generator in the start room and by the run in the boss room. */
    public static final DeferredBlock<DungeonExitBlock> DUNGEON_EXIT =
            BLOCKS.registerBlock("dungeon_exit", DungeonExitBlock::new, unbreakable().lightLevel(state -> 12));
    /** Players start a run by using a dungeon key on this block. */
    public static final DeferredBlock<DungeonAltarBlock> DUNGEON_ALTAR = BLOCKS.registerBlock("dungeon_altar",
            DungeonAltarBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_PURPLE).strength(3.5F, 1200.0F)
                    .requiresCorrectToolForDrops().lightLevel(state -> 7).sound(SoundType.STONE));

    /** Opens one named dungeon; placed by the pack (structures, quest sites), set up per block. */
    public static final DeferredBlock<DungeonGateBlock> DUNGEON_GATE =
            BLOCKS.registerBlock("dungeon_gate", DungeonGateBlock::new, unbreakable().lightLevel(state -> 10));
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<DungeonGateBlockEntity>> DUNGEON_GATE_ENTITY =
            BLOCK_ENTITIES.register("dungeon_gate",
                    () -> BlockEntityType.Builder.of(DungeonGateBlockEntity::new, DUNGEON_GATE.get()).build(null));

    /** The black surface (up to 9 x 9) over a hidden gate; using it uses the gate. */
    public static final DeferredBlock<DungeonPortalBlock> DUNGEON_PORTAL = BLOCKS.registerBlock("dungeon_portal",
            DungeonPortalBlock::new, unbreakable().mapColor(MapColor.COLOR_BLACK).lightLevel(state -> 6)
                    .sound(SoundType.AMETHYST));

    public static final DeferredItem<BlockItem> DUNGEON_PORTAL_ITEM = ITEMS.registerSimpleBlockItem(DUNGEON_PORTAL);
    public static final DeferredItem<BlockItem> DUNGEON_STONE_ITEM = ITEMS.registerSimpleBlockItem(DUNGEON_STONE);
    public static final DeferredItem<BlockItem> DUNGEON_LAMP_ITEM = ITEMS.registerSimpleBlockItem(DUNGEON_LAMP);
    public static final DeferredItem<BlockItem> DUNGEON_EXIT_ITEM = ITEMS.registerSimpleBlockItem(DUNGEON_EXIT);
    public static final DeferredItem<BlockItem> DUNGEON_ALTAR_ITEM = ITEMS.registerSimpleBlockItem(DUNGEON_ALTAR);
    public static final DeferredItem<BlockItem> DUNGEON_GATE_ITEM = ITEMS.registerSimpleBlockItem(DUNGEON_GATE);

    public static final DeferredItem<DungeonKeyItem> DUNGEON_KEY_1 = key(1);
    public static final DeferredItem<DungeonKeyItem> DUNGEON_KEY_2 = key(2);
    public static final DeferredItem<DungeonKeyItem> DUNGEON_KEY_3 = key(3);

    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> TAB = TABS.register("main",
            () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup." + MOD_ID))
                    .icon(() -> new ItemStack(DUNGEON_KEY_1.get()))
                    .displayItems((parameters, output) -> {
                        output.accept(DUNGEON_ALTAR_ITEM.get());
                        output.accept(DUNGEON_GATE_ITEM.get());
                        output.accept(DUNGEON_PORTAL_ITEM.get());
                        output.accept(DUNGEON_KEY_1.get());
                        output.accept(DUNGEON_KEY_2.get());
                        output.accept(DUNGEON_KEY_3.get());
                        output.accept(DUNGEON_STONE_ITEM.get());
                        output.accept(DUNGEON_LAMP_ITEM.get());
                        output.accept(DUNGEON_EXIT_ITEM.get());
                        RustyBlocks.items().forEach(item -> output.accept(item.get()));
                    })
                    .build());

    static {
        CHUNK_GENERATORS.register("dungeon", () -> DungeonChunkGenerator.CODEC);
    }

    public CtcDungeons(IEventBus modBus, ModContainer container) {
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        RustyBlocks.register(modBus);
        DungeonNetwork.register(modBus);
        com.cogstocosmos.dungeons.world.SiteStructure.register(modBus);
        TABS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        CHUNK_GENERATORS.register(modBus);
        container.registerConfig(ModConfig.Type.COMMON, Config.SPEC);
        DungeonEvents.register(NeoForge.EVENT_BUS);
        if (ModList.get().isLoaded("ad_astra")) {
            com.cogstocosmos.dungeons.compat.AdAstraCompat.register();
        }
    }

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(MOD_ID, path);
    }

    private static DeferredItem<DungeonKeyItem> key(int tier) {
        return ITEMS.registerItem("dungeon_key_" + tier, properties -> new DungeonKeyItem(tier, properties),
                new Item.Properties().stacksTo(16));
    }

    private static BlockBehaviour.Properties unbreakable() {
        return BlockBehaviour.Properties.of().mapColor(MapColor.DEEPSLATE).strength(-1.0F, 3600000.0F).noLootTable()
                .pushReaction(PushReaction.BLOCK).sound(SoundType.DEEPSLATE).isValidSpawn((s, l, p, t) -> false);
    }
}
