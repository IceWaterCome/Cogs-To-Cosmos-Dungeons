package com.cogstocosmos.dungeons.item;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.block.DungeonGateBlockEntity;
import com.cogstocosmos.dungeons.block.DungeonPortalBlock;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.data.TierDef;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * A one-use teleporter to a dungeon entrance. Sneak and use it on a dungeon portal (or gate) to record that entrance;
 * use it anywhere else to stand on the recorded portal. The teleporter is used up by the jump.
 */
public class DungeonTeleporterItem extends Item {
    /** The recorded entrance: the hidden gate's position and the dungeon's name at recording time. */
    public record Target(GlobalPos gate, Component name) {
        public static final Codec<Target> CODEC = RecordCodecBuilder.create(i -> i.group(
                GlobalPos.CODEC.fieldOf("gate").forGetter(Target::gate),
                ComponentSerialization.CODEC.fieldOf("name").forGetter(Target::name)
        ).apply(i, Target::new));
        public static final StreamCodec<RegistryFriendlyByteBuf, Target> STREAM_CODEC = StreamCodec.composite(
                GlobalPos.STREAM_CODEC, Target::gate,
                ComponentSerialization.STREAM_CODEC, Target::name,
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

    // Sneaking skips the portal's own screen, so the item gets the click.
    @Override
    public InteractionResult useOn(UseOnContext context) {
        Player player = context.getPlayer();
        if (player == null || !player.isShiftKeyDown()) {
            return InteractionResult.PASS;
        }
        Level level = context.getLevel();
        BlockPos gatePos = gateAt(level, context.getClickedPos());
        if (gatePos == null) {
            return InteractionResult.PASS;
        }
        if (level.isClientSide) {
            return InteractionResult.SUCCESS;
        }
        if (level.dimension().equals(CtcDungeons.DUNGEON_LEVEL)) {
            player.displayClientMessage(Component.translatable("message.ctcdungeons.teleporter.inside_run"), true);
            return InteractionResult.FAIL;
        }
        Component name = dungeonName(level, gatePos);
        ItemStack stack = context.getItemInHand();
        Target target = new Target(GlobalPos.of(level.dimension(), gatePos), name);
        if (stack.getCount() > 1) {
            // Record one of the stack, keep the rest blank.
            ItemStack recorded = stack.split(1);
            recorded.set(TARGET.get(), target);
            if (!player.getInventory().add(recorded)) {
                player.drop(recorded, false);
            }
        } else {
            stack.set(TARGET.get(), target);
        }
        level.playSound(null, gatePos, SoundEvents.LODESTONE_COMPASS_LOCK, SoundSource.PLAYERS, 1.0F, 1.0F);
        player.displayClientMessage(Component.translatable("message.ctcdungeons.teleporter.recorded", name), true);
        return InteractionResult.CONSUME;
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        Target target = stack.get(TARGET.get());
        if (target == null) {
            if (!level.isClientSide) {
                player.displayClientMessage(Component.translatable("message.ctcdungeons.teleporter.blank"), true);
            }
            return InteractionResultHolder.fail(stack);
        }
        if (!(player instanceof ServerPlayer serverPlayer)) {
            return InteractionResultHolder.success(stack);
        }
        if (level.dimension().equals(CtcDungeons.DUNGEON_LEVEL)) {
            player.displayClientMessage(Component.translatable("message.ctcdungeons.teleporter.inside_run"), true);
            return InteractionResultHolder.fail(stack);
        }
        ServerLevel destination = serverPlayer.server.getLevel(target.gate().dimension());
        BlockPos gatePos = target.gate().pos();
        // Reading the block entity loads the chunk; refuse if the entrance is gone.
        if (destination == null || !(destination.getBlockEntity(gatePos) instanceof DungeonGateBlockEntity)) {
            player.displayClientMessage(Component.translatable("message.ctcdungeons.teleporter.gone"), true);
            return InteractionResultHolder.fail(stack);
        }
        BlockPos stand = standingSpot(destination, gatePos);
        level.playSound(null, player.blockPosition(), SoundEvents.ENDERMAN_TELEPORT, SoundSource.PLAYERS, 1.0F, 1.0F);
        serverPlayer.teleportTo(destination, stand.getX() + 0.5, stand.getY(), stand.getZ() + 0.5,
                player.getYRot(), player.getXRot());
        serverPlayer.resetFallDistance();
        destination.playSound(null, stand, SoundEvents.ENDERMAN_TELEPORT, SoundSource.PLAYERS, 1.0F, 1.0F);
        serverPlayer.displayClientMessage(
                Component.translatable("message.ctcdungeons.teleporter.arrived", target.name()), true);
        stack.consume(1, player);
        return InteractionResultHolder.consume(stack);
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        return stack.has(TARGET.get()) || super.isFoil(stack);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        Target target = stack.get(TARGET.get());
        if (target == null) {
            lines.add(Component.translatable("item.ctcdungeons.dungeon_teleporter.blank")
                    .withStyle(ChatFormatting.GRAY));
            return;
        }
        BlockPos pos = target.gate().pos();
        lines.add(Component.translatable("item.ctcdungeons.dungeon_teleporter.target", target.name())
                .withStyle(ChatFormatting.LIGHT_PURPLE));
        lines.add(Component.translatable("item.ctcdungeons.dungeon_teleporter.where",
                        pos.getX(), pos.getY(), pos.getZ(), target.gate().dimension().location().toString())
                .withStyle(ChatFormatting.GRAY));
        lines.add(Component.translatable("item.ctcdungeons.dungeon_teleporter.single_use")
                .withStyle(ChatFormatting.DARK_GRAY));
    }

    private static BlockPos gateAt(Level level, BlockPos clicked) {
        BlockState state = level.getBlockState(clicked);
        if (state.getBlock() instanceof DungeonPortalBlock) {
            return DungeonPortalBlock.findGate(level, clicked);
        }
        return level.getBlockEntity(clicked) instanceof DungeonGateBlockEntity ? clicked : null;
    }

    private static Component dungeonName(Level level, BlockPos gatePos) {
        if (level.getBlockEntity(gatePos) instanceof DungeonGateBlockEntity gate && gate.dungeon() != null) {
            TierDef tier = DungeonData.dungeon(gate.dungeon());
            if (tier != null) {
                return tier.displayName();
            }
        }
        return Component.translatable("block.ctcdungeons.dungeon_gate");
    }

    /** The first free two-block space above the gate, which is on top of its portal. */
    private static BlockPos standingSpot(ServerLevel level, BlockPos gatePos) {
        BlockPos at = gatePos.above();
        for (int i = 0; i < 6; i++) {
            if (level.getBlockState(at).getCollisionShape(level, at).isEmpty()
                    && level.getBlockState(at.above()).getCollisionShape(level, at.above()).isEmpty()) {
                return at;
            }
            at = at.above();
        }
        return at;
    }
}
