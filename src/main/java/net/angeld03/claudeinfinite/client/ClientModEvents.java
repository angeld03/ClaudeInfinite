package net.angeld03.claudeinfinite.client;

import net.angeld03.claudeinfinite.ClaudeInfinite;
import net.angeld03.claudeinfinite.client.renderer.CyclopsKnightRenderer;
import net.angeld03.claudeinfinite.registry.ModEntities;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

@EventBusSubscriber(modid = ClaudeInfinite.MOD_ID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class ClientModEvents {

    @SubscribeEvent
    public static void onRegisterRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(ModEntities.CYCLOPS_KNIGHT.get(), CyclopsKnightRenderer::new);
    }

    private ClientModEvents() {}
}
