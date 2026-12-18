package com.cogstocosmos.dungeons.net;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;

/**
 * Everything the entry screen shows about a dungeon. Built on the server (the client has no dungeon data) and sent
 * with the screen.
 *
 * @param name        dungeon name
 * @param description short text, may be empty
 * @param objectives  one line each
 * @param rewards     items to show
 * @param cost        what entering costs the player who starts it; empty for nothing
 * @param party       names of the players who would be asked to come along, or who were asked
 * @param maxParty    most players in one run
 */
public record Briefing(Component name, Component description, List<Component> objectives, List<ItemStack> rewards,
                       ItemStack cost, List<String> party, int maxParty) {

    public static final StreamCodec<RegistryFriendlyByteBuf, Briefing> STREAM_CODEC = StreamCodec.of(
            Briefing::write, Briefing::read);

    private static void write(RegistryFriendlyByteBuf buf, Briefing b) {
        ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, b.name);
        ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, b.description);
        buf.writeVarInt(b.objectives.size());
        for (Component line : b.objectives) {
            ComponentSerialization.TRUSTED_STREAM_CODEC.encode(buf, line);
        }
        buf.writeVarInt(b.rewards.size());
        for (ItemStack stack : b.rewards) {
            ItemStack.OPTIONAL_STREAM_CODEC.encode(buf, stack);
        }
        ItemStack.OPTIONAL_STREAM_CODEC.encode(buf, b.cost);
        buf.writeVarInt(b.party.size());
        for (String name : b.party) {
            ByteBufCodecs.STRING_UTF8.encode(buf, name);
        }
        buf.writeVarInt(b.maxParty);
    }

    private static Briefing read(RegistryFriendlyByteBuf buf) {
        Component name = ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf);
        Component description = ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf);
        List<Component> objectives = new ArrayList<>();
        for (int i = buf.readVarInt(); i > 0; i--) {
            objectives.add(ComponentSerialization.TRUSTED_STREAM_CODEC.decode(buf));
        }
        List<ItemStack> rewards = new ArrayList<>();
        for (int i = buf.readVarInt(); i > 0; i--) {
            rewards.add(ItemStack.OPTIONAL_STREAM_CODEC.decode(buf));
        }
        ItemStack cost = ItemStack.OPTIONAL_STREAM_CODEC.decode(buf);
        List<String> party = new ArrayList<>();
        for (int i = buf.readVarInt(); i > 0; i--) {
            party.add(ByteBufCodecs.STRING_UTF8.decode(buf));
        }
        return new Briefing(name, description, objectives, rewards, cost, party, buf.readVarInt());
    }
}
