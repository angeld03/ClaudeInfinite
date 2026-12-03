package net.angeld03.claudeinfinite.registry;

import net.angeld03.claudeinfinite.ClaudeInfinite;
import net.angeld03.claudeinfinite.entity.CyclopsKnightEntity;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModEntities {

    public static final DeferredRegister<EntityType<?>> ENTITIES =
            DeferredRegister.create(Registries.ENTITY_TYPE, ClaudeInfinite.MOD_ID);

    public static final DeferredHolder<EntityType<?>, EntityType<CyclopsKnightEntity>> CYCLOPS_KNIGHT =
            ENTITIES.register("cyclops_knight", () -> EntityType.Builder
                    .of(CyclopsKnightEntity::new, MobCategory.MONSTER)
                    .sized(2.2F, 5.6F)          // ~2.8x a player: wide shoulders, tall frame
                    .eyeHeight(5.0F)
                    .fireImmune()
                    .clientTrackingRange(12)
                    .updateInterval(1)
                    .build("cyclops_knight"));

    private ModEntities() {}
}
