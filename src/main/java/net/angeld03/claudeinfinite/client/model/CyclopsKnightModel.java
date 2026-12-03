package net.angeld03.claudeinfinite.client.model;

import net.angeld03.claudeinfinite.ClaudeInfinite;
import net.angeld03.claudeinfinite.entity.CyclopsKnightEntity;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.client.Minecraft;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.animation.AnimationState;
import software.bernie.geckolib.constant.DataTickets;
import net.minecraft.world.entity.EntityType;

public class CyclopsKnightModel extends GeoModel<CyclopsKnightEntity> {

    private static final ResourceLocation MODEL =
            ResourceLocation.fromNamespaceAndPath(ClaudeInfinite.MOD_ID, "geo/cyclops_knight.geo.json");
    private static final ResourceLocation TEXTURE =
            ResourceLocation.fromNamespaceAndPath(ClaudeInfinite.MOD_ID, "textures/entity/cyclops_knight.png");
    private static final ResourceLocation TEXTURE_ENRAGED =
            ResourceLocation.fromNamespaceAndPath(ClaudeInfinite.MOD_ID, "textures/entity/cyclops_knight_enraged.png");
    private static final ResourceLocation ANIMATION =
            ResourceLocation.fromNamespaceAndPath(ClaudeInfinite.MOD_ID, "animations/cyclops_knight.animation.json");

    @Override public ResourceLocation getModelResource(CyclopsKnightEntity e)     { return MODEL; }
    @Override public ResourceLocation getAnimationResource(CyclopsKnightEntity e) { return ANIMATION; }

    @Override
    public ResourceLocation getTextureResource(CyclopsKnightEntity e) {
        return e.getPhase() == CyclopsKnightEntity.CyclopsPhase.PHASE_3 ? TEXTURE_ENRAGED : TEXTURE;
    }

    /**
     * Head tracking + subtle breathing, applied after the animation pass so the boss
     * always looks alive even while idling.
     */
    @Override
    public void setCustomAnimations(CyclopsKnightEntity animatable, long instanceId, AnimationState<CyclopsKnightEntity> state) {
        super.setCustomAnimations(animatable, instanceId, state);
        if (state == null) return;

        GeoBone head  = getAnimationProcessor().getBone("head");
        GeoBone neck  = getAnimationProcessor().getBone("neck");
        GeoBone chest = getAnimationProcessor().getBone("chest");

        var data = state.getData(DataTickets.ENTITY_MODEL_DATA);
        if (data != null) {
            float headPitch = data.headPitch();
            float netHeadYaw = data.netHeadYaw();
            if (head != null) {
                head.setRotX(headPitch * Mth.DEG_TO_RAD * 0.65F);
                head.setRotY(netHeadYaw * Mth.DEG_TO_RAD * 0.65F);
            }
            if (neck != null) {
                neck.setRotX(neck.getRotX() + headPitch * Mth.DEG_TO_RAD * 0.25F);
                neck.setRotY(neck.getRotY() + netHeadYaw * Mth.DEG_TO_RAD * 0.35F);
            }
        }

        // Breathing: slow chest scale pulse
        if (chest != null) {
            float t = (animatable.tickCount + Minecraft.getInstance().getFrameTime()) * 0.045F;
            float breathe = 1.0F + Mth.sin(t) * 0.012F;
            chest.setScaleX(breathe);
            chest.setScaleZ(breathe);
        }
    }
}
