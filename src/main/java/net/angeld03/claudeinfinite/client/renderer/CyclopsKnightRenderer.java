package net.angeld03.claudeinfinite.client.renderer;

import net.angeld03.claudeinfinite.client.model.CyclopsKnightModel;
import net.angeld03.claudeinfinite.entity.CyclopsKnightEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;

public class CyclopsKnightRenderer extends GeoEntityRenderer<CyclopsKnightEntity> {

    public CyclopsKnightRenderer(EntityRendererProvider.Context ctx) {
        super(ctx, new CyclopsKnightModel());
        this.shadowRadius = 1.9F;
        // Glowing eye + runes on the blade
        addRenderLayer(new AutoGlowingGeoLayer<>(this));
    }

    @Override
    public void preRender(PoseStack poseStack, CyclopsKnightEntity entity, software.bernie.geckolib.cache.object.BakedGeoModel model,
                          MultiBufferSource bufferSource, VertexConsumer buffer, boolean isReRender,
                          float partialTick, int packedLight, int packedOverlay, int colour) {
        // Model is authored at ~90px tall; scale so the boss reads at ~5.6 blocks
        poseStack.scale(1.0F, 1.0F, 1.0F);
        super.preRender(poseStack, entity, model, bufferSource, buffer, isReRender,
                partialTick, packedLight, packedOverlay, colour);
    }

    @Override
    public int getPackedOverlay(CyclopsKnightEntity animatable, float u, float partialTick) {
        return super.getPackedOverlay(animatable, u, partialTick);
    }
}
