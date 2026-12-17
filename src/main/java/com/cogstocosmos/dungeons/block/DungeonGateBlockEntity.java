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
 * {dungeon: "ctcdungeons:arena_moon", cost: {id: "minecraft:diamond", count: 2}, uses: "per_player", cooldown: 60,
 *  protect: 42, protectDown: 8, protectUp: 48}
 * </pre>
 * {@code protect} is the half width of a box around the gate (0: none) in which the structure cannot be broken,
 * from {@code protectDown} blocks below the gate to {@code protectUp} above it; see {@link GateProtection}.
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
    private int protectRadius;
    private int protectDown = 8;
    private int protectUp = 48;

    public DungeonGateBlockEntity(BlockPos pos, BlockState state) {
        super(CtcDungeons.DUNGEON_GATE_ENTITY.get(), pos, state);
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

    public int protectRadius() {
        return protectRadius;
    }

    public int protectDown() {
        return protectDown;
    }

    public int protectUp() {
        return protectUp;
    }

    public void setProtection(int radius, int down, int up) {
        protectRadius = Math.max(0, radius);
        protectDown = Math.max(0, down);
        protectUp = Math.max(0, up);
        setChanged();
    }

    /** Whether this gate's box covers a position. */
    public boolean protects(BlockPos pos) {
        if (protectRadius <= 0) {
            return false;
        }
        BlockPos gate = getBlockPos();
        int dy = pos.getY() - gate.getY();
        return Math.abs(pos.getX() - gate.getX()) <= protectRadius && Math.abs(pos.getZ() - gate.getZ()) <= protectRadius
                && dy >= -protectDown && dy <= protectUp;
    }

    @Override
    public void onLoad() {
        super.onLoad();
        GateProtection.add(this);
    }

    @Override
    public void setRemoved() {
        super.setRemoved();
        GateProtection.remove(this);
    }

    @Override
    public void onChunkUnloaded() {
        super.onChunkUnloaded();
        GateProtection.remove(this);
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
        tag.putInt("protect", protectRadius);
        tag.putInt("protectDown", protectDown);
        tag.putInt("protectUp", protectUp);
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
        protectRadius = Math.max(0, tag.getInt("protect"));
        protectDown = tag.contains("protectDown") ? Math.max(0, tag.getInt("protectDown")) : 8;
        protectUp = tag.contains("protectUp") ? Math.max(0, tag.getInt("protectUp")) : 48;
    }
}
