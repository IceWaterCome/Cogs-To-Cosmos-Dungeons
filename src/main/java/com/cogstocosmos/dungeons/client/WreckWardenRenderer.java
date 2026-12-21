package com.cogstocosmos.dungeons.client;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.entity.WreckWarden;
import com.cogstocosmos.dungeons.entity.WreckWarden.Move;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.HierarchicalModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.*;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

/**
 * The Wreck Warden: a squat security mech, arm cannon on the right, a three-talon claw on the left, a reactor pack with
 * two stacks on its back. The model is 48 px tall and drawn at 1.2x. The skin is baked by tools/make_warden_texture.py
 * from the labelled boxes below.
 */
@EventBusSubscriber(modid = CtcDungeons.MOD_ID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class WreckWardenRenderer extends MobRenderer<WreckWarden, WreckWardenRenderer.Rig> {
    private static final ResourceLocation SKIN = CtcDungeons.id("textures/entity/wreck_warden.png");
    private static final float SCALE = 1.2F;

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(WreckWarden.TYPE.get(), WreckWardenRenderer::new);
    }

    private WreckWardenRenderer(EntityRendererProvider.Context context) {
        super(context, new Rig(), 1.2F);
    }

    @Override public ResourceLocation getTextureLocation(WreckWarden entity) { return SKIN; }

    @Override
    protected void scale(WreckWarden entity, PoseStack pose, float partialTick) {
        pose.scale(SCALE, SCALE, SCALE);
    }

    static final class Rig extends HierarchicalModel<WreckWarden> {
        private final ModelPart root, body, head, cannon, claw, legR, legL;

        Rig() {
            MeshDefinition mesh = new MeshDefinition();
            PartDefinition base = mesh.getRoot();
            PartDefinition hull = base.addOrReplaceChild("body", CubeListBuilder.create()
                    .texOffs(116, 32).addBox(-8,-4,-5,16,6,10) // pelvis
                    .texOffs(0, 0).addBox(-12,-20,-8,24,16,16) // hull
                    .texOffs(196, 32).addBox(-10,-18,-10,20,12,2) // plate
                    .texOffs(140, 0).addBox(-8,-19,8,16,14,6) // pack
                    .texOffs(24, 49).addBox(-7,-27,10,4,9,4) // stack
                    .texOffs(24, 49).addBox(3,-27,10,4,9,4), // stack
                    PartPose.offset(0,2,0));
            hull.addOrReplaceChild("head", CubeListBuilder.create()
                    .texOffs(0, 32).addBox(-5,-6,-6,10,6,11) // dome
                    .texOffs(68, 49).addBox(-4,-4,-7,8,2,1), // visor
                    PartPose.offset(0,-20,-3));
            hull.addOrReplaceChild("cannon", CubeListBuilder.create()
                    .texOffs(184, 0).addBox(-4,-4,-5,8,8,10) // shoulder
                    .texOffs(0, 49).addBox(-3,4,-3,6,8,6) // arm
                    .texOffs(80, 0).addBox(-3.5F,10,-3.5F,7,14,7) // barrel
                    .texOffs(48, 49).addBox(-2.5F,24,-2.5F,5,2,5), // muzzle
                    PartPose.offset(-16,-15,0));
            hull.addOrReplaceChild("claw", CubeListBuilder.create()
                    .texOffs(184, 0).addBox(-4,-4,-5,8,8,10) // shoulder
                    .texOffs(0, 49).addBox(-3,4,-3,6,8,6) // arm
                    .texOffs(168, 32).addBox(-3.5F,11,-3.5F,7,8,7) // fore
                    .texOffs(40, 49).addBox(-3,19,-3,2,6,2) // talon
                    .texOffs(40, 49).addBox(1,19,-3,2,6,2) // talon
                    .texOffs(40, 49).addBox(-1,19,2,2,6,2), // talon
                    PartPose.offset(16,-15,0));
            for (int s : new int[]{-1,1}) {
                base.addOrReplaceChild("leg"+s, CubeListBuilder.create()
                        .texOffs(108, 0).addBox(-4,0,-4,8,12,8) // thigh
                        .texOffs(42, 32).addBox(-3.5F,11,-3.5F,7,9,7) // shin
                        .texOffs(70, 32).addBox(-5,19,-7,10,3,13), // foot
                        PartPose.offset(7*s,2,0));
            }
            root = LayerDefinition.create(mesh,256,64).bakeRoot();
            body = root.getChild("body");
            head = body.getChild("head");
            cannon = body.getChild("cannon");
            claw = body.getChild("claw");
            legR = root.getChild("leg-1");
            legL = root.getChild("leg1");
        }

        @Override public ModelPart root() { return root; }

        @Override public void setupAnim(WreckWarden e, float swing, float amount, float age, float yaw, float pitch) {
            root.getAllParts().forEach(ModelPart::resetPose);
            Move move = e.action();
            float frame = e.elapsed()+age-e.tickCount;
            float t = Mth.clamp(frame/Math.max(1,move.duration),0,1);
            float step = Mth.cos(swing*.5F)*amount*.8F;
            body.xRot = .06F+.02F*Mth.sin(age*.08F);
            body.y += Math.abs(Mth.sin(swing*.5F))*amount*-1.2F;
            cannon.xRot = -.15F-step*.3F;
            claw.xRot = -.15F+step*.3F;
            cannon.zRot = .1F;
            claw.zRot = -.1F;
            switch (move) {
                case CLAW -> {
                    float wind = Mth.clamp(frame/WreckWarden.CLAW_HIT,0,1);
                    float strike = Mth.clamp((frame-WreckWarden.CLAW_HIT+3)/4,0,1)*(1-Mth.clamp((frame-14)/4,0,1));
                    body.yRot = .55F*wind*(1-strike)-.7F*strike;
                    claw.xRot = -1.2F*wind+.2F*strike;
                    claw.zRot = -.1F-1.0F*strike;
                    step = 0;
                }
                case AIM -> {
                    float raise = Mth.clamp(frame/8,0,1);
                    float recoil = frame >= WreckWarden.FIRE ? Mth.clamp(1-(frame-WreckWarden.FIRE)/4,0,1) : 0;
                    cannon.xRot = -Mth.HALF_PI*raise+.35F*recoil+(pitch*Mth.DEG_TO_RAD)*raise;
                    cannon.zRot = .1F-.05F*raise;
                    body.yRot = .25F*raise;
                    body.z += 1.5F*recoil;
                    step = 0;
                }
                case CROUCH -> {
                    float sink = Mth.clamp(frame/8,0,1);
                    body.y += 4*sink;
                    body.xRot += .35F*sink;
                    cannon.xRot = claw.xRot = .5F*sink;
                    legR.xRot = legL.xRot = -.35F*sink;
                    step = 0;
                }
                case LEAP -> {
                    body.xRot -= .2F;
                    cannon.xRot = claw.xRot = -.9F;
                    cannon.zRot = .6F;
                    claw.zRot = -.6F;
                    legR.xRot = .4F;
                    legL.xRot = -.2F;
                    step = 0;
                }
                case LAND -> {
                    float settle = 1-t;
                    body.y += 5*settle;
                    body.xRot += .45F*settle;
                    cannon.xRot = claw.xRot = .6F*settle;
                    step = 0;
                }
                case VENT -> {
                    body.xRot += .3F;
                    body.y += 2;
                    head.xRot = .25F;
                    cannon.xRot = claw.xRot = .25F;
                    cannon.zRot = .35F+.05F*Mth.sin(age*1.7F);
                    claw.zRot = -.35F-.05F*Mth.sin(age*1.7F);
                    step = 0;
                }
                default -> {}
            }
            if (move != Move.CROUCH && move != Move.LEAP) {
                legR.xRot = step;
                legL.xRot = -step;
            }
            if (move == Move.WALK) {
                head.yRot = Mth.clamp(yaw*Mth.DEG_TO_RAD,-.6F,.6F);
                head.xRot = pitch*Mth.DEG_TO_RAD*.5F;
            }
        }
    }
}
