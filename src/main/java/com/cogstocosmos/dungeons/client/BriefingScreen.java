package com.cogstocosmos.dungeons.client;

import com.cogstocosmos.dungeons.net.AnswerInvitePayload;
import com.cogstocosmos.dungeons.net.Briefing;
import com.cogstocosmos.dungeons.net.ShowBriefingPayload;
import com.cogstocosmos.dungeons.net.StartRunPayload;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * The entry screen of a dungeon: what the run asks and gives, who comes along. The player who used the gate starts
 * it here; the players asked to come along answer here, before their time runs out.
 */
public class BriefingScreen extends Screen {
    private static final int WIDTH = 300;
    private static final int PAD = 10;
    private static final int LINE = 10;
    private static final int SLOT = 18;
    private static final int PANEL = 0xE0101418;
    private static final int BORDER = 0xFF6B5A3A;
    private static final int GOLD = 0xFFD8A851;
    private static final int TEXT = 0xFFE0E0E0;
    private static final int DIM = 0xFF9A9A9A;

    private final ShowBriefingPayload payload;
    private final Briefing briefing;
    private final long openedAt;
    private final List<Row> rows = new ArrayList<>();
    private int left;
    private int top;
    private int panelHeight;
    private boolean answered;

    /** One line of the screen: text, a section heading, or the row of reward items. */
    private record Row(FormattedCharSequence text, int color, boolean items) {
    }

    public BriefingScreen(ShowBriefingPayload payload) {
        super(payload.briefing().name());
        this.payload = payload;
        this.briefing = payload.briefing();
        this.openedAt = System.currentTimeMillis();
    }

    public static void open(ShowBriefingPayload payload) {
        Minecraft.getInstance().setScreen(new BriefingScreen(payload));
    }

    private boolean invited() {
        return payload.invite() != 0;
    }

    private int secondsLeft() {
        return Math.max(0, payload.seconds() - (int) ((System.currentTimeMillis() - openedAt) / 1000));
    }

    @Override
    protected void init() {
        rows.clear();
        int inner = WIDTH - 2 * PAD;
        if (invited()) {
            add(Component.translatable("screen.ctcdungeons.invited", payload.from()), GOLD, inner);
        }
        if (!briefing.description().getString().isEmpty()) {
            add(briefing.description(), TEXT, inner);
        }
        heading(Component.translatable("screen.ctcdungeons.objectives"));
        for (Component line : briefing.objectives()) {
            add(Component.literal("- ").append(line), TEXT, inner);
        }
        if (!briefing.rewards().isEmpty()) {
            heading(Component.translatable("screen.ctcdungeons.rewards"));
            rows.add(new Row(null, 0, true));
        }
        if (!briefing.cost().isEmpty()) {
            heading(Component.translatable("screen.ctcdungeons.cost"));
            add(Component.literal(briefing.cost().getCount() + " x ").append(briefing.cost().getHoverName()), TEXT,
                    inner);
        }
        heading(Component.translatable("screen.ctcdungeons.party", briefing.party().size() + 1, briefing.maxParty()));
        if (briefing.party().isEmpty()) {
            add(Component.translatable("screen.ctcdungeons.party_alone"), DIM, inner);
        } else {
            add(Component.translatable(invited() ? "screen.ctcdungeons.party_asked" : "screen.ctcdungeons.party_ask",
                    String.join(", ", briefing.party())), TEXT, inner);
        }

        int body = 0;
        for (Row row : rows) {
            body += row.items ? SLOT + 2 : LINE;
        }
        panelHeight = PAD + 14 + body + 8 + 20 + PAD;
        left = (width - WIDTH) / 2;
        top = Math.max(4, (height - panelHeight) / 2);
        int buttonY = top + panelHeight - PAD - 20;
        int half = (WIDTH - 2 * PAD - 6) / 2;
        if (invited()) {
            addRenderableWidget(Button.builder(Component.translatable("screen.ctcdungeons.accept"), b -> answer(true))
                    .bounds(left + PAD, buttonY, half, 20).build());
            addRenderableWidget(Button.builder(Component.translatable("screen.ctcdungeons.decline"), b -> answer(false))
                    .bounds(left + PAD + half + 6, buttonY, half, 20).build());
        } else {
            Component start = Component.translatable(briefing.party().isEmpty() ? "screen.ctcdungeons.enter"
                    : "screen.ctcdungeons.invite_and_enter");
            addRenderableWidget(Button.builder(start, b -> {
                PacketDistributor.sendToServer(new StartRunPayload(payload.gate()));
                onClose();
            }).bounds(left + PAD, buttonY, half, 20).build());
            addRenderableWidget(Button.builder(Component.translatable("screen.ctcdungeons.cancel"), b -> onClose())
                    .bounds(left + PAD + half + 6, buttonY, half, 20).build());
        }
    }

    private void heading(Component text) {
        rows.add(new Row(null, 0, false));
        rows.add(new Row(text.copy().withStyle(ChatFormatting.BOLD).getVisualOrderText(), GOLD, false));
    }

    private void add(Component text, int color, int width) {
        for (FormattedCharSequence line : font.split(text, width)) {
            rows.add(new Row(line, color, false));
        }
    }

    private void answer(boolean accept) {
        if (!answered) {
            answered = true;
            PacketDistributor.sendToServer(new AnswerInvitePayload(payload.invite(), accept));
        }
        super.onClose();
    }

    @Override
    public void onClose() {
        if (invited()) {
            answer(false);
        } else {
            super.onClose();
        }
    }

    @Override
    public void tick() {
        if (invited() && secondsLeft() <= 0) {
            answered = true;
            super.onClose();
        }
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public void renderBackground(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.renderBackground(graphics, mouseX, mouseY, partialTick);
        graphics.fill(left - 1, top - 1, left + WIDTH + 1, top + panelHeight + 1, BORDER);
        graphics.fill(left, top, left + WIDTH, top + panelHeight, PANEL);
    }

    @Override
    public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
        super.render(graphics, mouseX, mouseY, partialTick);
        graphics.drawString(font, title, left + PAD, top + PAD, GOLD);
        if (invited()) {
            Component timer = Component.translatable("screen.ctcdungeons.seconds_left", secondsLeft());
            graphics.drawString(font, timer, left + WIDTH - PAD - font.width(timer), top + PAD, DIM);
        }
        int y = top + PAD + 14;
        ItemStack hovered = ItemStack.EMPTY;
        for (Row row : rows) {
            if (row.items) {
                int x = left + PAD;
                for (ItemStack stack : briefing.rewards()) {
                    graphics.fill(x, y, x + SLOT, y + SLOT, 0x40FFFFFF);
                    graphics.renderItem(stack, x + 1, y + 1);
                    graphics.renderItemDecorations(font, stack, x + 1, y + 1);
                    if (mouseX >= x && mouseX < x + SLOT && mouseY >= y && mouseY < y + SLOT) {
                        hovered = stack;
                    }
                    x += SLOT + 2;
                }
                y += SLOT + 2;
            } else {
                if (row.text != null) {
                    graphics.drawString(font, row.text, left + PAD, y, row.color);
                }
                y += LINE;
            }
        }
        if (!hovered.isEmpty()) {
            graphics.renderTooltip(font, hovered, mouseX, mouseY);
        }
    }
}
