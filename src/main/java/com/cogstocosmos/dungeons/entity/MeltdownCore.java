package com.cogstocosmos.dungeons.entity;

import com.cogstocosmos.dungeons.CtcDungeons;
import java.util.List;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Blaze;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Boss of the Selene Nuclear Plant: the reactor's heat, grown into a giant blaze. It hovers over the fight and
 * <ul>
 *     <li>fires volleys of fireballs at its target,</li>
 *     <li>charges a heat wave (a shrinking ring of flame shows where it lands) that burns and throws back everyone
 *     close to it,</li>
 *     <li>at two thirds and one third of its health goes into meltdown: shielded, it spins a spiral of fireballs, then
 *     sinks to the floor to vent and takes extra damage until it rises again.</li>
 * </ul>
 * Its size comes from the tier ({@code "scale"} of the boss); its health and damage from the run, like every boss.
 */
public final class MeltdownCore extends Blaze {
    private static final DeferredRegister<EntityType<?>> TYPES =
            DeferredRegister.create(Registries.ENTITY_TYPE, CtcDungeons.MOD_ID);
    public static final DeferredHolder<EntityType<?>, EntityType<MeltdownCore>> TYPE =
            TYPES.register("meltdown_core", () -> EntityType.Builder.of(MeltdownCore::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.8F).fireImmune().clientTrackingRange(10).updateInterval(1)
                    .build(CtcDungeons.id("meltdown_core").toString()));

    public static void register(IEventBus bus) {
        TYPES.register(bus);
        bus.addListener(MeltdownCore::attributes);
    }

    private static void attributes(EntityAttributeCreationEvent event) {
        event.put(TYPE.get(), createAttributes().build());
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 420).add(Attributes.ATTACK_DAMAGE, 8)
                .add(Attributes.MOVEMENT_SPEED, .25).add(Attributes.FLYING_SPEED, .6).add(Attributes.ARMOR, 8)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1).add(Attributes.FOLLOW_RANGE, 48);
    }

    /** What the core is doing; synced so the renderer can show the shield and the vent. */
    public enum Phase {
        FIGHT, HEAT_WAVE, MELTDOWN, VENT
    }

    private static final EntityDataAccessor<Integer> PHASE =
            SynchedEntityData.defineId(MeltdownCore.class, EntityDataSerializers.INT);

    /** Ticks a heat wave is telegraphed before it lands. */
    private static final int WAVE_WINDUP = 30;
    private static final double WAVE_RADIUS = 7;
    private static final int MELTDOWN_TICKS = 140;
    private static final int VENT_TICKS = 110;
    /** Damage taken while venting, as a multiple. */
    private static final float VENT_WEAKNESS = 1.75F;

    private int phaseTicks;
    private int volleyDelay = 60;
    private int waveDelay = 180;
    /** Meltdowns done: the next comes below 2/3, then below 1/3 of max health. */
    private int meltdowns;

    public MeltdownCore(EntityType<? extends MeltdownCore> type, Level level) {
        super(type, level);
        xpReward = 60;
        // It holds itself up; hover, meltdown and vent move it up and down
        setNoGravity(true);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(PHASE, 0);
    }

    @Override
    protected void registerGoals() {
        // Movement and attacks are driven by customServerAiStep; only targeting uses goals
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, false));
    }

    public Phase phase() {
        return Phase.values()[Mth.clamp(entityData.get(PHASE), 0, Phase.values().length - 1)];
    }

    private void enter(Phase phase) {
        entityData.set(PHASE, phase.ordinal());
        phaseTicks = 0;
    }

    @Override
    public boolean isOnFire() {
        return phase() != Phase.VENT;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (phase() == Phase.MELTDOWN && !source.is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            if (!level().isClientSide && source.getEntity() instanceof ServerPlayer player) {
                level().playSound(null, blockPosition(), SoundEvents.SHIELD_BLOCK, SoundSource.HOSTILE, 1F, .6F);
                player.displayClientMessage(net.minecraft.network.chat.Component.translatable(
                        "message.ctcdungeons.meltdown_shielded").withStyle(net.minecraft.ChatFormatting.GOLD), true);
            }
            return false;
        }
        return super.hurt(source, phase() == Phase.VENT ? amount * VENT_WEAKNESS : amount);
    }

    @Override
    protected void customServerAiStep() {
        // Blaze's own step only handles its idle bobbing; everything is done here instead
        ServerLevel level = (ServerLevel) level();
        LivingEntity target = getTarget();
        if (target != null && (!target.isAlive() || target instanceof Player p && (p.isCreative() || p.isSpectator()))) {
            setTarget(null);
            target = null;
        }
        phaseTicks++;
        switch (phase()) {
            case FIGHT -> fight(level, target);
            case HEAT_WAVE -> heatWave(level);
            case MELTDOWN -> meltdown(level, target);
            case VENT -> vent(level);
        }
        if (phase() == Phase.FIGHT || phase() == Phase.HEAT_WAVE) {
            float threshold = getMaxHealth() * (meltdowns == 0 ? 2F / 3F : 1F / 3F);
            if (meltdowns < 2 && getHealth() <= threshold) {
                meltdowns++;
                enter(Phase.MELTDOWN);
                level.playSound(null, blockPosition(), SoundEvents.BEACON_POWER_SELECT, SoundSource.HOSTILE, 3F, .5F);
                for (ServerPlayer player : nearbyPlayers(level, 40)) {
                    player.displayClientMessage(net.minecraft.network.chat.Component.translatable(
                            "message.ctcdungeons.meltdown").withStyle(net.minecraft.ChatFormatting.RED), true);
                }
            }
        }
    }

    private void fight(ServerLevel level, LivingEntity target) {
        if (target == null) {
            hover(null, 0);
            return;
        }
        getLookControl().setLookAt(target, 30F, 30F);
        hover(target, 4);
        if (--volleyDelay <= 0 && hasLineOfSight(target)) {
            volley(level, target, 3 + meltdowns);
            volleyDelay = 45 - meltdowns * 8;
        }
        if (--waveDelay <= 0 && distanceToSqr(target) < 14 * 14) {
            enter(Phase.HEAT_WAVE);
            waveDelay = 200 - meltdowns * 30;
            level.playSound(null, blockPosition(), SoundEvents.BLAZE_AMBIENT, SoundSource.HOSTILE, 3F, .5F);
        }
    }

    private void heatWave(ServerLevel level) {
        // Sinks to head height, a ring of flame closes in on it, then the wave goes out
        setDeltaMovement(getDeltaMovement().multiply(.6, .6, .6).add(0, -.02, 0));
        Vec3 ground = groundBelow();
        double radius = WAVE_RADIUS * (1 - (double) phaseTicks / WAVE_WINDUP);
        for (int i = 0; i < 24; i++) {
            double angle = Math.PI * 2 * i / 24 + phaseTicks * .1;
            level.sendParticles(ParticleTypes.FLAME, ground.x + Math.cos(angle) * WAVE_RADIUS,
                    ground.y + .2, ground.z + Math.sin(angle) * WAVE_RADIUS, 1, 0, .05, 0, 0);
            if (i % 3 == 0) {
                level.sendParticles(ParticleTypes.LAVA, ground.x + Math.cos(angle) * radius,
                        ground.y + .3, ground.z + Math.sin(angle) * radius, 1, 0, 0, 0, 0);
            }
        }
        if (phaseTicks < WAVE_WINDUP) {
            return;
        }
        level.playSound(null, blockPosition(), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 2F, .7F);
        level.sendParticles(ParticleTypes.EXPLOSION, ground.x, ground.y + 1, ground.z, 6, 2.5, .5, 2.5, 0);
        float damage = (float) getAttributeValue(Attributes.ATTACK_DAMAGE);
        for (ServerPlayer player : nearbyPlayers(level, WAVE_RADIUS + 2)) {
            Vec3 away = player.position().subtract(ground);
            if (away.horizontalDistance() > WAVE_RADIUS || Math.abs(away.y) > 6) {
                continue;
            }
            if (player.hurt(damageSources().mobAttack(this), damage)) {
                player.igniteForSeconds(4);
                Vec3 push = new Vec3(away.x, 0, away.z).normalize().scale(1.4);
                player.push(push.x, .55, push.z);
                player.hurtMarked = true;
            }
        }
        enter(Phase.FIGHT);
    }

    private void meltdown(ServerLevel level, LivingEntity target) {
        // Rises and spins a spiral of fireballs in every direction
        Vec3 motion = getDeltaMovement().multiply(.5, .5, .5);
        if (getY() < groundBelow().y + 7) {
            motion = motion.add(0, .08, 0);
        }
        setDeltaMovement(motion);
        if (phaseTicks % 5 == 0) {
            double base = phaseTicks * .21;
            for (int i = 0; i < 4; i++) {
                double angle = base + Math.PI / 2 * i;
                Vec3 dir = new Vec3(Math.cos(angle), -.25, Math.sin(angle));
                shoot(level, dir, 0);
            }
            level.playSound(null, blockPosition(), SoundEvents.BLAZE_SHOOT, SoundSource.HOSTILE, 1.5F, .8F);
        }
        level.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY() + getBbHeight() / 2, getZ(), 6,
                getBbWidth(), getBbHeight() / 2, getBbWidth(), .02);
        if (phaseTicks >= MELTDOWN_TICKS) {
            enter(Phase.VENT);
            level.playSound(null, blockPosition(), SoundEvents.FIRE_EXTINGUISH, SoundSource.HOSTILE, 3F, .5F);
            for (ServerPlayer player : nearbyPlayers(level, 40)) {
                player.displayClientMessage(net.minecraft.network.chat.Component.translatable(
                        "message.ctcdungeons.meltdown_vent").withStyle(net.minecraft.ChatFormatting.GREEN), true);
            }
        }
    }

    private void vent(ServerLevel level) {
        // Drops to the floor, out of fire, and lets off steam
        setDeltaMovement(getDeltaMovement().multiply(.5, 1, .5).add(0, -.05, 0));
        if (phaseTicks % 2 == 0) {
            level.sendParticles(ParticleTypes.CLOUD, getX(), getY() + getBbHeight(), getZ(), 3, getBbWidth() / 2, .2,
                    getBbWidth() / 2, .05);
        }
        if (phaseTicks >= VENT_TICKS) {
            enter(Phase.FIGHT);
            volleyDelay = 20;
        }
    }

    /** Hovers a few blocks over the target, keeping 5 to 10 blocks away from it. */
    private void hover(LivingEntity target, double height) {
        Vec3 motion = getDeltaMovement().multiply(.85, .85, .85);
        if (target == null) {
            setDeltaMovement(motion.add(0, (groundBelow().y + 4 - getY()) * .01, 0));
            return;
        }
        Vec3 to = target.position().subtract(position());
        double flat = to.horizontalDistance();
        double speed = getAttributeValue(Attributes.FLYING_SPEED) * .08;
        if (flat > 10) {
            motion = motion.add(to.x / flat * speed, 0, to.z / flat * speed);
        } else if (flat < 5 && flat > .01) {
            motion = motion.add(-to.x / flat * speed, 0, -to.z / flat * speed);
        } else {
            // Circle the target
            motion = motion.add(-to.z / flat * speed * .6, 0, to.x / flat * speed * .6);
        }
        double wanted = target.getY() + height;
        motion = motion.add(0, Mth.clamp((wanted - getY()) * .02, -.06, .06), 0);
        setDeltaMovement(motion);
    }

    private void volley(ServerLevel level, LivingEntity target, int count) {
        Vec3 dir = target.getEyePosition().subtract(getEyePosition());
        for (int i = 0; i < count; i++) {
            shoot(level, dir, .12 * (i - (count - 1) / 2.0));
        }
        level.playSound(null, blockPosition(), SoundEvents.BLAZE_SHOOT, SoundSource.HOSTILE, 2F, .7F);
    }

    private void shoot(ServerLevel level, Vec3 dir, double spread) {
        Vec3 aim = dir.normalize();
        if (spread != 0) {
            aim = aim.yRot((float) spread);
        }
        Vec3 from = new Vec3(getX(), getY() + getBbHeight() * .5, getZ()).add(aim.scale(getBbWidth() * .8));
        SmallFireball ball = new SmallFireball(level, this, aim.scale(1.3));
        ball.setPos(from.x, from.y, from.z);
        level.addFreshEntity(ball);
    }

    private Vec3 groundBelow() {
        var pos = blockPosition().mutable();
        int floor = Math.max(level().getMinBuildHeight(), pos.getY() - 24);
        while (pos.getY() > floor && level().getBlockState(pos.below()).isAir()) {
            pos.move(0, -1, 0);
        }
        return new Vec3(getX(), pos.getY(), getZ());
    }

    private List<ServerPlayer> nearbyPlayers(ServerLevel level, double radius) {
        AABB box = getBoundingBox().inflate(radius);
        return level.getEntitiesOfClass(ServerPlayer.class, box,
                p -> p.isAlive() && !p.isCreative() && !p.isSpectator());
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("Meltdowns", meltdowns);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        meltdowns = tag.getInt("Meltdowns");
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }
}
