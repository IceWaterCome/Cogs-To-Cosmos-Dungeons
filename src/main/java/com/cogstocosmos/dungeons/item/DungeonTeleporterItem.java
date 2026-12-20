package com.cogstocosmos.dungeons.item;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.data.TierDef;
import com.cogstocosmos.dungeons.run.DungeonManager;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * A one-use ticket into a dungeon. Using it starts a new run of the recorded dungeon for the player alone, right where
 * they stand; leaving the run brings them back to that spot. The teleporter is used up when the run starts, and given
 * back if the start is cancelled.
 *
 * <p>The recorded dungeon is the {@link #TARGET} component. Without one the teleporter opens {@link #DEFAULT_DUNGEON},
 * so a plain item (from a shop, loot or {@code /give}) works as it is.
 */
public class DungeonTeleporterItem extends Item {
    public static final ResourceLocation DEFAULT_DUNGEON = CtcDungeons.id("dungeon");

    /** The recorded dungeon, and its name once a server has filled it in (the client has no dungeon data). */
    public record Target(ResourceLocation dungeon, Optional<Component> name) {
        public static final Codec<Target> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("dungeon").forGetter(Target::dungeon),
                ComponentSerialization.CODEC.optionalFieldOf("name").forGetter(Target::name)
        ).apply(i, Target::new));
        public static final StreamCodec<RegistryFriendlyByteBuf, Target> STREAM_CODEC = StreamCodec.composite(
                ResourceLocation.STREAM_CODEC, Target::dungeon,
                ByteBufCodecs.optional(ComponentSerialization.STREAM_CODEC), Target::name,
                Target::new);
    }

    private static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, CtcDungeons.MOD_ID);
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Target>> TARGET =
            COMPONENTS.registerComponentType("teleport_target",
                    builder -> builder.persistent(Target.CODEC).networkSynchronized(Target.STREAM_CODEC));

    public static void register(IEventBus modBus) {
        COMPONENTS.register(modBus);
    }

    public DungeonTeleporterItem(Properties properties) {
        super(properties.stacksTo(16).rarity(Rarity.UNCOMMON));
    }

    private static Target target(ItemStack stack) {
        Target target = stack.get(TARGET.get());
        return target != null ? target : new Target(DEFAULT_DUNGEON, Optional.empty());
    }

    private static Component name(Target target) {
        if (target.name().isPresent()) {
            return target.name().get();
        }
        TierDef tier = DungeonData.dungeon(target.dungeon());
        return tier != null ? tier.displayName() : Component.literal(target.dungeon().toString());
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (!(player instanceof ServerPlayer serverPlayer)) {
            return InteractionResultHolder.success(stack);
        }
        if (DungeonManager.isDungeon(level)) {
            player.displayClientMessage(Component.translatable("message.ctcdungeons.teleporter.inside_run"), true);
            return InteractionResultHolder.fail(stack);
        }
        Target target = target(stack);
        boolean pays = !player.hasInfiniteMaterials();
        // The run gives the teleporter back if its start is cancelled.
        ItemStack paid = pays ? stack.copyWithCount(1) : ItemStack.EMPTY;
        Component error = DungeonManager.get(serverPlayer.server)
                .startFromBlock(serverPlayer, player.blockPosition(), target.dungeon(), paid, List.of());
        if (error != null) {
            player.displayClientMessage(error, true);
            return InteractionResultHolder.fail(stack);
        }
        level.playSound(null, player.blockPosition(), SoundEvents.ENDERMAN_TELEPORT, SoundSource.PLAYERS, 1.0F, 1.0F);
        player.displayClientMessage(Component.translatable("message.ctcdungeons.teleporter.opening", name(target)), true);
        if (pays) {
            stack.shrink(1);
        }
        return InteractionResultHolder.consume(stack);
    }

    // Fill in the dungeon's name on the server, so the tooltip can show it.
    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        if (level.isClientSide || level.getGameTime() % 20 != 0) {
            return;
        }
        Target target = target(stack);
        if (target.name().isEmpty() && DungeonData.dungeon(target.dungeon()) != null) {
            stack.set(TARGET.get(), new Target(target.dungeon(), Optional.of(name(target))));
        }
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        Target target = target(stack);
        lines.add(Component.translatable("item.ctcdungeons.dungeon_teleporter.target",
                target.name().orElse(Component.literal(target.dungeon().toString())))
                .withStyle(ChatFormatting.LIGHT_PURPLE));
        lines.add(Component.translatable("item.ctcdungeons.dungeon_teleporter.single_use")
                .withStyle(ChatFormatting.GRAY));
    }
}
