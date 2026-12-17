package com.cogstocosmos.dungeons.run;

import com.cogstocosmos.dungeons.block.DungeonGateBlockEntity;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.world.ArenaLayout;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import java.util.function.Consumer;
import net.minecraft.commands.CommandBuildContext;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.commands.arguments.item.ItemArgument;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/**
 * {@code /ctcdungeons}: {@code leave} for everyone; {@code start}, {@code list}, {@code abort}, {@code selftest} and
 * {@code gate} for operators. Dungeons are named by id ({@code ctcdungeons:arena_moon}); a plain number means the
 * dungeon a key of that tier opens.
 */
public final class DungeonCommands {
    private DungeonCommands() {
    }

    private static final SuggestionProvider<CommandSourceStack> DUNGEONS = (context, builder) ->
            SharedSuggestionProvider.suggestResource(DungeonData.dungeons().keySet(), builder);

    public static void register(CommandDispatcher<CommandSourceStack> dispatcher, CommandBuildContext context) {
        dispatcher.register(Commands.literal("ctcdungeons")
                .then(Commands.literal("leave").executes(DungeonCommands::leave))
                .then(Commands.literal("start").requires(source -> source.hasPermission(2))
                        .then(Commands.argument("dungeon", ResourceLocationArgument.id()).suggests(DUNGEONS)
                                .executes(c -> start(c, List.of(c.getSource().getPlayerOrException())))
                                .then(Commands.argument("players", EntityArgument.players())
                                        .executes(c -> start(c, EntityArgument.getPlayers(c, "players"))))))
                .then(Commands.literal("list").requires(source -> source.hasPermission(2))
                        .executes(DungeonCommands::list))
                .then(Commands.literal("abort").requires(source -> source.hasPermission(2))
                        .then(Commands.argument("slot", IntegerArgumentType.integer(0))
                                .executes(DungeonCommands::abort)))
                .then(Commands.literal("selftest").requires(source -> source.hasPermission(2))
                        .then(Commands.argument("dungeon", ResourceLocationArgument.id()).suggests(DUNGEONS)
                                .executes(DungeonCommands::selfTest)))
                .then(Commands.literal("gate").requires(source -> source.hasPermission(2))
                        .then(Commands.argument("pos", BlockPosArgument.blockPos())
                                .executes(c -> gate(c, gate -> { }))
                                .then(Commands.literal("dungeon")
                                        .then(Commands.argument("dungeon", ResourceLocationArgument.id()).suggests(DUNGEONS)
                                                .executes(c -> gate(c, gate -> gate.setDungeon(dungeonId(c))))))
                                .then(Commands.literal("cost")
                                        .then(Commands.literal("none").executes(c -> gate(c, gate -> gate.setCost(ItemStack.EMPTY))))
                                        .then(Commands.argument("item", ItemArgument.item(context))
                                                .then(Commands.argument("count", IntegerArgumentType.integer(1, 64))
                                                        .executes(c -> {
                                                            ItemStack cost = ItemArgument.getItem(c, "item")
                                                                    .createItemStack(IntegerArgumentType.getInteger(c, "count"), false);
                                                            return gate(c, gate -> gate.setCost(cost));
                                                        }))))
                                .then(Commands.literal("uses")
                                        .then(Commands.literal("unlimited").executes(c -> gate(c, gate -> gate.setUses(DungeonGateBlockEntity.Uses.UNLIMITED))))
                                        .then(Commands.literal("per_player").executes(c -> gate(c, gate -> gate.setUses(DungeonGateBlockEntity.Uses.PER_PLAYER))))
                                        .then(Commands.literal("once").executes(c -> gate(c, gate -> gate.setUses(DungeonGateBlockEntity.Uses.ONCE)))))
                                .then(Commands.literal("cooldown")
                                        .then(Commands.argument("seconds", IntegerArgumentType.integer(0, 86400))
                                                .executes(c -> gate(c, gate -> gate.setCooldownSeconds(IntegerArgumentType.getInteger(c, "seconds"))))))
                                .then(Commands.literal("protect")
                                        .then(Commands.argument("radius", IntegerArgumentType.integer(0, 128))
                                                .executes(c -> gate(c, gate -> gate.setProtection(
                                                        IntegerArgumentType.getInteger(c, "radius"), gate.protectDown(), gate.protectUp())))
                                                .then(Commands.argument("down", IntegerArgumentType.integer(0, 128))
                                                        .then(Commands.argument("up", IntegerArgumentType.integer(0, 384))
                                                                .executes(c -> gate(c, gate -> gate.setProtection(
                                                                        IntegerArgumentType.getInteger(c, "radius"),
                                                                        IntegerArgumentType.getInteger(c, "down"),
                                                                        IntegerArgumentType.getInteger(c, "up"))))))))
                                .then(Commands.literal("reset").executes(c -> gate(c, DungeonGateBlockEntity::resetUses))))));
    }

    /** The dungeon argument: an id, or a tier number ({@code 12} parses as {@code minecraft:12}). */
    private static ResourceLocation dungeonId(CommandContext<CommandSourceStack> context) {
        ResourceLocation id = ResourceLocationArgument.getId(context, "dungeon");
        if (DungeonData.dungeon(id) == null && id.getNamespace().equals("minecraft") && id.getPath().matches("\\d{1,3}")) {
            ResourceLocation byTier = DungeonData.idOfTier(Integer.parseInt(id.getPath()));
            if (byTier != null) {
                return byTier;
            }
        }
        return id;
    }

    /** Changes a dungeon gate's settings (or none), then shows them. */
    private static int gate(CommandContext<CommandSourceStack> context, Consumer<DungeonGateBlockEntity> change)
            throws CommandSyntaxException {
        BlockPos pos = BlockPosArgument.getLoadedBlockPos(context, "pos");
        if (!(context.getSource().getLevel().getBlockEntity(pos) instanceof DungeonGateBlockEntity gate)) {
            context.getSource().sendFailure(Component.translatable("message.ctcdungeons.not_a_gate"));
            return 0;
        }
        change.accept(gate);
        context.getSource().sendSuccess(() -> Component.translatable("message.ctcdungeons.gate_info",
                gate.dungeon() == null ? "-" : gate.dungeon().toString(),
                gate.cost().isEmpty() ? Component.literal("-")
                        : Component.literal(gate.cost().getCount() + " x ").append(gate.cost().getHoverName()),
                gate.uses().key(), gate.cooldownSeconds(), gate.protectRadius() <= 0 ? "-"
                        : gate.protectRadius() + " (-" + gate.protectDown() + " / +" + gate.protectUp() + ")"), true);
        return 1;
    }

    private static int leave(CommandContext<CommandSourceStack> context) throws CommandSyntaxException {
        ServerPlayer player = context.getSource().getPlayerOrException();
        DungeonManager manager = DungeonManager.get(player.server);
        if (manager.runOf(player.getUUID()) == null) {
            context.getSource().sendFailure(Component.translatable("message.ctcdungeons.not_inside"));
            return 0;
        }
        manager.leave(player, DungeonManager.LeaveReason.EXIT);
        return 1;
    }

    private static int start(CommandContext<CommandSourceStack> context, Collection<ServerPlayer> players) {
        MinecraftServer server = context.getSource().getServer();
        ResourceLocation dungeon = dungeonId(context);
        Component error = DungeonManager.get(server).start(server, dungeon, new ArrayList<>(players), ItemStack.EMPTY,
                false);
        if (error != null) {
            context.getSource().sendFailure(error);
            return 0;
        }
        context.getSource().sendSuccess(() -> Component.translatable("message.ctcdungeons.started", dungeon.toString(), players.size()), true);
        return 1;
    }

    private static int list(CommandContext<CommandSourceStack> context) {
        Collection<DungeonRun> runs = DungeonManager.get(context.getSource().getServer()).runs();
        context.getSource().sendSuccess(() -> Component.translatable("message.ctcdungeons.list", runs.size()), false);
        for (DungeonRun run : runs) {
            String size = run.layout().isArena()
                    ? run.layout().arena().zones().size() + " zones" : run.layout().cells().size() + " rooms";
            context.getSource().sendSuccess(() -> Component.literal(String.format(
                    "  slot %d (%s): %s, %s, %d players, %d s left, %s", run.slot(),
                    run.layout().dimension().location(), run.layout().dungeon(), run.state(), run.members().size(),
                    run.ticksLeft() / 20, size)), false);
            if (run.layout().isArena()) {
                ArenaLayout arena = run.layout().arena();
                for (int i = 0; i <= arena.bossIndex(); i++) {
                    int index = i;
                    String state = run.cleared.contains(i) ? "cleared" : run.activated.contains(i) ? "active" : "waiting";
                    BlockPos top = arena.zone(i).top();
                    context.getSource().sendSuccess(() -> Component.literal(String.format("    %s %d at %d %d %d: %s",
                            index == arena.bossIndex() ? "boss zone" : "zone", index, top.getX(), top.getY(),
                            top.getZ(), state)), false);
                }
            }
        }
        return runs.size();
    }

    private static int abort(CommandContext<CommandSourceStack> context) {
        MinecraftServer server = context.getSource().getServer();
        DungeonManager manager = DungeonManager.get(server);
        DungeonRun run = manager.run(IntegerArgumentType.getInteger(context, "slot"));
        if (run == null) {
            context.getSource().sendFailure(Component.translatable("message.ctcdungeons.no_run"));
            return 0;
        }
        manager.end(server, run, DungeonManager.LeaveReason.ABORTED);
        context.getSource().sendSuccess(() -> Component.translatable("message.ctcdungeons.run_aborted", run.slot()), true);
        return 1;
    }

    private static int selfTest(CommandContext<CommandSourceStack> context) {
        MinecraftServer server = context.getSource().getServer();
        CommandSourceStack source = context.getSource();
        Component error = DungeonManager.get(server).startSelfTest(server, dungeonId(context),
                message -> source.sendSuccess(() -> message, false));
        if (error != null) {
            source.sendFailure(error);
            return 0;
        }
        source.sendSuccess(() -> Component.literal("Dungeon self test started; the result follows"), false);
        return 1;
    }
}
