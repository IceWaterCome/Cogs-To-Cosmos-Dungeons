package com.cogstocosmos.dungeons.client;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.entity.MeltdownCore;
import net.minecraft.client.model.BlazeModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

/** The Meltdown Core: the blaze model with its own skin, always lit, shaking while in meltdown. */
@EventBusSubscriber(modid = CtcDungeons.MOD_ID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class MeltdownCoreRenderer extends MobRenderer<MeltdownCore, BlazeModel<MeltdownCore>> {
    private static final ResourceLocation SKIN = CtcDungeons.id("textures/entity/meltdown_core.png");

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(MeltdownCore.TYPE.get(), MeltdownCoreRenderer::new);
    }

    private MeltdownCoreRenderer(EntityRendererProvider.Context context) {
        super(context, new BlazeModel<>(context.bakeLayer(ModelLayers.BLAZE)), .5F);
    }

    @Override
    public ResourceLocation getTextureLocation(MeltdownCore entity) {
        return SKIN;
    }

    @Override
    protected int getBlockLightLevel(MeltdownCore entity, BlockPos pos) {
        return entity.phase() == MeltdownCore.Phase.VENT ? super.getBlockLightLevel(entity, pos) : 15;
    }

    @Override
    protected boolean isShaking(MeltdownCore entity) {
        return entity.phase() == MeltdownCore.Phase.MELTDOWN || entity.phase() == MeltdownCore.Phase.HEAT_WAVE;
    }
}
