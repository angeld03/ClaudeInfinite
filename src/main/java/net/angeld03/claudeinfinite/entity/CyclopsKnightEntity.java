package net.angeld03.claudeinfinite.entity;

import net.angeld03.claudeinfinite.entity.ai.*;
import net.angeld03.claudeinfinite.registry.ModSounds;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.*;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.*;
import software.bernie.geckolib.util.GeckoLibUtil;

public class CyclopsKnightEntity extends Monster implements GeoEntity {

    // ---- Animation controllers ----
    private static final RawAnimation IDLE      = RawAnimation.begin().thenLoop("animation.cyclops_knight.idle");
    private static final RawAnimation WALK      = RawAnimation.begin().thenLoop("animation.cyclops_knight.walk");
    private static final RawAnimation ATTACK    = RawAnimation.begin().thenPlay("animation.cyclops_knight.attack_swing");
    private static final RawAnimation SLAM      = RawAnimation.begin().thenPlay("animation.cyclops_knight.attack_slam");
    private static final RawAnimation ROAR      = RawAnimation.begin().thenPlay("animation.cyclops_knight.roar");
    private static final RawAnimation DEATH     = RawAnimation.begin().thenPlayAndHold("animation.cyclops_knight.death");
    private static final RawAnimation CINEMATIC = RawAnimation.begin().thenPlay("animation.cyclops_knight.cinematic_spawn");

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    // ---- Boss bar ----
    private final ServerBossEvent bossEvent = new ServerBossEvent(
            Component.translatable("entity.claudeinfinite.cyclops_knight"),
            BossEvent.BossBarColor.RED,
            BossEvent.BossBarOverlay.NOTCHED_6);

    // ---- Phase state ----
    private CyclopsPhase phase = CyclopsPhase.PHASE_1;
    private int enrageTimer = 0;
    private boolean playedCinematic = false;

    // ---- Constructor ----
    public CyclopsKnightEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        this.xpReward = 250;
        this.setPersistenceRequired();
    }

    // ---- Attributes ----
    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH,         800.0)
                .add(Attributes.ATTACK_DAMAGE,       22.0)
                .add(Attributes.ARMOR,               18.0)
                .add(Attributes.ARMOR_TOUGHNESS,      8.0)
                .add(Attributes.MOVEMENT_SPEED,       0.26)
                .add(Attributes.FOLLOW_RANGE,        48.0)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1.0);
    }

    // ---- Phase logic ----
    public enum CyclopsPhase { PHASE_1, PHASE_2, PHASE_3 }

    private void checkPhase() {
        double ratio = this.getHealth() / this.getMaxHealth();
        CyclopsPhase prev = this.phase;
        if (ratio <= 0.25) {
            this.phase = CyclopsPhase.PHASE_3;
        } else if (ratio <= 0.55) {
            this.phase = CyclopsPhase.PHASE_2;
        } else {
            this.phase = CyclopsPhase.PHASE_1;
        }
        if (this.phase != prev) onPhaseChange(prev, this.phase);
    }

    private void onPhaseChange(CyclopsPhase from, CyclopsPhase to) {
        if (this.level().isClientSide) return;
        this.level().playSound(null, this.getX(), this.getY(), this.getZ(),
                ModSounds.CYCLOPS_ROAR.get(), SoundSource.HOSTILE, 4.0F, to == CyclopsPhase.PHASE_3 ? 0.7F : 1.0F);
        // Speed + damage boost per phase
        double speedBonus  = to == CyclopsPhase.PHASE_3 ? 0.10 : 0.05;
        double damageBonus = to == CyclopsPhase.PHASE_3 ? 10.0 : 5.0;
        var spd = this.getAttribute(Attributes.MOVEMENT_SPEED);
        var dmg = this.getAttribute(Attributes.ATTACK_DAMAGE);
        if (spd != null) spd.setBaseValue(0.26 + speedBonus);
        if (dmg != null) dmg.setBaseValue(22.0 + damageBonus);
        if (to == CyclopsPhase.PHASE_3) {
            this.bossEvent.setColor(BossEvent.BossBarColor.PURPLE);
        }
    }

    public CyclopsPhase getPhase() { return phase; }

    // ---- Goals ----
    @Override
    protected void registerGoals() {
        this.goalSelector.addGoal(0, new FloatGoal(this));
        this.goalSelector.addGoal(1, new CyclopsKnightSlamGoal(this));       // AoE stomp
        this.goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.0, true));
        this.goalSelector.addGoal(3, new WaterAvoidingRandomStrollGoal(this, 0.8));
        this.goalSelector.addGoal(4, new LookAtPlayerGoal(this, Player.class, 12.0F));
        this.goalSelector.addGoal(5, new RandomLookAroundGoal(this));

        this.targetSelector.addGoal(1, new HurtByTargetGoal(this));
        this.targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    // ---- Boss bar ----
    @Override
    public void startSeenByPlayer(ServerPlayer player) {
        super.startSeenByPlayer(player);
        bossEvent.addPlayer(player);
        if (!playedCinematic) {
            playedCinematic = true;
            triggerAnim("main", "cinematic_spawn");
        }
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        bossEvent.removePlayer(player);
    }

    // ---- Tick ----
    @Override
    public void tick() {
        super.tick();
        if (!this.level().isClientSide) {
            bossEvent.setProgress(this.getHealth() / this.getMaxHealth());
            checkPhase();
            // Enrage: phase 3 periodic slams
            if (phase == CyclopsPhase.PHASE_3) {
                enrageTimer++;
                if (enrageTimer >= 60) {
                    enrageTimer = 0;
                    if (this.getTarget() != null) triggerAnim("main", "attack_slam");
                }
            }
        }
    }

    // ---- Sounds ----
    @Override protected SoundEvent  getAmbientSound() { return ModSounds.CYCLOPS_AMBIENT.get(); }
    @Override protected SoundEvent  getHurtSound(DamageSource src) { return ModSounds.CYCLOPS_HURT.get(); }
    @Override protected SoundEvent  getDeathSound() { return ModSounds.CYCLOPS_DEATH.get(); }
    @Override protected SoundEvent  getStepSound()  { return ModSounds.CYCLOPS_STEP.get(); }
    @Override protected float getSoundVolume() { return 2.5F; }

    // ---- GeckoLib ----
    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar r) {
        r.add(new AnimationController<>(this, "main", 4, state -> {
            if (this.isDeadOrDying())
                return state.setAndContinue(DEATH);
            if (state.isMoving())
                return state.setAndContinue(WALK);
            return state.setAndContinue(IDLE);
        })
        .triggerableAnim("attack_swing",  ATTACK)
        .triggerableAnim("attack_slam",   SLAM)
        .triggerableAnim("roar",           ROAR)
        .triggerableAnim("cinematic_spawn",CINEMATIC));
    }

    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    // ---- Combat niceties ----
    @Override
    public boolean removeWhenFarAway(double distanceToClosestPlayer) {
        return false; // never despawn the boss
    }

    // ---- Death cleanup ----
    @Override
    public void die(DamageSource src) {
        super.die(src);
        bossEvent.setVisible(false);
    }
}
