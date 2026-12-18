package com.cogstocosmos.dungeons.block;

import com.cogstocosmos.dungeons.CtcDungeons;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Settings and use record of a dungeon gate: which dungeon it opens, what that costs, how often it can be used.
 *
 * <p>Set with {@code /ctcdungeons gate <pos> ...}, or as block entity data ({@code /data merge block}, or saved
 * inside a structure template, so a gate placed by world generation comes with its settings):
 * <pre>
 * {dungeon: "ctcdungeons:arena_moon", cost: {id: "minecraft:diamond", count: 2}, uses: "per_player", cooldown: 60}
 * </pre>
 */
public class DungeonGateBlockEntity extends BlockEntity {
    /** How often a gate opens. */
    public enum Uses {
        UNLIMITED,
        /** Once for every player (the one who uses it). */
        PER_PLAYER,
        /** Once in the world's life. */
        ONCE;

        public String key() {
            return name().toLowerCase(Locale.ROOT);
        }

        public static Uses byKey(String key) {
            for (Uses uses : values()) {
                if (uses.key().equals(key)) {
                    return uses;
                }
            }
            return UNLIMITED;
        }
    }

    private ResourceLocation dungeon;
    private ItemStack cost = ItemStack.EMPTY;
    private Uses uses = Uses.UNLIMITED;
    private int cooldownSeconds;
    private final Set<UUID> usedBy = new HashSet<>();
    private boolean used;
    private long lastUse = Long.MIN_VALUE;

    public DungeonGateBlockEntity(BlockPos pos, BlockState state) {
        super(CtcDungeons.DUNGEON_GATE_ENTITY.get(), pos, state);
    }

    @Override
    public void onLoad() {
        super.onLoad();
        // Existing saves have no tile indices. Defer until the neighbouring chunks are ready.
        if (level instanceof net.minecraft.server.level.ServerLevel server) {
            server.scheduleTick(worldPosition.above(), CtcDungeons.DUNGEON_PORTAL.get(), 2);
            server.scheduleTick(worldPosition.above(2), CtcDungeons.DUNGEON_PORTAL.get(), 2);
        }
    }

    public ResourceLocation dungeon() {
        return dungeon;
    }

    public ItemStack cost() {
        return cost;
    }

    public Uses uses() {
        return uses;
    }

    public int cooldownSeconds() {
        return cooldownSeconds;
    }

    public void setDungeon(ResourceLocation dungeon) {
        this.dungeon = dungeon;
        setChanged();
    }

    public void setCost(ItemStack cost) {
        this.cost = cost.copy();
        setChanged();
    }

    public void setUses(Uses uses) {
        this.uses = uses;
        setChanged();
    }

    public void setCooldownSeconds(int seconds) {
        this.cooldownSeconds = seconds;
        setChanged();
    }

    /** Forgets who used the gate, and when. */
    public void resetUses() {
        usedBy.clear();
        used = false;
        lastUse = Long.MIN_VALUE;
        setChanged();
    }

    /** Whether this player may still use the gate (uses only; cost and cooldown are checked apart). */
    public boolean usableBy(UUID player) {
        return switch (uses) {
            case UNLIMITED -> true;
            case PER_PLAYER -> !usedBy.contains(player);
            case ONCE -> !used;
        };
    }

    /** Seconds until the gate opens again, 0 when it is ready. */
    public int cooldownLeft(long gameTime) {
        if (cooldownSeconds <= 0 || lastUse == Long.MIN_VALUE) {
            return 0;
        }
        long left = lastUse + cooldownSeconds * 20L - gameTime;
        return left <= 0 ? 0 : (int) ((left + 19) / 20);
    }

    /** Records a successful start. */
    public void markUsed(UUID player, long gameTime) {
        usedBy.add(player);
        used = true;
        lastUse = gameTime;
        setChanged();
    }

    /** Takes back a use whose run was cancelled before anyone got in. */
    public void unmarkUsed(UUID player) {
        usedBy.remove(player);
        used = !usedBy.isEmpty();
        lastUse = Long.MIN_VALUE;
        setChanged();
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        if (dungeon != null) {
            tag.putString("dungeon", dungeon.toString());
        }
        if (!cost.isEmpty()) {
            tag.put("cost", cost.save(registries));
        }
        tag.putString("uses", uses.key());
        tag.putInt("cooldown", cooldownSeconds);
        tag.putInt("rev", REVISION);
        if (used) {
            tag.putBoolean("used", true);
        }
        if (!usedBy.isEmpty()) {
            ListTag list = new ListTag();
            usedBy.forEach(uuid -> list.add(NbtUtils.createUUID(uuid)));
            tag.put("usedBy", list);
        }
        if (lastUse != Long.MIN_VALUE) {
            tag.putLong("lastUse", lastUse);
        }
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        dungeon = tag.contains("dungeon") ? ResourceLocation.tryParse(tag.getString("dungeon")) : null;
        cost = tag.contains("cost") ? ItemStack.parse(registries, tag.getCompound("cost")).orElse(ItemStack.EMPTY)
                : ItemStack.EMPTY;
        uses = Uses.byKey(tag.getString("uses"));
        cooldownSeconds = Math.max(0, tag.getInt("cooldown"));
        used = tag.getBoolean("used");
        usedBy.clear();
        for (Tag element : tag.getList("usedBy", Tag.TAG_INT_ARRAY)) {
            usedBy.add(NbtUtils.loadUUID(element));
        }
        lastUse = tag.contains("lastUse") ? tag.getLong("lastUse") : Long.MIN_VALUE;
        if (tag.getInt("rev") < 1 && OLD_SITE_DUNGEON.equals(dungeon)) {
            // Launch sites generated before 0.3.0 led to the orbit arena, a stand-in for the dungeon below them
            dungeon = CtcDungeons.id("dungeon");
            cooldownSeconds = Math.max(cooldownSeconds, 30);
            setChanged();
        }
    }

    /** Version of the saved settings; gates saved by older versions of the mod carry none. */
    private static final int REVISION = 1;
    private static final ResourceLocation OLD_SITE_DUNGEON = CtcDungeons.id("arena_orbit");
}
