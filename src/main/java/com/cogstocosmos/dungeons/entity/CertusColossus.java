package com.cogstocosmos.dungeons.entity;

import com.cogstocosmos.dungeons.CtcDungeons;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.joml.Vector3f;

/**
 * The boss of the Meteor Crater: certus quartz grown into a giant around the meteorite's heart. Every special attack
 * shows where it will land before it does: the beam traces its line while it charges, the eruptions ring the ground.
 * At half health it raises four certus pylons and takes no harm until players break them all.
 */
public final class CertusColossus extends Monster {
    private static final DeferredRegister<EntityType<?>> TYPES =
            DeferredRegister.create(Registries.ENTITY_TYPE, CtcDungeons.MOD_ID);
    public static final DeferredHolder<EntityType<?>, EntityType<CertusColossus>> TYPE =
            TYPES.register("certus_colossus", () -> EntityType.Builder.of(CertusColossus::new, MobCategory.MONSTER)
                    .sized(2.4F, 4.2F).eyeHeight(3.6F).clientTrackingRange(10).updateInterval(1).fireImmune()
                    .build(CtcDungeons.id("certus_colossus").toString()));

    public static void register(IEventBus bus) {
        TYPES.register(bus);
        bus.addListener(CertusColossus::attributes);
    }

    private static void attributes(EntityAttributeCreationEvent event) {
        event.put(TYPE.get(), Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 480)
                .add(Attributes.MOVEMENT_SPEED, .25).add(Attributes.ATTACK_DAMAGE, 11)
                .add(Attributes.ARMOR, 10).add(Attributes.KNOCKBACK_RESISTANCE, 1)
                .add(Attributes.FOLLOW_RANGE, 48).add(Attributes.STEP_HEIGHT, 1.5).build());
    }

    public enum Move {
        WALK(0), SMASH(24), CHARGE(30), BEAM(26), ERUPT(40), RAISE(40), STAGGER(80);
        public final int duration;

        Move(int duration) {
            this.duration = duration;
        }
    }

    private static final EntityDataAccessor<Integer> MOVE =
            SynchedEntityData.defineId(CertusColossus.class, EntityDataSerializers.INT);
    private static final EntityDataAccessor<Float> HEADING =
            SynchedEntityData.defineId(CertusColossus.class, EntityDataSerializers.FLOAT);
    private static final EntityDataAccessor<Boolean> SHIELDED =
            SynchedEntityData.defineId(CertusColossus.class, EntityDataSerializers.BOOLEAN);

    public static final int SMASH_HIT = 12;
    private static final double SMASH_REACH = 4.2;
    private static final double BEAM_LENGTH = 26;
    private static final double BEAM_WIDTH = 1.1;
    private static final float BEAM_ARC = 50F;
    private static final int ERUPT_HIT = 26;
    private static final double ERUPT_RADIUS = 2.2;
    private static final int PYLONS = 4;
    private static final int PYLON_HEIGHT = 3;
    private static final double PYLON_RING = 9;
    private static final DustParticleOptions BEAM_DUST = new DustParticleOptions(new Vector3f(.75F, .9F, 1F), 1.4F);

    private int started, smashDelay, beamDelay = 60, eruptDelay = 120;
    private float sweep;
    private boolean shieldRaised;
    private final List<Vec3> eruptions = new ArrayList<>();
    private final Map<Integer, Integer> beamHits = new HashMap<>();
    /** Bottom block of every standing pylon. */
    private final List<BlockPos> pylons = new ArrayList<>();

    public CertusColossus(EntityType<? extends CertusColossus> type, Level level) {
        super(type, level);
        xpReward = 60;
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(MOVE, 0);
        builder.define(HEADING, 0F);
        builder.define(SHIELDED, false);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (key.equals(MOVE)) {
            started = tickCount;
        }
    }

    @Override
    protected void registerGoals() {
        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    public Move action() {
        return Move.values()[entityData.get(MOVE)];
    }

    public int elapsed() {
        return tickCount - started;
    }

    public boolean shielded() {
        return entityData.get(SHIELDED);
    }

    private void begin(Move move) {
        entityData.set(MOVE, move.ordinal());
        started = tickCount;
        getNavigation().stop();
        setDeltaMovement(0, getDeltaMovement().y, 0);
    }

    private float heading() {
        return entityData.get(HEADING);
    }

    private static Vec3 direction(float yaw) {
        return Vec3.directionFromRotation(0, yaw);
    }

    private void aim(LivingEntity target) {
        entityData.set(HEADING, (float) Math.toDegrees(Math.atan2(target.getZ() - getZ(), target.getX() - getX())) - 90F);
    }

    private static boolean eligible(ServerPlayer player) {
        return player.isAlive() && !player.isCreative() && !player.isSpectator() && !player.isRemoved();
    }

    /** Every player near, whatever the game mode: for messages. */
    private List<ServerPlayer> audience(ServerLevel server) {
        return server.getEntitiesOfClass(ServerPlayer.class, getBoundingBox().inflate(48, 16, 48));
    }

    private List<ServerPlayer> playersNear(ServerLevel server, double range) {
        return server.getEntitiesOfClass(ServerPlayer.class, getBoundingBox().inflate(range, 8, range),
                CertusColossus::eligible);
    }

    // ------------------------------------------------------------------ damage

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (shielded() && !source.is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            if (!level().isClientSide && source.getEntity() instanceof ServerPlayer player) {
                playSound(SoundEvents.AMETHYST_BLOCK_HIT, 1.2F, .6F);
                player.displayClientMessage(Component.translatable("message.ctcdungeons.colossus_shielded"), true);
            }
            return false;
        }
        if (action() == Move.STAGGER) {
            amount *= 1.5F;
        }
        return super.hurt(source, amount);
    }

    // ------------------------------------------------------------------ AI

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        if (!(level() instanceof ServerLevel server)) {
            return;
        }
        if (smashDelay > 0) smashDelay--;
        if (beamDelay > 0) beamDelay--;
        if (eruptDelay > 0) eruptDelay--;
        tickPylons(server);
        Move move = action();
        int age = elapsed();
        ServerPlayer target = getTarget() instanceof ServerPlayer p && eligible(p) ? p : null;
        if (move != Move.WALK) {
            setYRot(heading());
            setYHeadRot(getYRot());
            setYBodyRot(getYRot());
        }
        switch (move) {
            case WALK -> walk(server, target);
            case SMASH -> {
                if (age == SMASH_HIT) {
                    playSound(SoundEvents.ANVIL_LAND, 1.4F, .6F);
                    Vec3 front = position().add(direction(heading()).scale(2.2));
                    server.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, quartz()), front.x, getY() + .2,
                            front.z, 30, 1, .1, 1, .2);
                    for (ServerPlayer p : playersNear(server, SMASH_REACH + 1)) {
                        Vec3 delta = p.position().subtract(position());
                        if (delta.horizontalDistance() <= SMASH_REACH && Math.abs(delta.y) < 3
                                && delta.dot(direction(heading())) > -.5 && hasLineOfSight(p)) {
                            doHurtTarget(p);
                        }
                    }
                }
                if (age >= move.duration) begin(Move.WALK);
            }
            case CHARGE -> {
                // Trace the line the beam starts on; the sweep goes towards `sweep`
                if (age % 3 == 0) {
                    traceBeam(server, heading() - sweep * BEAM_ARC / 2, false);
                }
                if (age % 10 == 0) playSound(SoundEvents.BEACON_AMBIENT, 1.5F, 1.6F + age / 30F);
                if (age >= move.duration) {
                    beamHits.clear();
                    playSound(SoundEvents.BEACON_ACTIVATE, 2F, 1.4F);
                    begin(Move.BEAM);
                }
            }
            case BEAM -> {
                float yaw = heading() - sweep * BEAM_ARC / 2 + sweep * BEAM_ARC * age / move.duration;
                traceBeam(server, yaw, true);
                if (age >= move.duration) {
                    begin(Move.WALK);
                }
            }
            case ERUPT -> {
                if (age < ERUPT_HIT && age % 4 == 0) {
                    for (Vec3 spot : eruptions) {
                        ring(server, spot, ERUPT_RADIUS, ParticleTypes.ELECTRIC_SPARK);
                    }
                }
                if (age == ERUPT_HIT) {
                    playSound(SoundEvents.AMETHYST_CLUSTER_BREAK, 2F, .5F);
                    for (Vec3 spot : eruptions) {
                        server.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, quartz()), spot.x, spot.y + .5,
                                spot.z, 40, .6, 1.2, .6, .3);
                        server.sendParticles(ParticleTypes.END_ROD, spot.x, spot.y + 1, spot.z, 12, .3, 1.5, .3, .05);
                        for (ServerPlayer p : playersNear(server, 40)) {
                            Vec3 delta = p.position().subtract(spot);
                            if (delta.horizontalDistance() <= ERUPT_RADIUS && delta.y > -1 && delta.y < 3) {
                                strike(p, .8F, Vec3.ZERO, .55);
                            }
                        }
                    }
                }
                if (age >= move.duration) {
                    eruptions.clear();
                    begin(Move.WALK);
                }
            }
            case RAISE -> {
                if (age % 5 == 0) ring(server, position(), PYLON_RING, ParticleTypes.END_ROD);
                if (age == 20) raisePylons(server);
                if (age >= move.duration) begin(Move.WALK);
            }
            case STAGGER -> {
                if (age % 6 == 0) {
                    server.sendParticles(ParticleTypes.CRIT, getX(), getY() + 4.3, getZ(), 6, .5, .2, .5, .1);
                }
                if (age >= move.duration) begin(Move.WALK);
            }
        }
    }

    private void walk(ServerLevel server, ServerPlayer target) {
        if (!shieldRaised && getHealth() <= getMaxHealth() / 2) {
            shieldRaised = true;
            begin(Move.RAISE);
            playSound(SoundEvents.AMETHYST_BLOCK_RESONATE, 3F, .5F);
            return;
        }
        if (target == null) {
            getNavigation().stop();
            return;
        }
        double d = distanceTo(target);
        getLookControl().setLookAt(target, 30, 20);
        aim(target);
        boolean enraged = shieldRaised && !shielded();
        if (eruptDelay == 0 && d < 28) {
            eruptDelay = enraged ? 150 : 200;
            eruptions.clear();
            for (ServerPlayer p : playersNear(server, 28)) {
                eruptions.add(p.position());
            }
            begin(Move.ERUPT);
            playSound(SoundEvents.AMETHYST_BLOCK_CHIME, 2F, .5F);
        } else if (beamDelay == 0 && d >= 5 && d < BEAM_LENGTH - 2 && hasLineOfSight(target)) {
            beamDelay = enraged ? 140 : 190;
            sweep = random.nextBoolean() ? 1F : -1F;
            begin(Move.CHARGE);
        } else if (d < SMASH_REACH - .4 && hasLineOfSight(target)) {
            getNavigation().stop();
            if (smashDelay == 0) {
                smashDelay = 30;
                begin(Move.SMASH);
                playSound(SoundEvents.IRON_GOLEM_ATTACK, 1.4F, .5F);
            }
        } else if (tickCount % 8 == 0 || getNavigation().isDone()) {
            getNavigation().moveTo(target, 1.0);
        }
    }

    /** Draws the beam from the chest along a yaw, up to the first wall; when firing, burns the players on it. */
    private void traceBeam(ServerLevel server, float yaw, boolean firing) {
        Vec3 from = position().add(0, 2.6, 0);
        Vec3 dir = direction(yaw);
        Vec3 to = from.add(dir.scale(BEAM_LENGTH));
        HitResult hit = server.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        double length = hit.getType() == HitResult.Type.MISS ? BEAM_LENGTH : hit.getLocation().distanceTo(from);
        for (double t = 1.5; t < length; t += firing ? .5 : 1.2) {
            Vec3 at = from.add(dir.scale(t));
            if (firing) {
                server.sendParticles(BEAM_DUST, at.x, at.y, at.z, 1, .05, .05, .05, 0);
            } else {
                server.sendParticles(ParticleTypes.END_ROD, at.x, at.y - 2.4, at.z, 1, 0, 0, 0, 0);
            }
        }
        if (!firing) {
            return;
        }
        for (ServerPlayer p : playersNear(server, BEAM_LENGTH)) {
            Vec3 chest = p.position().add(0, p.getBbHeight() / 2, 0);
            double t = chest.subtract(from).dot(dir);
            if (t < 0 || t > length) {
                continue;
            }
            Vec3 closest = from.add(dir.scale(t));
            // The beam reaches down to the floor too, so jumping over it is the way out, not crouching
            boolean onLine = closest.multiply(1, 0, 1).distanceTo(chest.multiply(1, 0, 1)) <= BEAM_WIDTH
                    && chest.y < closest.y + 1.2 && chest.y > getY() - .5;
            Integer last = beamHits.get(p.getId());
            if (onLine && (last == null || tickCount - last >= 10)) {
                beamHits.put(p.getId(), tickCount);
                strike(p, .6F, dir, .25);
                p.igniteForSeconds(2);
            }
        }
    }

    private void ring(ServerLevel server, Vec3 centre, double radius,
                      net.minecraft.core.particles.SimpleParticleType particle) {
        int points = (int) Math.max(12, radius * 6);
        for (int i = 0; i < points; i++) {
            double angle = i * Math.PI * 2 / points;
            server.sendParticles(particle, centre.x + radius * Math.cos(angle), centre.y + .15,
                    centre.z + radius * Math.sin(angle), 1, 0, .02, 0, 0);
        }
    }

    private void strike(ServerPlayer player, float share, Vec3 push, double lift) {
        player.hurt(damageSources().mobAttack(this), (float) getAttributeValue(Attributes.ATTACK_DAMAGE) * share);
        player.setDeltaMovement(push.x * .8, lift, push.z * .8);
        player.hurtMarked = true;
        player.connection.send(new ClientboundSetEntityMotionPacket(player));
    }

    // ------------------------------------------------------------------ pylons

    private static BlockState quartz() {
        return block("ae2:quartz_block", Blocks.QUARTZ_BLOCK);
    }

    private static BlockState tip() {
        BlockState state = block("ae2:quartz_cluster", Blocks.AMETHYST_CLUSTER);
        return state.hasProperty(BlockStateProperties.FACING)
                ? state.setValue(BlockStateProperties.FACING, net.minecraft.core.Direction.UP) : state;
    }

    private static BlockState block(String id, Block fallback) {
        return BuiltInRegistries.BLOCK.getOptional(ResourceLocation.parse(id)).orElse(fallback).defaultBlockState();
    }

    /** Raises the pylons on open floor around the boss, PYLON_RING blocks out. */
    private void raisePylons(ServerLevel server) {
        BlockPos base = blockPosition();
        float offset = random.nextFloat() * 90F;
        for (int i = 0; i < PYLONS; i++) {
            BlockPos spot = null;
            for (int tries = 0; tries < 8 && spot == null; tries++) {
                double angle = Math.toRadians(offset + i * 360F / PYLONS + (tries % 2 == 0 ? 1 : -1) * tries * 6);
                double r = PYLON_RING - tries / 2;
                BlockPos at = base.offset((int) Math.round(r * Math.cos(angle)), 0, (int) Math.round(r * Math.sin(angle)));
                for (int dy = -2; dy <= 2 && spot == null; dy++) {
                    BlockPos p = at.above(dy);
                    if (!server.getBlockState(p.below()).isAir() && fits(server, p)) {
                        spot = p;
                    }
                }
            }
            if (spot == null) {
                continue;
            }
            for (int y = 0; y < PYLON_HEIGHT; y++) {
                server.setBlock(spot.above(y), y == PYLON_HEIGHT - 1 ? tip() : quartz(), Block.UPDATE_ALL);
            }
            server.sendParticles(ParticleTypes.END_ROD, spot.getX() + .5, spot.getY() + 1.5, spot.getZ() + .5, 30, .3, 1, .3, .05);
            pylons.add(spot.immutable());
        }
        if (!pylons.isEmpty()) {
            entityData.set(SHIELDED, true);
            playSound(SoundEvents.BEACON_POWER_SELECT, 3F, .7F);
            for (ServerPlayer p : audience(server)) {
                p.displayClientMessage(Component.translatable("message.ctcdungeons.colossus_pylons", getDisplayName()), false);
            }
        }
    }

    private static boolean fits(ServerLevel server, BlockPos pos) {
        for (int y = 0; y < PYLON_HEIGHT; y++) {
            if (!server.getBlockState(pos.above(y)).isAir()
                    || !server.getEntitiesOfClass(Entity.class, new net.minecraft.world.phys.AABB(pos.above(y))).isEmpty()) {
                return false;
            }
        }
        return true;
    }

    /** A pylon stands while any of its blocks is left. */
    private boolean standing(ServerLevel server, BlockPos pylon) {
        for (int y = 0; y < PYLON_HEIGHT; y++) {
            BlockState state = server.getBlockState(pylon.above(y));
            if (state.is(quartz().getBlock()) || state.is(tip().getBlock())) {
                return true;
            }
        }
        return false;
    }

    private void tickPylons(ServerLevel server) {
        if (!shielded()) {
            return;
        }
        pylons.removeIf(pylon -> !standing(server, pylon));
        if (pylons.isEmpty()) {
            entityData.set(SHIELDED, false);
            playSound(SoundEvents.GLASS_BREAK, 3F, .5F);
            for (ServerPlayer p : audience(server)) {
                p.displayClientMessage(Component.translatable("message.ctcdungeons.colossus_exposed", getDisplayName()), true);
            }
            eruptions.clear();
            begin(Move.STAGGER);
            return;
        }
        if (tickCount % 4 == 0) {
            Vec3 heart = position().add(0, 3, 0);
            for (BlockPos pylon : pylons) {
                Vec3 top = Vec3.atCenterOf(pylon.above(PYLON_HEIGHT - 1));
                Vec3 step = heart.subtract(top);
                for (int i = 0; i < 8; i++) {
                    Vec3 at = top.add(step.scale((i + random.nextDouble()) / 8));
                    server.sendParticles(ParticleTypes.ELECTRIC_SPARK, at.x, at.y, at.z, 1, 0, 0, 0, 0);
                }
            }
        }
        if (tickCount % 20 == 0 && getHealth() < getMaxHealth()) {
            heal(2F);
        }
    }

    private void clearPylons() {
        if (level() instanceof ServerLevel server) {
            for (BlockPos pylon : pylons) {
                for (int y = 0; y < PYLON_HEIGHT; y++) {
                    BlockState state = server.getBlockState(pylon.above(y));
                    if (state.is(quartz().getBlock()) || state.is(tip().getBlock())) {
                        server.setBlock(pylon.above(y), Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
                    }
                }
            }
        }
        pylons.clear();
    }

    @Override
    public void die(DamageSource source) {
        clearPylons();
        super.die(source);
    }

    @Override
    public void remove(RemovalReason reason) {
        if (reason.shouldDestroy()) {
            clearPylons();
        }
        super.remove(reason);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("ShieldRaised", shieldRaised);
        tag.putLongArray("Pylons", pylons.stream().mapToLong(BlockPos::asLong).toArray());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        shieldRaised = tag.getBoolean("ShieldRaised");
        pylons.clear();
        for (long pos : tag.getLongArray("Pylons")) {
            pylons.add(BlockPos.of(pos));
        }
        entityData.set(SHIELDED, !pylons.isEmpty());
    }

    @Override
    public boolean causeFallDamage(float distance, float multiplier, DamageSource source) {
        return false;
    }

    @Override protected SoundEvent getAmbientSound() { return SoundEvents.AMETHYST_BLOCK_RESONATE; }
    @Override protected SoundEvent getHurtSound(DamageSource source) { return SoundEvents.AMETHYST_BLOCK_HIT; }
    @Override protected SoundEvent getDeathSound() { return SoundEvents.AMETHYST_BLOCK_BREAK; }
    @Override public float getVoicePitch() { return .5F; }
}
