package com.cogstocosmos.dungeons.entity;

import com.cogstocosmos.dungeons.CtcDungeons;
import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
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
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.joml.Vector3f;

/**
 * The boss of the Moon crash site: the freighter's security mech, still guarding the bridge. Every special attack
 * shows where it will land before it does:
 *
 * <ul>
 * <li>claw swipe in front of it, up close;</li>
 * <li>arm cannon: a red aiming line follows the target, locks, and a moment later the beam fires along the locked line;
 *     walls and pillars stop it;</li>
 * <li>leap: it crouches, jumps in an arc to where the target stood (that spot is ringed while it flies) and sends out a
 *     shockwave when it lands;</li>
 * <li>below half health it overheats: everything comes faster, but after every cannon shot it has to vent, and while
 *     venting it stands still and takes extra damage.</li>
 * </ul>
 */
public final class WreckWarden extends Monster {
    private static final DeferredRegister<EntityType<?>> TYPES =
            DeferredRegister.create(Registries.ENTITY_TYPE, CtcDungeons.MOD_ID);
    public static final DeferredHolder<EntityType<?>, EntityType<WreckWarden>> TYPE =
            TYPES.register("wreck_warden", () -> EntityType.Builder.of(WreckWarden::new, MobCategory.MONSTER)
                    .sized(2.1F, 3.6F).eyeHeight(3.1F).clientTrackingRange(10).updateInterval(1).fireImmune()
                    .build(CtcDungeons.id("wreck_warden").toString()));

    public static void register(IEventBus bus) {
        TYPES.register(bus);
        bus.addListener(WreckWarden::attributes);
    }

    private static void attributes(EntityAttributeCreationEvent event) {
        event.put(TYPE.get(), Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 420)
                .add(Attributes.MOVEMENT_SPEED, .25).add(Attributes.ATTACK_DAMAGE, 11)
                .add(Attributes.ARMOR, 10).add(Attributes.ARMOR_TOUGHNESS, 4).add(Attributes.KNOCKBACK_RESISTANCE, 1)
                .add(Attributes.FOLLOW_RANGE, 48).add(Attributes.STEP_HEIGHT, 1.1).build());
    }

    public enum Move {
        WALK(0), CLAW(18), AIM(34), CROUCH(14), LEAP(26), LAND(18), VENT(60);
        public final int duration;
        Move(int duration) { this.duration = duration; }
    }

    public static final int CLAW_HIT = 9;
    /** Ticks of AIM: the line follows the target until LOCK, the beam fires at FIRE. */
    public static final int LOCK = 20, FIRE = 30;
    private static final double BEAM_RANGE = 30, BEAM_WIDTH = .55;
    private static final double SHOCK_RADIUS = 5.5;
    private static final DustParticleOptions AIM_DUST = new DustParticleOptions(new Vector3f(1F, .15F, .1F), 1.2F);
    private static final DustParticleOptions LOCK_DUST = new DustParticleOptions(new Vector3f(1F, .85F, .2F), 1.6F);

    private static final EntityDataAccessor<Integer> MOVE =
            SynchedEntityData.defineId(WreckWarden.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Float> HEADING =
            SynchedEntityData.defineId(WreckWarden.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Boolean> HOT =
            SynchedEntityData.defineId(WreckWarden.class, EntityDataSerializers.BOOLEAN);

    private int started, clawDelay = 10, cannonDelay = 60, leapDelay = 120;
    private Vec3 aimFrom = Vec3.ZERO, aimTo = Vec3.ZERO, leapFrom = Vec3.ZERO, leapTo = Vec3.ZERO;
    private final Set<Integer> struck = new HashSet<>();

    public WreckWarden(EntityType<? extends WreckWarden> type, Level level) {
        super(type, level);
        xpReward = 60;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(MOVE, 0);
        builder.define(HEADING, 0F);
        builder.define(HOT, false);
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
    /** Below half health: faster, and it vents after every cannon shot. */
    public boolean overheated() { return entityData.get(HOT); }

    private void begin(Move move) {
        entityData.set(MOVE, move.ordinal());
        started = tickCount;
        getNavigation().stop();
        setDeltaMovement(0, getDeltaMovement().y, 0);
    }

    private Vec3 heading() {
        return Vec3.directionFromRotation(0, entityData.get(HEADING));
    }

    private void face(Vec3 at) {
        entityData.set(HEADING, (float)Math.toDegrees(Math.atan2(at.z - getZ(), at.x - getX())) - 90F);
    }

    private static boolean eligible(ServerPlayer player) {
        return player.isAlive() && !player.isCreative() && !player.isSpectator() && !player.isRemoved();
    }

    /** Where the cannon barrel is: right shoulder, in front of the body. */
    private Vec3 muzzle() {
        Vec3 side = heading().yRot((float)(-Math.PI / 2));
        return position().add(0, 2.55, 0).add(heading().scale(1.4)).add(side.scale(-1.05));
    }

    private int cooldown(int ticks) {
        return overheated() ? ticks * 3 / 5 : ticks;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (action() == Move.VENT) {
            amount *= 1.75F;
        }
        return super.hurt(source, amount);
    }

    @Override
    public boolean causeFallDamage(float distance, float multiplier, DamageSource source) {
        return false;
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        if (!(level() instanceof ServerLevel server)) return;
        if (!overheated() && getHealth() <= getMaxHealth() / 2) {
            entityData.set(HOT, true);
            playSound(SoundEvents.BLAZE_SHOOT, 2F, .5F);
            server.sendParticles(ParticleTypes.LARGE_SMOKE, getX(), getY() + 2.5, getZ(), 40, .8, .6, .8, .04);
        }
        if (clawDelay > 0) clawDelay--;
        if (cannonDelay > 0) cannonDelay--;
        if (leapDelay > 0) leapDelay--;
        Move move = action();
        int age = elapsed();
        ServerPlayer target = getTarget() instanceof ServerPlayer p && eligible(p) ? p : null;
        if (move != Move.WALK) {
            setYRot(entityData.get(HEADING));
            setYHeadRot(getYRot());
            setYBodyRot(getYRot());
        }
        if (overheated() && tickCount % 6 == 0) {
            server.sendParticles(ParticleTypes.SMOKE, getX(), getY() + 3.2, getZ(), 2, .5, .1, .5, .01);
        }
        switch (move) {
            case WALK -> walk(server, target);
            case CLAW -> {
                if (age == CLAW_HIT) {
                    playSound(SoundEvents.PLAYER_ATTACK_SWEEP, 1.6F, .6F);
                    for (ServerPlayer p : server.getEntitiesOfClass(ServerPlayer.class,
                            getBoundingBox().inflate(3.2, 1, 3.2), WreckWarden::eligible)) {
                        Vec3 delta = p.position().subtract(position());
                        if (delta.horizontalDistance() <= 4.1 && Math.abs(delta.y) < 2.5 && hasLineOfSight(p)
                                && (delta.horizontalDistance() < 1 || delta.dot(heading()) > delta.horizontalDistance() * .3)) {
                            hit(p, 1F, delta.multiply(1, 0, 1).normalize(), .55, .18);
                        }
                    }
                }
                if (age >= move.duration) begin(Move.WALK);
            }
            case AIM -> aim(server, target, age);
            case CROUCH -> {
                if (age % 3 == 0) ring(server, leapTo, 2.5, LOCK_DUST);
                if (age >= move.duration) {
                    leapFrom = position();
                    setNoGravity(true);
                    playSound(SoundEvents.PISTON_EXTEND, 2F, .5F);
                    server.sendParticles(ParticleTypes.POOF, getX(), getY() + .1, getZ(), 30, 1, .1, 1, .1);
                    begin(Move.LEAP);
                }
            }
            case LEAP -> {
                if (age % 2 == 0) ring(server, leapTo, 2.5, LOCK_DUST);
                double s = Math.min(1, (age + 1) / (double)move.duration);
                double apex = 5 + leapFrom.distanceTo(leapTo) * .2;
                Vec3 next = leapFrom.lerp(leapTo, s).add(0, 4 * apex * s * (1 - s), 0);
                Vec3 step = next.subtract(position());
                Vec3 before = position();
                move(MoverType.SELF, step);
                boolean blocked = position().distanceToSqr(before.add(step)) > .04;
                if (age >= move.duration - 1 || blocked && s > .5) {
                    land(server);
                }
            }
            case LAND -> {
                if (age >= move.duration) begin(Move.WALK);
            }
            case VENT -> {
                if (age % 3 == 0) {
                    server.sendParticles(ParticleTypes.CLOUD, getX(), getY() + 2.9, getZ(), 6, .6, .2, .6, .08);
                    server.sendParticles(ParticleTypes.LAVA, getX(), getY() + 2.2, getZ(), 1, .5, .4, .5, 0);
                }
                if (age == 1) playSound(SoundEvents.FIRE_EXTINGUISH, 2F, .6F);
                if (age >= move.duration) begin(Move.WALK);
            }
        }
    }

    private void walk(ServerLevel server, ServerPlayer target) {
        if (target == null) {
            getNavigation().stop();
            return;
        }
        double d = distanceTo(target);
        getLookControl().setLookAt(target, 30, 20);
        face(target.position());
        boolean sees = hasLineOfSight(target);
        if (d < 3.8 && sees) {
            getNavigation().stop();
            if (clawDelay == 0) {
                clawDelay = cooldown(26);
                begin(Move.CLAW);
                playSound(SoundEvents.IRON_GOLEM_ATTACK, 1.3F, .7F);
            }
        } else if (leapDelay == 0 && d >= 7 && d < 22 && onGround() && sees) {
            leapDelay = cooldown(220);
            leapTo = target.position();
            face(leapTo);
            begin(Move.CROUCH);
            playSound(SoundEvents.IRON_GOLEM_REPAIR, 1.5F, .5F);
        } else if (cannonDelay == 0 && d >= 4 && d < BEAM_RANGE && sees) {
            cannonDelay = cooldown(150);
            begin(Move.AIM);
            playSound(SoundEvents.BEACON_ACTIVATE, 2F, 1.6F);
        } else if (tickCount % 8 == 0 || getNavigation().isDone()) {
            getNavigation().moveTo(target, overheated() ? 1.3 : 1.05);
        }
    }

    private void aim(ServerLevel server, ServerPlayer target, int age) {
        if (age <= LOCK && target != null) {
            face(target.position());
            aimFrom = muzzle();
            Vec3 at = target.position().add(0, target.getBbHeight() * .5, 0);
            aimTo = aimFrom.add(at.subtract(aimFrom).normalize().scale(BEAM_RANGE));
        }
        if (age == LOCK) playSound(SoundEvents.NOTE_BLOCK_PLING.value(), 2F, 1.9F);
        Vec3 end = beamEnd();
        if (age % 2 == 0 && age < FIRE) {
            line(server, aimFrom, end, age < LOCK ? AIM_DUST : LOCK_DUST, .7);
        }
        if (age == FIRE) {
            playSound(SoundEvents.GENERIC_EXPLODE.value(), 2.2F, 1.5F);
            playSound(SoundEvents.BEACON_DEACTIVATE, 2F, 2F);
            line(server, aimFrom, end, null, .35);
            server.sendParticles(ParticleTypes.EXPLOSION, end.x, end.y, end.z, 1, 0, 0, 0, 0);
            struck.clear();
            for (ServerPlayer p : server.getEntitiesOfClass(ServerPlayer.class,
                    new AABB(aimFrom, end).inflate(1), WreckWarden::eligible)) {
                if (p.getBoundingBox().inflate(BEAM_WIDTH).clip(aimFrom, end).isPresent() && struck.add(p.getId())) {
                    hit(p, 1.6F, end.subtract(aimFrom).multiply(1, 0, 1).normalize(), .4, .15);
                }
            }
        }
        if (age >= Move.AIM.duration) {
            begin(overheated() ? Move.VENT : Move.WALK);
        }
    }

    /** Where the beam stops: the first block on the locked line. */
    private Vec3 beamEnd() {
        HitResult hit = level().clip(new ClipContext(aimFrom, aimTo, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        return hit.getType() == HitResult.Type.MISS ? aimTo : hit.getLocation();
    }

    private void land(ServerLevel server) {
        setNoGravity(false);
        setDeltaMovement(0, -.3, 0);
        begin(Move.LAND);
        playSound(SoundEvents.ANVIL_LAND, 2F, .45F);
        playSound(SoundEvents.GENERIC_EXPLODE.value(), 1.4F, .7F);
        server.sendParticles(ParticleTypes.EXPLOSION, getX(), getY() + .3, getZ(), 3, 1, .1, 1, 0);
        for (int i = 0; i < 48; i++) {
            double angle = i * Math.PI / 24;
            server.sendParticles(ParticleTypes.POOF, getX() + SHOCK_RADIUS * Math.cos(angle), getY() + .15,
                    getZ() + SHOCK_RADIUS * Math.sin(angle), 2, .1, .05, .1, .06);
        }
        for (ServerPlayer p : server.getEntitiesOfClass(ServerPlayer.class,
                getBoundingBox().inflate(SHOCK_RADIUS, 2.5, SHOCK_RADIUS), WreckWarden::eligible)) {
            Vec3 away = p.position().subtract(position()).multiply(1, 0, 1);
            if (away.lengthSqr() <= SHOCK_RADIUS * SHOCK_RADIUS && Math.abs(p.getY() - getY()) < 2.5) {
                hit(p, 1.2F, away.lengthSqr() < 1.0E-4 ? heading() : away.normalize(), .75, .3);
            }
        }
    }

    @Override
    public void die(DamageSource source) {
        setNoGravity(false);
        super.die(source);
    }

    /** Knockback is kept small: in Moon gravity a player who is thrown flies a long way. */
    private void hit(ServerPlayer player, float scale, Vec3 dir, double power, double lift) {
        player.hurt(damageSources().mobAttack(this), (float)getAttributeValue(Attributes.ATTACK_DAMAGE) * scale);
        player.setDeltaMovement(dir.x * power, lift, dir.z * power);
        player.hurtMarked = true;
        player.connection.send(new ClientboundSetEntityMotionPacket(player));
    }

    private static void line(ServerLevel server, Vec3 from, Vec3 to, DustParticleOptions dust, double spacing) {
        Vec3 delta = to.subtract(from);
        int steps = (int)Math.ceil(delta.length() / spacing);
        for (int i = 0; i <= steps; i++) {
            Vec3 at = from.add(delta.scale(i / (double)Math.max(1, steps)));
            if (dust == null) {
                server.sendParticles(ParticleTypes.END_ROD, at.x, at.y, at.z, 1, .05, .05, .05, .01);
                server.sendParticles(ParticleTypes.FLAME, at.x, at.y, at.z, 1, .08, .08, .08, .01);
            } else {
                server.sendParticles(dust, at.x, at.y, at.z, 1, 0, 0, 0, 0);
            }
        }
    }

    private static void ring(ServerLevel server, Vec3 at, double radius, DustParticleOptions dust) {
        BlockPos ground = BlockPos.containing(at);
        for (int i = 0; i < 24; i++) {
            double angle = i * Math.PI / 12;
            server.sendParticles(dust, at.x + radius * Math.cos(angle), ground.getY() + .15,
                    at.z + radius * Math.sin(angle), 1, 0, 0, 0, 0);
        }
    }

    @Override protected SoundEvent getAmbientSound() { return SoundEvents.IRON_GOLEM_STEP; }
    @Override protected SoundEvent getHurtSound(DamageSource source) { return SoundEvents.IRON_GOLEM_HURT; }
    @Override protected SoundEvent getDeathSound() { return SoundEvents.IRON_GOLEM_DEATH; }
    @Override public float getVoicePitch() { return .55F; }
    @Override protected float getSoundVolume() { return 1.6F; }

    @Override
    public boolean doHurtTarget(net.minecraft.world.entity.Entity entity) {
        // Melee goes through CLAW; the vanilla attack is never used
        return false;
    }

    /** For the renderer: whether the mech is in the air. */
    public boolean airborne() {
        return action() == Move.LEAP;
    }
}
