package net.angeld03.claudeinfinite;

import net.angeld03.claudeinfinite.entity.CyclopsKnightEntity;
import net.angeld03.claudeinfinite.registry.ModEntities;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;

@EventBusSubscriber(modid = ClaudeInfinite.MOD_ID, bus = EventBusSubscriber.Bus.MOD)
public final class ModEvents {

    @SubscribeEvent
    public static void onAttributes(EntityAttributeCreationEvent event) {
        event.put(ModEntities.CYCLOPS_KNIGHT.get(), CyclopsKnightEntity.createAttributes().build());
    }

    private ModEvents() {}
}
