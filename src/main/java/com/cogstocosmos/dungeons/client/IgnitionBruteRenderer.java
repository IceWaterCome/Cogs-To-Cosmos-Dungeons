package com.cogstocosmos.dungeons.client;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.entity.IgnitionBrute;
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

@EventBusSubscriber(modid = CtcDungeons.MOD_ID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class IgnitionBruteRenderer extends MobRenderer<IgnitionBrute, IgnitionBruteRenderer.Rig> {
    private static final ResourceLocation SKIN = CtcDungeons.id("textures/entity/ignition_brute.png");

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(IgnitionBrute.TYPE.get(), IgnitionBruteRenderer::new);
    }

    private IgnitionBruteRenderer(EntityRendererProvider.Context context) {
        super(context, new Rig(), .98F);
    }

    @Override public ResourceLocation getTextureLocation(IgnitionBrute entity) { return SKIN; }

    static final class Rig extends HierarchicalModel<IgnitionBrute> {
        private final ModelPart root, chest, head, right, left, legR, legL;

        Rig() {
            MeshDefinition mesh = new MeshDefinition();
            PartDefinition base = mesh.getRoot();
            PartDefinition body = base.addOrReplaceChild("chest", CubeListBuilder.create()
                    .texOffs(0, 0).addBox(-11,-24,-6,22,14,12) // vest
                    .texOffs(72, 0).addBox(-8,-10,-5,16,10,10) // cloth
                    .texOffs(128, 0).addBox(-9,-5,-6,18,4,12) // belt
                    .texOffs(192, 0).addBox(-3,-6,-7,6,5,2) // buckle
                    .texOffs(0, 32).addBox(-9,-23,-7,3,15,2) // strap
                    .texOffs(0, 32).addBox(6,-23,-7,3,15,2) // strap
                    .texOffs(16, 32).addBox(-8,-22,6,16,17,5) // iron
                    .texOffs(64, 32).addBox(3,-28,7,4,9,4), // pipe
                    PartPose.offset(0,8,0));
            body.addOrReplaceChild("head", CubeListBuilder.create()
                    .texOffs(88, 32).addBox(-6,-12,-8,12,12,11) // face
                    .texOffs(144, 32).addBox(-5,-3,-9,10,4,6) // jaw
                    .texOffs(184, 32).addBox(-7,-13,-9,14,5,13) // cap
                    .texOffs(192, 12).addBox(-3,-12,-10,6,4,2), // lamp
                    PartPose.offset(0,-24,-4));
            for (int s : new int[]{-1,1}) {
                CubeListBuilder arm = CubeListBuilder.create()
                        .texOffs(0, 64).addBox(-4,-4,-5,8,14,10) // skin
                        .texOffs(40, 64).addBox(-5,9,-6,10,10,11) // muscle
                        .texOffs(88, 64).addBox(-5.5F,15,-6.5F,11,4,12) // iron
                        .texOffs(136, 64).addBox(-5,19,-7,10,6,10) // fist
                        .texOffs(184, 64).addBox(-1-s*5,19,-6,2,4,5); // skin
                if (s == 1) arm.texOffs(0, 96).addBox(-5,-6,-7,12,9,14); // guard
                else arm.texOffs(56, 96).addBox(-4.5F,2,-5.5F,9,3,11); // strap
                body.addOrReplaceChild("arm"+s, arm, PartPose.offset(14*s,-20,0));
                base.addOrReplaceChild("leg"+s, CubeListBuilder.create()
                        .texOffs(104, 96).addBox(-4,0,-4,8,11,8) // cloth
                        .texOffs(144, 96).addBox(-4.5F,9,-6,9,7,11) // boot
                        .texOffs(192, 96).addBox(-3,6,-5,6,5,2), // iron
                        PartPose.offset(5*s,8,0));
            }
            root = LayerDefinition.create(mesh,256,128).bakeRoot();
            chest = root.getChild("chest");
            head = chest.getChild("head");
            right = chest.getChild("arm-1");
            left = chest.getChild("arm1");
            legR = root.getChild("leg-1");
            legL = root.getChild("leg1");
        }

        @Override public ModelPart root() { return root; }

        @Override public void setupAnim(IgnitionBrute e, float swing, float amount, float age, float yaw, float pitch) {
            root.getAllParts().forEach(ModelPart::resetPose);
            float t = Mth.clamp((e.elapsed()+age-e.tickCount)/Math.max(1,e.action().duration),0,1);
            float step = Mth.cos(swing*.57F)*amount;
            chest.xRot = .13F+.025F*Mth.sin(age*.095F);
            right.xRot = -.33F-step*.45F;
            left.xRot = -.33F+step*.45F;
            right.zRot = .14F;
            left.zRot = -.14F;
            switch (e.action()) {
                case SLAM -> {
                    float frame = t*IgnitionBrute.Move.SLAM.duration;
                    float swingDown = Mth.clamp((frame-IgnitionBrute.SLAM_HIT+5)/5,0,1);
                    float weight = 1-Mth.clamp((frame-IgnitionBrute.SLAM_HIT-4)/12,0,1);
                    float lift = Mth.clamp(frame/14,0,1)*(1-swingDown);
                    float strike = swingDown*weight;
                    chest.xRot = .13F-.34F*lift+.85F*strike;
                    chest.y += 3*strike;
                    right.xRot = left.xRot = -.33F-2.45F*lift-.65F*strike;
                    right.zRot = .14F+.23F*lift;
                    left.zRot = -right.zRot;
                    step = 0;
                }
                case SWEEP -> {
                    float frame = t*IgnitionBrute.Move.SWEEP.duration;
                    float spread = Mth.clamp(Math.min(frame, 28-frame)/8,0,1);
                    float spin = Mth.clamp((frame-IgnitionBrute.SWEEP_HIT+5)/10,0,1);
                    root.yRot = Mth.TWO_PI*spin*spin*(3-2*spin);
                    chest.yRot = -.75F*spread*(1-2*spin);
                    chest.xRot = .08F;
                    right.zRot = .14F+1.62F*spread;
                    left.zRot = -right.zRot;
                    right.xRot = left.xRot = -.25F;
                    step = 0;
                }
                case PUNCH_LEFT, PUNCH_RIGHT -> {
                    boolean useLeft = e.action()==IgnitionBrute.Move.PUNCH_LEFT;
                    float strike = Mth.clamp(1-Math.abs(t-.54F)*3,0,1);
                    chest.yRot = (useLeft ? 1 : -1)*(-.35F*Mth.sin(t*Mth.PI)+strike*.94F);
                    ModelPart fist = useLeft ? left : right;
                    right.xRot = left.xRot = -.33F;
                    fist.xRot += .88F*Mth.sin(t*Mth.PI)-2.55F*strike;
                    fist.zRot *= 1-strike;
                    step = 0;
                }
                case BRACE, RUSH -> {
                    float lean = e.action()==IgnitionBrute.Move.RUSH ? 1 : t;
                    chest.xRot += .53F*lean;
                    chest.y += 3*lean;
                    chest.yRot = -.34F*lean;
                    left.xRot = -1.28F;
                    right.xRot = .38F;
                    step = e.action()==IgnitionBrute.Move.RUSH ? Mth.sin(age*.9F) : .42F;
                }
                case RECOVER -> chest.xRot += .46F*(1-t);
                default -> {}
            }
            legR.xRot = step;
            legL.xRot = -step;
            head.yRot = Mth.clamp(yaw*Mth.DEG_TO_RAD,-.7F,.7F)-chest.yRot;
            head.xRot = pitch*Mth.DEG_TO_RAD-chest.xRot;
        }
    }
}
