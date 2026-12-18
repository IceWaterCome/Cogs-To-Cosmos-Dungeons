package com.cogstocosmos.dungeons.run;

import com.cogstocosmos.dungeons.Config;
import com.cogstocosmos.dungeons.block.DungeonGateBlockEntity;
import com.cogstocosmos.dungeons.data.BriefingDef;
import com.cogstocosmos.dungeons.data.DungeonData;
import com.cogstocosmos.dungeons.data.TierDef;
import com.cogstocosmos.dungeons.net.Briefing;
import com.cogstocosmos.dungeons.net.ShowBriefingPayload;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Entering a dungeon through a gate: the player who uses it sees the entry screen (what the run asks and gives); on
 * start, the players around are asked in the same screen whether they come along, and the run starts with those
 * who said yes once everyone answered or the time is up.
 */
public final class PartyInvites {
    /** Seconds the players asked have to answer. */
    public static final int ANSWER_SECONDS = 20;
    /** How far from the gate the players asked may stand, and how far everyone may wander before the start. */
    private static final double REACH = 16;

    private static final Map<Integer, Invite> INVITES = new HashMap<>();
    private static int nextId = 1;

    private PartyInvites() {
    }

    private static final class Invite {
        final int id;
        final ResourceKey<Level> dimension;
        final BlockPos gate;
        final UUID initiator;
        final Set<UUID> pending = new LinkedHashSet<>();
        final Set<UUID> accepted = new LinkedHashSet<>();
        final int deadline;

        Invite(int id, ResourceKey<Level> dimension, BlockPos gate, UUID initiator, int deadline) {
            this.id = id;
            this.dimension = dimension;
            this.gate = gate;
            this.initiator = initiator;
            this.deadline = deadline;
        }
    }

    // ------------------------------------------------------------------ steps

    /** A player used a gate (or a portal of one): show the entry screen. */
    public static void open(ServerPlayer player, BlockPos gatePos) {
        if (player instanceof FakePlayer) {
            return;
        }
        DungeonGateBlockEntity gate = gateAt(player.serverLevel(), gatePos);
        Component refusal = refusal(player, gate);
        if (refusal != null) {
            player.displayClientMessage(refusal, true);
            return;
        }
        TierDef tier = DungeonData.dungeon(gate.dungeon());
        List<String> names = new ArrayList<>();
        for (ServerPlayer other : candidates(player, gatePos)) {
            names.add(other.getGameProfile().getName());
        }
        PacketDistributor.sendToPlayer(player,
                new ShowBriefingPayload(gatePos, briefing(tier, gate, names), 0, "", 0));
    }

    /** The player who used the gate pressed start: ask the others, or start at once when nobody is around. */
    public static void start(ServerPlayer player, BlockPos gatePos) {
        if (player.distanceToSqr(Vec3.atCenterOf(gatePos)) > REACH * REACH) {
            return;
        }
        for (Invite invite : INVITES.values()) {
            if (invite.initiator.equals(player.getUUID())) {
                player.displayClientMessage(Component.translatable("message.ctcdungeons.invite_waiting"), true);
                return;
            }
        }
        DungeonGateBlockEntity gate = gateAt(player.serverLevel(), gatePos);
        Component refusal = refusal(player, gate);
        if (refusal == null) {
            refusal = costRefusal(player, gate);
        }
        if (refusal == null) {
            refusal = DungeonManager.get(player.server).startCooldown(player);
        }
        if (refusal != null) {
            player.displayClientMessage(refusal, true);
            return;
        }
        List<ServerPlayer> others = candidates(player, gatePos);
        if (others.isEmpty()) {
            launch(player, gatePos, List.of());
            return;
        }
        Invite invite = new Invite(nextId++, player.level().dimension(), gatePos.immutable(), player.getUUID(),
                player.server.getTickCount() + ANSWER_SECONDS * 20);
        TierDef tier = DungeonData.dungeon(gate.dungeon());
        List<String> names = new ArrayList<>();
        for (ServerPlayer other : others) {
            invite.pending.add(other.getUUID());
            names.add(other.getGameProfile().getName());
        }
        INVITES.put(invite.id, invite);
        Briefing briefing = briefing(tier, gate, names);
        for (ServerPlayer other : others) {
            PacketDistributor.sendToPlayer(other, new ShowBriefingPayload(gatePos, briefing, invite.id,
                    player.getGameProfile().getName(), ANSWER_SECONDS));
        }
        player.displayClientMessage(Component.translatable("message.ctcdungeons.invite_sent", others.size(),
                ANSWER_SECONDS), false);
    }

    /** A player answered an invitation. */
    public static void answer(ServerPlayer player, int id, boolean accept) {
        Invite invite = INVITES.get(id);
        if (invite == null || !invite.pending.remove(player.getUUID())) {
            return;
        }
        if (accept) {
            invite.accepted.add(player.getUUID());
        }
        ServerPlayer initiator = player.server.getPlayerList().getPlayer(invite.initiator);
        if (initiator != null) {
            initiator.displayClientMessage(Component.translatable(accept ? "message.ctcdungeons.invite_accepted"
                    : "message.ctcdungeons.invite_declined", player.getDisplayName()), false);
        }
        if (invite.pending.isEmpty()) {
            INVITES.remove(id);
            finish(player.server, invite);
        }
    }

    /** Starts the runs whose invitations ran out of time. */
    public static void tick(MinecraftServer server) {
        if (INVITES.isEmpty()) {
            return;
        }
        int now = server.getTickCount();
        for (Iterator<Invite> iterator = INVITES.values().iterator(); iterator.hasNext(); ) {
            Invite invite = iterator.next();
            if (now >= invite.deadline) {
                iterator.remove();
                finish(server, invite);
            }
        }
    }

    public static void clear() {
        INVITES.clear();
    }

    // ------------------------------------------------------------------ starting

    private static void finish(MinecraftServer server, Invite invite) {
        ServerPlayer initiator = server.getPlayerList().getPlayer(invite.initiator);
        if (initiator == null || initiator.level().dimension() != invite.dimension
                || initiator.distanceToSqr(Vec3.atCenterOf(invite.gate)) > REACH * REACH) {
            return;
        }
        List<ServerPlayer> members = new ArrayList<>();
        for (UUID uuid : invite.accepted) {
            ServerPlayer member = server.getPlayerList().getPlayer(uuid);
            if (member != null && member.isAlive() && member.level().dimension() == invite.dimension
                    && member.distanceToSqr(Vec3.atCenterOf(invite.gate)) <= REACH * REACH) {
                members.add(member);
            } else if (member != null) {
                member.displayClientMessage(Component.translatable("message.ctcdungeons.invite_too_far"), true);
            }
        }
        launch(initiator, invite.gate, members);
    }

    private static void launch(ServerPlayer initiator, BlockPos gatePos, List<ServerPlayer> members) {
        DungeonGateBlockEntity gate = gateAt(initiator.serverLevel(), gatePos);
        Component refusal = refusal(initiator, gate);
        if (refusal == null) {
            refusal = costRefusal(initiator, gate);
        }
        if (refusal != null) {
            initiator.displayClientMessage(refusal, true);
            return;
        }
        ItemStack cost = gate.cost();
        boolean pays = !cost.isEmpty() && !initiator.hasInfiniteMaterials();
        Component error = DungeonManager.get(initiator.server).startFromBlock(initiator, gatePos, gate.dungeon(),
                pays ? cost.copy() : ItemStack.EMPTY, members);
        if (error != null) {
            initiator.displayClientMessage(error, true);
            return;
        }
        if (pays) {
            take(initiator.getInventory(), cost);
        }
        gate.markUsed(initiator.getUUID(), initiator.level().getGameTime());
    }

    // ------------------------------------------------------------------ checks

    private static DungeonGateBlockEntity gateAt(ServerLevel level, BlockPos pos) {
        return level.isLoaded(pos) && level.getBlockEntity(pos) instanceof DungeonGateBlockEntity gate ? gate : null;
    }

    /** Why the player cannot use this gate now, or null. */
    private static Component refusal(ServerPlayer player, DungeonGateBlockEntity gate) {
        if (gate == null || gate.dungeon() == null || DungeonData.dungeon(gate.dungeon()) == null) {
            return Component.translatable("message.ctcdungeons.gate_unset");
        }
        if (!gate.usableBy(player.getUUID())) {
            return Component.translatable("message.ctcdungeons.gate_used");
        }
        int wait = gate.cooldownLeft(player.level().getGameTime());
        if (wait > 0) {
            return Component.translatable("message.ctcdungeons.gate_cooldown", wait);
        }
        return null;
    }

    private static Component costRefusal(ServerPlayer player, DungeonGateBlockEntity gate) {
        ItemStack cost = gate.cost();
        if (cost.isEmpty() || player.hasInfiniteMaterials() || count(player.getInventory(), cost) >= cost.getCount()) {
            return null;
        }
        return Component.translatable("message.ctcdungeons.gate_cost", cost.getCount(), cost.getHoverName());
    }

    private static int count(Inventory inventory, ItemStack wanted) {
        int count = 0;
        for (int i = 0; i < inventory.getContainerSize(); i++) {
            ItemStack stack = inventory.getItem(i);
            if (ItemStack.isSameItemSameComponents(stack, wanted)) {
                count += stack.getCount();
            }
        }
        return count;
    }

    private static void take(Inventory inventory, ItemStack wanted) {
        int left = wanted.getCount();
        for (int i = 0; i < inventory.getContainerSize() && left > 0; i++) {
            ItemStack stack = inventory.getItem(i);
            if (ItemStack.isSameItemSameComponents(stack, wanted)) {
                int taken = Math.min(left, stack.getCount());
                stack.shrink(taken);
                left -= taken;
            }
        }
    }

    /** The players near the gate who would be asked, nearest first, as many as fit into a party. */
    private static List<ServerPlayer> candidates(ServerPlayer initiator, BlockPos gatePos) {
        DungeonManager manager = DungeonManager.get(initiator.server);
        List<ServerPlayer> nearby = initiator.serverLevel().getEntitiesOfClass(ServerPlayer.class,
                new AABB(gatePos).inflate(Config.PARTY_RADIUS.get() + 2), other -> other != initiator
                        && other.isAlive() && !other.isSpectator() && !(other instanceof FakePlayer)
                        && manager.runOf(other.getUUID()) == null);
        Vec3 center = Vec3.atCenterOf(gatePos);
        nearby.sort(Comparator.comparingDouble(other -> other.distanceToSqr(center)));
        DungeonGateBlockEntity gate = gateAt(initiator.serverLevel(), gatePos);
        TierDef tier = gate == null ? null : DungeonData.dungeon(gate.dungeon());
        int room = (tier != null ? tier.partyLimit(Config.MAX_PARTY_SIZE.get()) : Config.MAX_PARTY_SIZE.get()) - 1;
        return nearby.size() > room ? new ArrayList<>(nearby.subList(0, room)) : nearby;
    }

    // ------------------------------------------------------------------ screen contents

    private static Briefing briefing(TierDef tier, DungeonGateBlockEntity gate, List<String> party) {
        BriefingDef def = tier.briefing().orElse(null);
        List<Component> objectives = new ArrayList<>();
        if (tier.arena().isPresent()) {
            int zones = tier.arena().get().zones();
            objectives.add(Component.translatable("screen.ctcdungeons.objective.zones", zones,
                    Math.min(zones, tier.arena().get().bossUnlock())));
        } else {
            objectives.add(Component.translatable("screen.ctcdungeons.objective.rooms", tier.rooms()));
        }
        MutableComponent bosses = null;
        Set<ResourceLocation> seen = new LinkedHashSet<>();
        for (TierDef.BossDef boss : tier.bosses()) {
            if (seen.add(boss.entity())) {
                Component name = boss.name().orElseGet(() -> BuiltInRegistries.ENTITY_TYPE.getOptional(boss.entity())
                        .map(type -> type.getDescription()).orElse(Component.literal(boss.entity().toString())));
                bosses = bosses == null ? name.copy() : bosses.append(" / ").append(name);
            }
        }
        if (bosses != null) {
            objectives.add(Component.translatable("screen.ctcdungeons.objective.boss", bosses));
        }
        objectives.add(Component.translatable("screen.ctcdungeons.objective.time",
                Math.max(1, Math.round(tier.timeSeconds() / 60F))));
        List<ItemStack> rewards = new ArrayList<>();
        if (def != null) {
            objectives.addAll(def.objectives());
            for (BriefingDef.Reward reward : def.rewards()) {
                BuiltInRegistries.ITEM.getOptional(reward.id())
                        .ifPresent(item -> rewards.add(new ItemStack(item, reward.count())));
            }
        }
        Component description = def != null && def.description().isPresent() ? def.description().get()
                : Component.empty();
        int maxParty = tier.partyLimit(Config.MAX_PARTY_SIZE.get());
        tier.partyScaling().ifPresent(scaling -> {
            if (maxParty > 1 && scaling.health() > 0F) {
                objectives.add(Component.translatable("screen.ctcdungeons.objective.scaling",
                        Math.round(scaling.health() * 100), Math.round(scaling.damage() * 100)));
            }
        });
        return new Briefing(tier.displayName(), description, objectives, rewards, gate.cost().copy(), party, maxParty);
    }
}
