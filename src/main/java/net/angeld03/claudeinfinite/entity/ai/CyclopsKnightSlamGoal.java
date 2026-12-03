package net.angeld03.claudeinfinite.entity.ai;

import net.angeld03.claudeinfinite.entity.CyclopsKnightEntity;
import net.angeld03.claudeinfinite.registry.ModSounds;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.AABB;
import net.minecraft.sounds.SoundSource;

import java.util.EnumSet;
import java.util.List;

/**
 * Slam / AoE stomp: charges up for 40 ticks, then deals damage in a radius
 * and launches nearby entities into the air. Cooldown: 5-8 s, only on PHASE_2+.
 */
public class CyclopsKnightSlamGoal extends Goal {

    private final CyclopsKnightEntity boss;
    private int cooldown = 0;
    private int chargeUp = 0;
    private boolean executing = false;
    private static final float SLAM_RADIUS   = 6.0F;
    private static final float SLAM_DAMAGE   = 18.0F;
    private static final float SLAM_LAUNCH_Y = 1.1F;

    public CyclopsKnightSlamGoal(CyclopsKnightEntity boss) {
        this.boss = boss;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
        if (boss.getPhase() == CyclopsKnightEntity.CyclopsPhase.PHASE_1) return false;
        LivingEntity target = boss.getTarget();
        if (target == null) return false;
        if (cooldown > 0) { cooldown--; return false; }
        double dist = boss.distanceToSqr(target);
        return dist < 100.0; // within 10 blocks
    }

    @Override
    public void start() {
        executing = true;
        chargeUp = 0;
        boss.triggerAnim("main", "attack_slam");
        boss.level().playSound(null, boss.getX(), boss.getY(), boss.getZ(),
                ModSounds.CYCLOPS_ARMOR.get(), SoundSource.HOSTILE, 2.0F, 0.8F);
    }

    @Override
    public void tick() {
        chargeUp++;
        if (chargeUp == 40) executeSlam();
    }

    private void executeSlam() {
        boss.level().playSound(null, boss.getX(), boss.getY(), boss.getZ(),
                ModSounds.CYCLOPS_SLAM.get(), SoundSource.HOSTILE, 3.0F, 0.6F);

        AABB box = boss.getBoundingBox().inflate(SLAM_RADIUS);
        List<LivingEntity> nearby = boss.level().getEntitiesOfClass(LivingEntity.class, box,
                e -> e != boss && e.isAlive());

        for (LivingEntity entity : nearby) {
            float dist = (float) boss.distanceTo(entity);
            if (dist < SLAM_RADIUS) {
                float scaled = SLAM_DAMAGE * (1.0F - dist / SLAM_RADIUS);
                entity.hurt(boss.damageSources().mobAttack(boss), scaled);
                // Knockback + launch
                double dx = entity.getX() - boss.getX();
                double dz = entity.getZ() - boss.getZ();
                double len = Math.sqrt(dx * dx + dz * dz);
                if (len > 0) {
                    entity.setDeltaMovement(dx / len * 1.4, SLAM_LAUNCH_Y, dz / len * 1.4);
                }
            }
        }
        // Ground shake particles – handled client-side via sound event
        executing = false;
        cooldown = 100 + boss.getRandom().nextInt(60); // 5-8 s
    }

    @Override
    public boolean canContinueToUse() {
        return executing && chargeUp < 40;
    }

    @Override
    public void stop() {
        executing = false;
    }
}
