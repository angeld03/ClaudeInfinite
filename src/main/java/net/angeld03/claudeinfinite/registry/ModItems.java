package net.angeld03.claudeinfinite.registry;

import net.angeld03.claudeinfinite.ClaudeInfinite;
import net.minecraft.world.item.Item;
import net.neoforged.neoforge.common.DeferredSpawnEggItem;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModItems {

    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(ClaudeInfinite.MOD_ID);

    public static final DeferredItem<Item> CYCLOPS_KNIGHT_SPAWN_EGG = ITEMS.register("cyclops_knight_spawn_egg",
            () -> new DeferredSpawnEggItem(ModEntities.CYCLOPS_KNIGHT, 0x2B2B33, 0xFF5A1F, new Item.Properties()));

    private ModItems() {}
}
