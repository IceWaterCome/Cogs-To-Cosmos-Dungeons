package com.cogstocosmos.dungeons.entity;

import com.cogstocosmos.dungeons.CtcDungeons;
import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/** The former ignition chief. Special attacks commit to a direction before they can hit. */
public final class IgnitionBrute extends Monster {
    private static final DeferredRegister<EntityType<?>> TYPES =
            DeferredRegister.create(Registries.ENTITY_TYPE, CtcDungeons.MOD_ID);
    public static final DeferredHolder<EntityType<?>, EntityType<IgnitionBrute>> TYPE =
            TYPES.register("ignition_brute", () -> EntityType.Builder.of(IgnitionBrute::new, MobCategory.MONSTER)
                    .sized(1.95F, 3.35F).eyeHeight(2.92F).clientTrackingRange(10).updateInterval(1)
                    .build(CtcDungeons.id("ignition_brute").toString()));

    public static void register(IEventBus bus) {
        TYPES.register(bus);
        bus.addListener(IgnitionBrute::attributes);
    }

    private static void attributes(EntityAttributeCreationEvent event) {
        event.put(TYPE.get(), Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 240)
                .add(Attributes.MOVEMENT_SPEED, .27).add(Attributes.ATTACK_DAMAGE, 9)
                .add(Attributes.ARMOR, 6).add(Attributes.KNOCKBACK_RESISTANCE, .9)
                .add(Attributes.FOLLOW_RANGE, 48).add(Attributes.STEP_HEIGHT, 1).build());
    }

    public enum Move {
        WALK(0), PUNCH_RIGHT(15), BRACE(23), RUSH(16), RECOVER(18), SLAM(38), PUNCH_LEFT(15), SWEEP(28);
        public final int duration;
        Move(int duration) { this.duration = duration; }
    }

    private static final EntityDataAccessor<Integer> MOVE =
            SynchedEntityData.defineId(IgnitionBrute.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Float> HEADING =
            SynchedEntityData.defineId(IgnitionBrute.class, EntityDataSerializers.FLOAT);
    public static final int SLAM_HIT = 22;
    private static final int SLAM_RADIUS = 6;
    public static final int SWEEP_HIT = 14;
    private static final int SWEEP_RADIUS = 4;
    private int started, punchDelay, rushDelay = 35, slamDelay = 70, sweepDelay = 45;
    private final Set<Integer> struck = new HashSet<>();

    public IgnitionBrute(EntityType<? extends IgnitionBrute> type, Level level) {
        super(type, level);
        xpReward = 35;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(MOVE, 0);
        builder.define(HEADING, 0F);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (key.equals(MOVE)) started = tickCount;
    }

    @Override
    protected void registerGoals() {
        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    public Move action() { return Move.values()[entityData.get(MOVE)]; }
    public int elapsed() { return tickCount - started; }

    private void begin(Move move) {
        entityData.set(MOVE, move.ordinal());
        started = tickCount;
        getNavigation().stop();
        setDeltaMovement(0, getDeltaMovement().y, 0);
    }

    private Vec3 heading() {
        return Vec3.directionFromRotation(0, entityData.get(HEADING));
    }

    private void aim(LivingEntity target) {
        entityData.set(HEADING, (float)Math.toDegrees(Math.atan2(target.getZ()-getZ(), target.getX()-getX()))-90F);
    }

    private boolean inFront(ServerPlayer player, double reach) {
        Vec3 delta = player.position().subtract(position());
        return delta.lengthSqr() <= reach*reach && Math.abs(delta.y) < 2.5
                && (delta.horizontalDistance() < .8 || delta.dot(heading()) > delta.horizontalDistance()*.45)
                && hasLineOfSight(player);
    }

    private static boolean eligible(ServerPlayer player) {
        return player.isAlive() && !player.isCreative() && !player.isSpectator() && !player.isRemoved();
    }

    private boolean inArea(ServerPlayer player, double radius) {
        return Math.abs(player.getY()-getY()) <= 2
                && position().subtract(player.position()).horizontalDistanceSqr() <= radius*radius
                && hasLineOfSight(player);
    }

    private void slamRing(ServerLevel server, boolean impact) {
        for (int i = 0; i < 40; i++) {
            double angle = i*Math.PI/20;
            server.sendParticles(impact ? ParticleTypes.POOF : ParticleTypes.SMOKE,
                    getX()+SLAM_RADIUS*Math.cos(angle), getY()+.12, getZ()+SLAM_RADIUS*Math.sin(angle),
                    impact ? 3 : 1, .08, .05, .08, impact ? .08 : .005);
        }
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        if (!(level() instanceof ServerLevel server)) return;
        if (rushDelay > 0) rushDelay--;
        if (slamDelay > 0) slamDelay--;
        if (sweepDelay > 0) sweepDelay--;
        if (punchDelay > 0) punchDelay--;
        Move move = action();
        int age = elapsed();
        ServerPlayer target = getTarget() instanceof ServerPlayer p && eligible(p) ? p : null;
        if (move != Move.WALK) {
            setYRot(entityData.get(HEADING));
            setYHeadRot(getYRot());
            setYBodyRot(getYRot());
        }
        switch (move) {
            case WALK -> {
                if (target == null) {
                    getNavigation().stop();
                    return;
                }
                double d = distanceTo(target);
                getLookControl().setLookAt(target, 30, 20);
                aim(target);
                if (slamDelay == 0 && onGround() && inArea(target, SLAM_RADIUS)) {
                    slamDelay = 200;
                    begin(Move.SLAM);
                    playSound(SoundEvents.IRON_GOLEM_REPAIR, 1.4F, .52F);
                } else if (sweepDelay == 0 && inArea(target, SWEEP_RADIUS)) {
                    sweepDelay = 140;
                    begin(Move.SWEEP);
                    playSound(SoundEvents.IRON_GOLEM_ATTACK, 1.2F, .6F);
                } else if (d < 3.1 && hasLineOfSight(target)) {
                    getNavigation().stop();
                    if (punchDelay == 0) {
                        punchDelay = 27;
                        begin(random.nextBoolean() ? Move.PUNCH_LEFT : Move.PUNCH_RIGHT);
                    }
                } else if (rushDelay == 0 && d >= 5 && d < 22 && Math.abs(target.getY()-getY()) < 2 && hasLineOfSight(target)) {
                    rushDelay = 145;
                    begin(Move.BRACE);
                    playSound(SoundEvents.RAVAGER_ROAR, 1.2F, .68F);
                } else if (tickCount%8 == 0 || getNavigation().isDone()) {
                    getNavigation().moveTo(target, 1.08);
                }
            }
            case SLAM -> {
                if (age == 1 || age == 12) slamRing(server, false);
                if (age == SLAM_HIT && onGround()) {
                    playSound(SoundEvents.ANVIL_LAND, 1.5F, .52F);
                    slamRing(server, true);
                    server.sendParticles(ParticleTypes.POOF, getX(), getY()+.15, getZ(), 45, 1, .1, 1, .14);
                    for (ServerPlayer p : server.getEntitiesOfClass(ServerPlayer.class,
                            getBoundingBox().inflate(SLAM_RADIUS, 2, SLAM_RADIUS), IgnitionBrute::eligible)) {
                        if (inArea(p, SLAM_RADIUS)) {
                            p.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 80, 1), this);
                        }
                    }
                }
                if (age >= move.duration) begin(Move.WALK);
            }
            case SWEEP -> {
                if (age == SWEEP_HIT) {
                    playSound(SoundEvents.PLAYER_ATTACK_SWEEP, 2F, .65F);
                    for (int i = 0; i < 16; i++) {
                        double angle = i*Math.PI/8;
                        server.sendParticles(ParticleTypes.SWEEP_ATTACK,
                                getX()+3*Math.cos(angle), getY()+1.1, getZ()+3*Math.sin(angle),
                                1, 0, 0, 0, 0);
                    }
                    for (ServerPlayer p : server.getEntitiesOfClass(ServerPlayer.class,
                            getBoundingBox().inflate(SWEEP_RADIUS, 2, SWEEP_RADIUS), IgnitionBrute::eligible)) {
                        if (!inArea(p, SWEEP_RADIUS)) continue;
                        Vec3 away = p.position().subtract(position()).multiply(1, 0, 1);
                        launch(p, away.lengthSqr() < 1.0E-6 ? heading() : away.normalize(), 1.32, .5);
                    }
                }
                if (age >= move.duration) begin(Move.WALK);
            }
            case PUNCH_LEFT, PUNCH_RIGHT -> {
                if (age == 8 && target != null && inFront(target, 3.55)) doHurtTarget(target);
                if (age >= move.duration) begin(Move.WALK);
            }
            case BRACE -> {
                if (age%4 == 0) {
                    for (int i = 1; i <= 14; i++) {
                        Vec3 at = position().add(heading().scale(i));
                        if (!server.getBlockState(net.minecraft.core.BlockPos.containing(at)).isAir()) break;
                        server.sendParticles(ParticleTypes.FLAME, at.x, at.y+.12, at.z, 2, .2, .02, .2, 0);
                    }
                }
                if (age >= move.duration) {
                    struck.clear();
                    begin(Move.RUSH);
                }
            }
            case RUSH -> {
                for (ServerPlayer p : server.getEntitiesOfClass(ServerPlayer.class,
                        getBoundingBox().inflate(.4, .05, .4), IgnitionBrute::eligible)) {
                    if (hasLineOfSight(p) && struck.add(p.getId())) launch(p, heading(), 1.52, .69);
                }
                if (horizontalCollision || age >= move.duration) {
                    playSound(SoundEvents.ANVIL_LAND, .85F, .65F);
                    begin(Move.RECOVER);
                } else {
                    Vec3 velocity = heading().scale(.97);
                    setDeltaMovement(velocity.x, getDeltaMovement().y, velocity.z);
                    server.sendParticles(ParticleTypes.CAMPFIRE_COSY_SMOKE, getX(), getY()+.25, getZ(), 2, .5, .1, .5, .02);
                }
            }
            case RECOVER -> {
                if (age >= move.duration) begin(Move.WALK);
            }
        }
    }

    private void launch(ServerPlayer player, Vec3 dir, double power, double lift) {
        player.hurt(damageSources().mobAttack(this), (float)getAttributeValue(Attributes.ATTACK_DAMAGE));
        player.setDeltaMovement(dir.x*power, lift, dir.z*power);
        player.hurtMarked = true;
        player.connection.send(new ClientboundSetEntityMotionPacket(player));
    }

    @Override protected SoundEvent getAmbientSound() { return SoundEvents.ZOMBIE_AMBIENT; }
    @Override protected SoundEvent getHurtSound(DamageSource source) { return SoundEvents.ZOMBIE_HURT; }
    @Override protected SoundEvent getDeathSound() { return SoundEvents.ZOMBIE_DEATH; }
    @Override public float getVoicePitch() { return .63F; }
}
