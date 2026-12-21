package com.cogstocosmos.dungeons.client;

import com.cogstocosmos.dungeons.CtcDungeons;
import com.cogstocosmos.dungeons.entity.CertusColossus;
import net.minecraft.client.model.HierarchicalModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

/**
 * The Certus Colossus: a hunched giant of quartz with crystal spikes on its back and shoulders and a fluix core in its
 * chest. The skin is baked by tools/make_colossus_texture.py from the labelled boxes below.
 */
@EventBusSubscriber(modid = CtcDungeons.MOD_ID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class CertusColossusRenderer extends MobRenderer<CertusColossus, CertusColossusRenderer.Rig> {
    private static final ResourceLocation SKIN = CtcDungeons.id("textures/entity/certus_colossus.png");

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(CertusColossus.TYPE.get(), CertusColossusRenderer::new);
    }

    private CertusColossusRenderer(EntityRendererProvider.Context context) {
        super(context, new Rig(), 1.3F);
    }

    @Override
    public ResourceLocation getTextureLocation(CertusColossus entity) {
        return SKIN;
    }

    static final class Rig extends HierarchicalModel<CertusColossus> {
        private final ModelPart root, chest, head, right, left, legR, legL;

        Rig() {
            MeshDefinition mesh = new MeshDefinition();
            PartDefinition base = mesh.getRoot();
            PartDefinition body = base.addOrReplaceChild("chest", CubeListBuilder.create()
                    .texOffs(0, 0).addBox(-13, -30, -8, 26, 18, 16) // torso
                    .texOffs(84, 0).addBox(-9, -12, -6, 18, 12, 12) // waist
                    .texOffs(144, 0).addBox(-4, -26, -10, 8, 8, 3) // core
                    .texOffs(168, 0).addBox(-2, -42, 4, 5, 14, 5) // spike
                    .texOffs(168, 0).addBox(-10, -38, 2, 5, 12, 5) // spike
                    .texOffs(168, 0).addBox(6, -36, 1, 5, 10, 5) // spike
                    .texOffs(188, 0).addBox(-8, -34, 6, 4, 6, 4) // shard
                    .texOffs(188, 0).addBox(3, -33, 7, 4, 5, 4), // shard
                    PartPose.offset(0, 2, 0));
            body.addOrReplaceChild("head", CubeListBuilder.create()
                    .texOffs(0, 36).addBox(-6, -10, -7, 12, 10, 11) // face
                    .texOffs(48, 36).addBox(-7, -12, -6, 14, 4, 10) // brow
                    .texOffs(96, 36).addBox(-2, -16, -3, 4, 6, 4) // horn
                    .texOffs(112, 36).addBox(-4, -7, -8, 8, 3, 1), // eye
                    PartPose.offset(0, -30, -3));
            for (int s : new int[]{-1, 1}) {
                body.addOrReplaceChild("arm" + s, CubeListBuilder.create()
                        .texOffs(0, 64).addBox(-6, -5, -6, 12, 16, 12) // upper
                        .texOffs(48, 64).addBox(-7, 11, -7, 14, 16, 14) // forearm
                        .texOffs(104, 64).addBox(-8, 26, -8, 16, 8, 16) // fist
                        .texOffs(168, 24).addBox(-3 + s * 2, -13, -3, 6, 9, 6) // pauldron
                        .texOffs(196, 24).addBox(-2 + s * 4, -17, -1, 3, 6, 3), // pauldron
                        PartPose.offset(19 * s, -26, 0));
                base.addOrReplaceChild("leg" + s, CubeListBuilder.create()
                        .texOffs(0, 96).addBox(-6, 0, -6, 12, 14, 12) // leg
                        .texOffs(48, 96).addBox(-7, 12, -8, 14, 8, 15), // foot
                        PartPose.offset(7 * s, 4, 0));
            }
            root = LayerDefinition.create(mesh, 256, 128).bakeRoot();
            chest = root.getChild("chest");
            head = chest.getChild("head");
            right = chest.getChild("arm-1");
            left = chest.getChild("arm1");
            legR = root.getChild("leg-1");
            legL = root.getChild("leg1");
        }

        @Override
        public ModelPart root() {
            return root;
        }

        @Override
        public void setupAnim(CertusColossus e, float swing, float amount, float age, float yaw, float pitch) {
            root.getAllParts().forEach(ModelPart::resetPose);
            CertusColossus.Move move = e.action();
            float t = Mth.clamp((e.elapsed() + age - e.tickCount) / Math.max(1, move.duration), 0, 1);
            float step = Mth.cos(swing * .5F) * amount * .8F;
            chest.xRot = .22F + .03F * Mth.sin(age * .08F);
            right.xRot = -.15F - step * .4F;
            left.xRot = -.15F + step * .4F;
            right.zRot = .1F;
            left.zRot = -.1F;
            switch (move) {
                case SMASH -> {
                    float frame = t * move.duration;
                    float lift = Mth.clamp(frame / 9, 0, 1);
                    float down = Mth.clamp((frame - CertusColossus.SMASH_HIT + 3) / 3, 0, 1);
                    float recover = Mth.clamp((frame - CertusColossus.SMASH_HIT - 2) / 10, 0, 1);
                    float raise = lift * (1 - down);
                    right.xRot = left.xRot = -.15F - 2.9F * raise - .9F * down * (1 - recover);
                    chest.xRot = .22F - .3F * raise + .6F * down * (1 - recover);
                    chest.y += 4 * down * (1 - recover);
                    step = 0;
                }
                case CHARGE, BEAM -> {
                    float open = move == CertusColossus.Move.BEAM ? 1 : t;
                    chest.xRot = .22F - .35F * open;
                    right.zRot = .1F + 1.1F * open;
                    left.zRot = -right.zRot;
                    right.xRot = left.xRot = -.4F * open;
                    head.xRot -= .3F * open;
                    step = 0;
                }
                case ERUPT -> {
                    float up = Mth.clamp(t * 2.2F, 0, 1);
                    float down = Mth.clamp((t - .55F) * 6, 0, 1);
                    right.xRot = left.xRot = -.15F - 2.6F * up * (1 - down) + .4F * down;
                    chest.xRot = .22F + .45F * down;
                    step = 0;
                }
                case RAISE -> {
                    float up = Mth.sin(t * Mth.PI);
                    right.xRot = left.xRot = -.15F - 2.8F * up;
                    right.zRot = .1F + .5F * up;
                    left.zRot = -right.zRot;
                    chest.xRot = .22F - .4F * up;
                    step = 0;
                }
                case STAGGER -> {
                    float slump = Mth.sin(Math.min(t * 4, 1) * Mth.HALF_PI);
                    chest.xRot = .22F + .7F * slump + .05F * Mth.sin(age * .5F);
                    chest.y += 6 * slump;
                    right.xRot = left.xRot = .4F * slump;
                    legR.xRot = -.5F * slump;
                    legL.xRot = -.2F * slump;
                    step = 0;
                }
                default -> {
                }
            }
            if (move != CertusColossus.Move.STAGGER) {
                legR.xRot = step;
                legL.xRot = -step;
            }
            head.yRot = Mth.clamp(yaw * Mth.DEG_TO_RAD, -.6F, .6F);
            head.xRot += pitch * Mth.DEG_TO_RAD * .5F - chest.xRot * .5F;
        }
    }
}
