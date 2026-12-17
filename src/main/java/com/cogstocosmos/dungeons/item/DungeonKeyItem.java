package com.cogstocosmos.dungeons.item;

import com.cogstocosmos.dungeons.CtcDungeons;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

/** Starts a dungeon run of its tier when used on a dungeon altar; the altar consumes it. */
public class DungeonKeyItem extends Item {
    private final int tier;

    public DungeonKeyItem(int tier, Properties properties) {
        super(properties);
        this.tier = tier;
    }

    public int tier() {
        return tier;
    }

    /** The key item of a tier, or an empty stack when there is none. */
    public static ItemStack forTier(int tier) {
        return switch (tier) {
            case 1 -> new ItemStack(CtcDungeons.DUNGEON_KEY_1.get());
            case 2 -> new ItemStack(CtcDungeons.DUNGEON_KEY_2.get());
            case 3 -> new ItemStack(CtcDungeons.DUNGEON_KEY_3.get());
            default -> ItemStack.EMPTY;
        };
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("item.ctcdungeons.dungeon_key.tooltip").withStyle(ChatFormatting.GRAY));
    }
}
