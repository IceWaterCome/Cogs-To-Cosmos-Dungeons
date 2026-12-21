package com.cogstocosmos.dungeons.data;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.component.DataComponentPatch;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * What the entry screen of a dungeon tells players before they go in: a short description, objectives on top of the
 * ones the game works out itself (rooms or zones, the boss, the time limit), and the rewards.
 *
 * @param description text under the title
 * @param objectives  extra objective lines
 * @param rewards     items every player in the run gets when the boss dies, on top of what the loot tables drop
 */
public record BriefingDef(Optional<Component> description, List<Component> objectives, List<Reward> rewards) {
    public static final Codec<BriefingDef> CODEC = RecordCodecBuilder.create(i -> i.group(
            ComponentSerialization.CODEC.optionalFieldOf("description").forGetter(BriefingDef::description),
            ComponentSerialization.CODEC.listOf().optionalFieldOf("objectives", List.of())
                    .forGetter(BriefingDef::objectives),
            Reward.CODEC.listOf().optionalFieldOf("rewards", List.of()).forGetter(BriefingDef::rewards)
    ).apply(i, BriefingDef::new));

    /**
     * An item given as a reward; unknown ids (missing mods) are skipped.
     *
     * @param components data components of the item, as in {@code /give} (for example the mob of a spawner); empty
     *                   for none
     */
    public record Reward(ResourceLocation id, int count, DataComponentPatch components) {
        public static final Codec<Reward> CODEC = RecordCodecBuilder.create(i -> i.group(
                ResourceLocation.CODEC.fieldOf("id").forGetter(Reward::id),
                Codec.intRange(1, 99).optionalFieldOf("count", 1).forGetter(Reward::count),
                DataComponentPatch.CODEC.optionalFieldOf("components", DataComponentPatch.EMPTY)
                        .forGetter(Reward::components)
        ).apply(i, Reward::new));

        /** The reward as an item stack, or an empty stack when its item does not exist. */
        public ItemStack stack() {
            Item item = BuiltInRegistries.ITEM.getOptional(id).orElse(null);
            if (item == null) {
                return ItemStack.EMPTY;
            }
            ItemStack stack = new ItemStack(item, count);
            stack.applyComponents(components);
            return stack;
        }
    }
}
